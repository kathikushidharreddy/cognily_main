"""
paper_generator.py
────────────────────────────────────────────────────────────────
ML-driven paper generator.

Given a blueprint (bloom %, difficulty %, sections),
it picks the optimal set of questions from the DB using a
3-objective scoring model:

  Score(q) = w1 * bloom_match
           + w2 * difficulty_match
           + w3 * frequency_score      (repeat_count normalized)
           + w4 * variety_bonus        (penalise reuse of same topic)

Then solves the allocation as a constrained selection problem:
  - Honour bloom % targets    (±5% tolerance)
  - Honour difficulty % targets (±5% tolerance)
  - Fill every section's marks quota exactly
  - No duplicate questions
  - Fallback to Gemini for any unfilled slots

────────────────────────────────────────────────────────────────
Usage (standalone):
    python paper_generator.py \
        --db  postgresql://user:pass@localhost/questionbank \
        --blueprint blueprint_example.json

Usage (as module from your app):
    from paper_generator import PaperGenerator
    gen = PaperGenerator(db_url)
    result = gen.generate(blueprint)
────────────────────────────────────────────────────────────────
"""

import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple

from sqlmodel import Session, select
from sqlalchemy import func

from ..models import Question, BloomLevel, DifficultyLevel, GeneratedPaper, Blueprint as BlueprintModel
from ..services.factory import get_llm_provider

# ── CONSTANTS ────────────────────────────────────────────────
BLOOM_ORDER = ["L1", "L2", "L3", "L4", "L5", "L6"]
DIFF_ORDER  = ["Easy", "Medium", "Hard"]

# Scoring weights  (must sum to 1.0)
W_BLOOM      = 0.45   # bloom level match - increased importance
W_DIFFICULTY = 0.35   # difficulty match
W_FREQUENCY  = 0.10   # how often this question has appeared before (quality signal)
W_VARIETY    = 0.10   # topic variety bonus


# Bloom's taxonomy hierarchy weights for better question selection
BLOOM_HIERARCHY_WEIGHTS = {
    "L1": {"L1": 1.0, "L2": 0.8, "L3": 0.6, "L4": 0.4, "L5": 0.2, "L6": 0.1},  # Remember
    "L2": {"L1": 0.8, "L2": 1.0, "L3": 0.8, "L4": 0.6, "L5": 0.4, "L6": 0.2},  # Understand
    "L3": {"L1": 0.6, "L2": 0.8, "L3": 1.0, "L4": 0.8, "L5": 0.6, "L6": 0.4},  # Apply
    "L4": {"L1": 0.4, "L2": 0.6, "L3": 0.8, "L4": 1.0, "L5": 0.8, "L6": 0.6},  # Analyze
    "L5": {"L1": 0.2, "L2": 0.4, "L3": 0.6, "L4": 0.8, "L5": 1.0, "L6": 0.8},  # Evaluate
    "L6": {"L1": 0.1, "L2": 0.2, "L3": 0.4, "L4": 0.6, "L5": 0.8, "L6": 1.0},  # Create
}


# ── DATA CLASSES ─────────────────────────────────────────────

@dataclass
class SectionSpec:
    name:        str
    num_questions: int
    marks_each:  float
    bloom_override:      Optional[Dict[str, float]] = None   # override global bloom % for this section
    difficulty_override: Optional[Dict[str, float]] = None


@dataclass
class Blueprint:
    subject:         str
    total_marks:     float
    total_questions: int
    bloom_pct:       Dict[str, float]       # e.g. {"L1":20,"L2":30,"L3":25,"L4":15,"L5":10}
    difficulty_pct:  Dict[str, float]       # e.g. {"Easy":40,"Medium":35,"Hard":25}
    sections:        List[SectionSpec]
    subject_code:    Optional[str] = None
    department:      Optional[str] = None
    exam_type:       Optional[str] = "Regular"
    co_filter:       Optional[str] = None   # e.g. "CO3" to restrict to one CO
    year_filter:     Optional[str] = None
    topics:          Optional[List[str]] = None  # topic keywords to filter questions
    or_questions:    Optional[bool] = True  # whether to include OR questions

    @classmethod
    def from_dict(cls, d: dict) -> "Blueprint":
        sections = [
            SectionSpec(
                name          = s["name"],
                num_questions = s["questions"],
                marks_each    = s["marks_each"],
                bloom_override      = s.get("bloom"),
                difficulty_override = s.get("difficulty"),
            )
            for s in d.get("sections", [])
        ]
        return cls(
            subject         = d["subject"],
            total_marks     = d["total_marks"],
            total_questions = d["total_questions"],
            bloom_pct       = d["bloom"],
            difficulty_pct  = d["difficulty"],
            sections        = sections,
            subject_code    = d.get("subject_code"),
            department      = d.get("department"),
            exam_type       = d.get("exam_type", "Regular"),
            co_filter       = d.get("co_filter"),
            year_filter     = d.get("year_filter"),
            topics          = d.get("topics"),
            or_questions    = d.get("or_questions", True),
        )

    def validate(self):
        assert abs(sum(self.bloom_pct.values()) - 100) < 1,      "Bloom % must sum to 100"
        assert abs(sum(self.difficulty_pct.values()) - 100) < 1, "Difficulty % must sum to 100"
        total_q = sum(s.num_questions for s in self.sections)
        assert total_q == self.total_questions, \
            f"Section questions ({total_q}) must equal total_questions ({self.total_questions})"


@dataclass
class SelectedQuestion:
    question_id:   int
    question_text: str
    bloom:         str
    difficulty:    str
    marks:         float
    co:            Optional[str]
    section:       str
    score:         float
    source:        str = "db"


@dataclass
class PaperResult:
    blueprint:          Blueprint
    questions:          List[SelectedQuestion] = field(default_factory=list)
    missing_slots:      List[Dict]             = field(default_factory=list)
    achieved_bloom_pct: Dict[str, float]       = field(default_factory=dict)
    achieved_diff_pct:  Dict[str, float]       = field(default_factory=dict)
    paper_id:           Optional[int]          = None

    def summary(self):
        print(f"\n{'═'*70}")
        print(f"  🎓 COGNITIVE ASSESSMENT PAPER  ·  {self.blueprint.subject}")
        print(f"{'═'*70}")
        print(f"  📊 Total questions : {len(self.questions)}  "
              f"(missing → Gemini: {len(self.missing_slots)})")
        print(f"  📝 Total marks     : {self.blueprint.total_marks}")
        print()

        # Bloom's taxonomy analysis
        print(f"  🧠 BLOOM'S TAXONOMY DISTRIBUTION")
        print(f"  {'Level':<12} {'Target':<8} {'Achieved':<8} {'Cognitive Skill'}")
        print(f"  {'-'*12} {'-'*8} {'-'*8} {'-'*15}")
        bloom_descriptions = {
            "L1": "Remember", "L2": "Understand", "L3": "Apply",
            "L4": "Analyze", "L5": "Evaluate", "L6": "Create"
        }
        for b in BLOOM_ORDER:
            t = self.blueprint.bloom_pct.get(b, 0)
            a = self.achieved_bloom_pct.get(b, 0)
            desc = bloom_descriptions.get(b, "")
            status = "✓" if abs(t - a) <= 5 else "⚠"
            print(f"  {b:<12} {t:>5.1f}%  {a:>5.1f}% {status:<2} {desc}")
        print()

        # Difficulty analysis
        print(f"  📈 DIFFICULTY DISTRIBUTION")
        print(f"  {'Level':<12} {'Target':<8} {'Achieved':<8} {'Description'}")
        print(f"  {'-'*12} {'-'*8} {'-'*8} {'-'*11}")
        diff_descriptions = {
            "Easy": "Basic recall", "Medium": "Application", "Hard": "Analysis/Synthesis"
        }
        for d in DIFF_ORDER:
            t = self.blueprint.difficulty_pct.get(d, 0)
            a = self.achieved_diff_pct.get(d, 0)
            desc = diff_descriptions.get(d, "")
            status = "✓" if abs(t - a) <= 5 else "⚠"
            print(f"  {d:<12} {t:>5.1f}%  {a:>5.1f}% {status:<2} {desc}")
        print()

        # Educational quality metrics
        total_q = len(self.questions)
        if total_q > 0:
            # Check for Bloom's level progression
            bloom_levels = [q.bloom for q in self.questions]
            bloom_progression = all(
                BLOOM_ORDER.index(bloom_levels[i]) <= BLOOM_ORDER.index(bloom_levels[i+1])
                for i in range(len(bloom_levels)-1)
            )
            progression_status = "✓ Progressive" if bloom_progression else "~ Mixed"

            # Check variety
            unique_questions = len(set(q.question_id for q in self.questions))
            variety_ratio = unique_questions / total_q
            variety_status = "✓ Good variety" if variety_ratio >= 0.9 else "~ Some repetition"

            print(f"  🎯 EDUCATIONAL QUALITY METRICS")
            print(f"  Bloom Progression: {progression_status}")
            print(f"  Question Variety:  {variety_status} ({unique_questions}/{total_q} unique)")
            print()

        # Display questions by section
        current_sec = None
        for i, q in enumerate(self.questions, 1):
            if q.section != current_sec:
                current_sec = q.section
                print(f"\n  ── 📚 {current_sec} {'─'*50}")
            print(f"  Q{i:02d}. [{q.bloom} | {q.difficulty:<6} | {q.marks}M]  score={q.score:.3f}")
            print(f"       {q.question_text[:90]}{'…' if len(q.question_text)>90 else ''}")

        print(f"\n{'═'*70}\n")

    def to_dict(self) -> dict:
        return {
            "subject":            self.blueprint.subject,
            "total_questions":    len(self.questions),
            "missing_for_gemini": len(self.missing_slots),
            "achieved_bloom_pct": self.achieved_bloom_pct,
            "achieved_diff_pct":  self.achieved_diff_pct,
            "paper_id":           self.paper_id,
            "questions": [
                {
                    "question_id":   q.question_id,
                    "question_text": q.question_text,
                    "bloom":         q.bloom,
                    "difficulty":    q.difficulty,
                    "marks":         q.marks,
                    "co":            q.co,
                    "section":       q.section,
                    "score":         round(q.score, 4),
                    "source":        q.source,
                }
                for q in self.questions
            ],
            "missing_slots": self.missing_slots,
        }


# ── PAPER GENERATOR ──────────────────────────────────────────

class PaperGenerator:

    def __init__(self, session: Session, seed: int = 42):
        self.session = session
        self.seed   = seed
        random.seed(seed)

    # ── candidate fetcher ─────────────────────────────────────
    def _fetch_candidates(
        self,
        college_id: int,
        subject:      Optional[str],
        units:        Optional[List[str]],
        topics:       Optional[List[str]],
        marks:        Optional[float],
        limit:        int = 5000,
    ) -> List[Dict]:
        """
        Pull a large candidate pool from the DB.
        Scoring happens in Python for flexibility.
        """
        query = select(
            Question.id,
            Question.question_text,
            Question.bloom_level,
            Question.difficulty,
            Question.marks,
            Question.unit,
            Question.subject,
            # Count how many times this question has been used in generated papers
            func.count(GeneratedPaper.id).label("repeat_count")
        ).where(Question.college_id == college_id)

        if subject:
            query = query.where(Question.subject.ilike(f"%{subject}%"))
        if units:
            query = query.where(Question.unit.in_(units))
        if marks:
            query = query.where(Question.marks == marks)

        # Join with generated papers to count usage
        query = query.outerjoin(
            GeneratedPaper,
            func.json_extract(GeneratedPaper.selected_questions, '$[*].question_id').contains(str(Question.id))
        ).group_by(Question.id)

        query = query.limit(limit)
        results = self.session.exec(query).all()

        candidates = []
        for row in results:
            q_dict = {
                "id": row.id,
                "question": row.question_text,
                "bloom": row.bloom_level.value if hasattr(row.bloom_level, 'value') else str(row.bloom_level),
                "difficulty": row.difficulty.value if hasattr(row.difficulty, 'value') else str(row.difficulty),
                "marks": row.marks,
                "unit": row.unit,
                "subject": row.subject,
                "repeat_count": row.repeat_count or 1,
            }
            candidates.append(q_dict)

        # Filter by topics if provided
        if topics:
            filtered = []
            for c in candidates:
                text_lower = (c["question"] or "").lower()
                if any(t.lower() in text_lower for t in topics):
                    filtered.append(c)
            candidates = filtered

        return candidates

    # ── scoring ───────────────────────────────────────────────
    @staticmethod
    def _score(
        q:              Dict,
        bloom_target:   str,
        diff_target:    str,
        max_freq:       float,
        seen_questions: set,
        topics:         Optional[List[str]] = None,
    ) -> float:
        """
        Enhanced composite score for a single (question, target_slot) pair.
        Uses Bloom's taxonomy hierarchy for better question selection.
        """
        # 1. Bloom match — use hierarchy weights instead of simple distance
        q_bloom = q["bloom"]
        if bloom_target in BLOOM_HIERARCHY_WEIGHTS and q_bloom in BLOOM_HIERARCHY_WEIGHTS[bloom_target]:
            bloom_score = BLOOM_HIERARCHY_WEIGHTS[bloom_target][q_bloom]
        else:
            # Fallback to distance-based scoring
            b_idx = BLOOM_ORDER.index(q_bloom) if q_bloom in BLOOM_ORDER else -1
            bt_idx = BLOOM_ORDER.index(bloom_target) if bloom_target in BLOOM_ORDER else -1
            bloom_dist = abs(b_idx - bt_idx) if b_idx >= 0 and bt_idx >= 0 else 3
            bloom_score = max(0.0, 1.0 - bloom_dist * 0.25)

        # 2. Difficulty match — adjacent gets partial credit, but prefer exact matches
        q_diff = q["difficulty"]
        if q_diff == diff_target:
            diff_score = 1.0
        else:
            d_idx = DIFF_ORDER.index(q_diff) if q_diff in DIFF_ORDER else -1
            dt_idx = DIFF_ORDER.index(diff_target) if diff_target in DIFF_ORDER else -1
            diff_dist = abs(d_idx - dt_idx) if d_idx >= 0 and dt_idx >= 0 else 2
            diff_score = max(0.0, 1.0 - diff_dist * 0.4)  # More strict than before

        # 3. Frequency score (normalised repeat_count) - prefer less-used questions
        freq = q.get("repeat_count") or 1
        freq_score = 1.0 - (math.log1p(freq) / math.log1p(max_freq + 1))  # Invert so higher is better

        # 4. Variety bonus — penalise already-seen questions more strictly
        variety = 0.0 if q["id"] in seen_questions else 1.0

        # 5. Topic relevance bonus — stronger weighting
        topic_bonus = 0.0
        if topics:
            text_lower = (q["question"] or "").lower()
            matches = sum(1 for t in topics if t.lower() in text_lower)
            if matches > 0:
                topic_bonus = min(1.0, matches / len(topics)) * 0.2  # Add to total score

        # 6. Question quality bonus — prefer questions with clear bloom/difficulty classification
        quality_bonus = 0.0
        if q_bloom in BLOOM_ORDER and q_diff in DIFF_ORDER:
            quality_bonus = 0.1  # Small bonus for well-classified questions

        return (W_BLOOM * bloom_score +
                W_DIFFICULTY * diff_score +
                W_FREQUENCY * freq_score +
                W_VARIETY * variety +
                topic_bonus +
                quality_bonus)

    # ── slot allocation ───────────────────────────────────────
    def _compute_slots(
        self,
        bp: Blueprint,
    ) -> List[Tuple[str, str, str, float]]:
        """
        Enhanced slot allocation with educational best practices for Bloom's taxonomy.

        Algorithm:
          Convert global bloom% and difficulty% into integer counts using largest-remainder rounding.
          Then distribute slots across sections while maintaining overall blueprint percentages.
          Prioritizes proper Bloom's level distribution for learning outcomes.
        """
        slots = []

        # Compute global counts for the entire blueprint
        total_q = bp.total_questions
        bloom_counts = _largest_remainder(
            {k: v for k, v in bp.bloom_pct.items() if v > 0}, total_q
        )
        diff_counts = _largest_remainder(
            {k: v for k, v in bp.difficulty_pct.items() if v > 0}, total_q
        )

        # Create balanced distribution lists
        bloom_items = sorted(bloom_counts.items(), key=lambda x: BLOOM_ORDER.index(x[0]) if x[0] in BLOOM_ORDER else 999)
        diff_items = sorted(diff_counts.items(), key=lambda x: DIFF_ORDER.index(x[0]) if x[0] in DIFF_ORDER else 999)

        bloom_list = []
        for b, cnt in bloom_items:
            bloom_list.extend([b] * cnt)

        diff_list = []
        for d, cnt in diff_items:
            diff_list.extend([d] * cnt)

        # Shuffle with seed for reproducible results, but maintain educational balance
        rng = random.Random(self.seed)
        rng.shuffle(bloom_list)
        rng.shuffle(diff_list)

        # Ensure no single Bloom level dominates consecutive questions
        # (educational best practice: vary cognitive levels)
        if len(bloom_list) > 3:
            bloom_list = self._balance_bloom_sequence(bloom_list)

        # Distribute slots across sections
        slot_idx = 0
        for sec in bp.sections:
            sec_marks = sec.marks_each
            for _ in range(sec.num_questions):
                if slot_idx < len(bloom_list):
                    bloom = bloom_list[slot_idx]
                    diff = diff_list[slot_idx]
                    slots.append((sec.name, bloom, diff, sec_marks))
                    slot_idx += 1

        return slots

    def _balance_bloom_sequence(self, bloom_list: List[str]) -> List[str]:
        """
        Balance Bloom's levels to avoid consecutive questions of same cognitive level.
        Educational best practice for varied assessment.
        """
        if len(bloom_list) <= 3:
            return bloom_list

        # Group by Bloom level
        level_groups = {}
        for b in bloom_list:
            if b not in level_groups:
                level_groups[b] = []
            level_groups[b].append(b)

        # Reconstruct with maximum separation between same levels
        result = []
        remaining = bloom_list.copy()

        while remaining:
            # Find the most frequent remaining level
            most_frequent = max(level_groups.keys(),
                              key=lambda k: len([x for x in remaining if x == k]))

            # If this level was used recently, try to use a different one
            if (len(result) >= 2 and
                result[-1] == most_frequent and
                result[-2] == most_frequent):
                # Find alternative level
                alternatives = [k for k in level_groups.keys()
                              if k != most_frequent and
                              any(x for x in remaining if x == k)]
                if alternatives:
                    most_frequent = alternatives[0]

            # Add one instance of this level
            for i, item in enumerate(remaining):
                if item == most_frequent:
                    result.append(item)
                    remaining.pop(i)
                    break

        return result

    # ── main generate ─────────────────────────────────────────
    def generate(self, blueprint: dict | Blueprint, college_id: int) -> PaperResult:
        if isinstance(blueprint, dict):
            bp = Blueprint.from_dict(blueprint)
        else:
            bp = blueprint

        bp.validate()
        print(f"\nGenerating paper for: {bp.subject}")
        print(f"  {bp.total_questions} questions  ·  {bp.total_marks} marks")

        # Step 1 — fetch candidates
        candidates = self._fetch_candidates(
            college_id=college_id,
            subject=bp.subject,
            units=None,  # Will be handled in blueprint sections
            topics=bp.topics,
            marks=None,   # let scorer handle marks match
        )
        print(f"  Candidate pool : {len(candidates)} questions")

        if not candidates:
            print("  ⚠  No candidates found. All slots → Gemini.")

        max_freq = max((c.get("repeat_count") or 1 for c in candidates), default=1)

        # Step 2 — compute slots
        slots = self._compute_slots(bp)
        print(f"  Slots computed : {len(slots)}")

        # Step 3 — greedy best-match assignment
        selected    : List[SelectedQuestion] = []
        missing     : List[Dict]             = []
        used_ids    = set()

        # Group candidates by (bloom, difficulty) for fast lookup
        cand_index: Dict[Tuple, List[Dict]] = defaultdict(list)
        for c in candidates:
            cand_index[(c["bloom"], c["difficulty"])].append(c)
        # Also build fallback by bloom-only and diff-only
        cand_by_bloom = defaultdict(list)
        cand_by_diff  = defaultdict(list)
        for c in candidates:
            cand_by_bloom[c["bloom"]].append(c)
            cand_by_diff[c["difficulty"]].append(c)

        for sec_name, bloom_tgt, diff_tgt, marks in slots:
            # Priority 1: exact (bloom, diff) match
            # Priority 2: same bloom, any diff
            # Priority 3: same diff, any bloom
            # Priority 4: any unused candidate
            candidate_pools = [
                cand_index.get((bloom_tgt, diff_tgt), []),
                cand_by_bloom.get(bloom_tgt, []),
                cand_by_diff.get(diff_tgt, []),
                candidates,
            ]

            best_q    = None
            best_sc   = -1.0

            for pool in candidate_pools:
                for c in pool:
                    if c["id"] in used_ids:
                        continue
                    sc = self._score(c, bloom_tgt, diff_tgt, max_freq, used_ids, bp.topics)
                    if sc > best_sc:
                        best_sc = sc
                        best_q  = c
                if best_q:
                    break   # found a match at this priority level

            if best_q:
                used_ids.add(best_q["id"])
                selected.append(SelectedQuestion(
                    question_id   = best_q["id"],
                    question_text = best_q["question"],
                    bloom         = best_q["bloom"],
                    difficulty    = best_q["difficulty"],
                    marks         = marks,
                    co            = None,  # Not in current model
                    section       = sec_name,
                    score         = best_sc,
                    source        = "db",
                ))
            else:
                missing.append({
                    "section":    sec_name,
                    "bloom":      bloom_tgt,
                    "difficulty": diff_tgt,
                    "marks":      marks,
                    "topic":      bp.subject,
                })

        # Step 4 — compute achieved %
        total = len(selected)
        achieved_bloom = {}
        achieved_diff  = {}
        if total > 0:
            for b in BLOOM_ORDER:
                cnt = sum(1 for q in selected if q.bloom == b)
                achieved_bloom[b] = round(cnt / total * 100, 1)
            for d in DIFF_ORDER:
                cnt = sum(1 for q in selected if q.difficulty == d)
                achieved_diff[d] = round(cnt / total * 100, 1)

        result = PaperResult(
            blueprint          = bp,
            questions          = selected,
            missing_slots      = missing,
            achieved_bloom_pct = achieved_bloom,
            achieved_diff_pct  = achieved_diff,
        )

        # Step 5 — Gemini verification and gap filling
        llm = get_llm_provider()
        if llm and missing:
            print(f"  Using Gemini to fill {len(missing)} missing slots...")
            filled = self._fill_gaps_with_gemini(result, llm)
            result.questions.extend(filled)
            result.missing_slots = [m for m in missing if not any(f.section == m["section"] and f.bloom == m["bloom"] and f.difficulty == m["difficulty"] for f in filled)]

        # Step 6 — Gemini verification of the complete paper
        if llm and result.questions:
            print("  Verifying complete paper with Gemini...")
            self._verify_paper_with_gemini(result, llm)

        result.summary()
        return result

    def _fill_gaps_with_gemini(self, result: PaperResult, llm) -> List[SelectedQuestion]:
        """Use Gemini to generate questions for missing slots."""
        filled = []
        for slot in result.missing_slots:
            try:
                # Generate question using Gemini
                prompt = f"""
                Generate a {slot['marks']}-mark question for {slot['topic']} at {slot['bloom']} bloom level and {slot['difficulty']} difficulty.
                The question should be suitable for section: {slot['section']}.
                Return only the question text.
                """
                generated_text = llm.generate_question(prompt)
                if generated_text:
                    filled.append(SelectedQuestion(
                        question_id   = -len(filled) - 1,  # Negative IDs for generated questions
                        question_text = generated_text,
                        bloom         = slot["bloom"],
                        difficulty    = slot["difficulty"],
                        marks         = slot["marks"],
                        co            = None,
                        section       = slot["section"],
                        score         = 0.0,
                        source        = "gemini",
                    ))
            except Exception as e:
                print(f"  Failed to generate question for slot {slot}: {e}")
        return filled

    def _verify_paper_with_gemini(self, result: PaperResult, llm):
        """Use Gemini to verify the generated paper quality."""
        try:
            paper_summary = f"""
            Paper for {result.blueprint.subject}:
            Total marks: {result.blueprint.total_marks}
            Questions: {len(result.questions)}
            Bloom distribution: {result.achieved_bloom_pct}
            Difficulty distribution: {result.achieved_diff_pct}

            Questions:
            {chr(10).join(f"- {q.section}: {q.question_text[:50]}... ({q.bloom}, {q.difficulty})" for q in result.questions[:10])}
            """

            feedback = llm.verify_paper(paper_summary)
            if feedback:
                print(f"  Gemini verification: {feedback}")
                result.blueprint.verification_feedback = feedback
        except Exception as e:
            print(f"  Gemini verification failed: {e}")

    # ── save to DB ────────────────────────────────────────────
    def save(self, result: PaperResult, user_id: int, college_id: int) -> int:
        # Create blueprint record
        bp_model = BlueprintModel(
            college_id=college_id,
            created_by=user_id,
            name=f"Blueprint - {result.blueprint.subject}",
            subject=result.blueprint.subject,
            blueprint_json=result.blueprint.__dict__,
        )
        self.session.add(bp_model)
        self.session.flush()

        # Create generated paper
        selected_questions = [
            {
                "question_id": q.question_id,
                "question_text": q.question_text,
                "bloom": q.bloom,
                "difficulty": q.difficulty,
                "marks": q.marks,
                "section": q.section,
                "score": q.score,
                "source": q.source,
            }
            for q in result.questions
        ]

        paper = GeneratedPaper(
            college_id=college_id,
            created_by=user_id,
            title=f"Paper - {result.blueprint.subject}",
            total_marks=int(result.blueprint.total_marks),
            blueprint={
                "blueprint": result.blueprint.__dict__,
                "achieved_bloom_pct": result.achieved_bloom_pct,
                "achieved_diff_pct": result.achieved_diff_pct,
                "missing_slots": len(result.missing_slots),
            },
            selected_questions=selected_questions,
        )
        self.session.add(paper)
        self.session.commit()
        self.session.refresh(paper)

        result.paper_id = paper.id
        print(f"Paper saved to DB  →  paper_id = {paper.id}")
        return paper.id


# ── LARGEST-REMAINDER ROUNDING ────────────────────────────────
def _largest_remainder(pct_dict: Dict[str, float], total: int) -> Dict[str, int]:
    """
    Convert a dict of percentages to integer counts that sum exactly to `total`.
    Uses the largest-remainder (Hamilton) method.
    """
    keys   = list(pct_dict.keys())
    raw    = [pct_dict[k] / 100 * total for k in keys]
    floors = [int(x) for x in raw]
    remainders = [(raw[i] - floors[i], i) for i in range(len(keys))]
    deficit = total - sum(floors)
    remainders.sort(reverse=True)
    for j in range(deficit):
        floors[remainders[j][1]] += 1
    return {keys[i]: floors[i] for i in range(len(keys)) if floors[i] > 0}