from __future__ import annotations

import random
from typing import Any, Dict, List, Mapping, Optional, Tuple

from ..models import DifficultyLevel, Question


_DIFFICULTY_LEVELS: Tuple[DifficultyLevel, ...] = (
    DifficultyLevel.easy,
    DifficultyLevel.medium,
    DifficultyLevel.hard,
)


class PaperGenerationError(ValueError):
    pass


def _validate_distribution(
    distribution: Mapping[DifficultyLevel, int] | None,
    number_of_questions: int,
) -> Dict[DifficultyLevel, int]:
    counts: Dict[DifficultyLevel, int] = {d: 0 for d in _DIFFICULTY_LEVELS}
    if not distribution:
        return counts

    for d in _DIFFICULTY_LEVELS:
        value = int(distribution.get(d, 0))
        if value < 0:
            raise PaperGenerationError("difficulty_distribution values must be >= 0")
        counts[d] = value

    total = sum(counts.values())
    if total != number_of_questions:
        raise PaperGenerationError("difficulty_distribution sum must equal number_of_questions")

    return counts


def _compute_distribution_from_pool(
    pool: List[Question],
    number_of_questions: int,
) -> Dict[DifficultyLevel, int]:
    by_d: Dict[DifficultyLevel, List[Question]] = {d: [] for d in _DIFFICULTY_LEVELS}
    for q in pool:
        by_d[q.difficulty].append(q)

    pool_size = len(pool)
    if pool_size == 0:
        return {d: 0 for d in _DIFFICULTY_LEVELS}

    counts: Dict[DifficultyLevel, int] = {d: 0 for d in _DIFFICULTY_LEVELS}
    # Allocate proportional counts then fix rounding drift.
    raw = {d: (len(by_d[d]) / pool_size) * number_of_questions for d in _DIFFICULTY_LEVELS}
    for d in _DIFFICULTY_LEVELS:
        counts[d] = int(raw[d])

    allocated = sum(counts.values())
    remaining = number_of_questions - allocated
    if remaining > 0:
        # Give the remaining slots to the largest fractional parts.
        fractions = sorted(
            ((raw[d] - counts[d], d) for d in _DIFFICULTY_LEVELS),
            reverse=True,
        )
        for _, d in fractions[:remaining]:
            counts[d] += 1

    return counts


def _rebalance_distribution_to_pool(
    desired: Dict[DifficultyLevel, int],
    available: Dict[DifficultyLevel, int],
) -> Dict[DifficultyLevel, int]:
    """
    Keep the requested total question count, but move overflow from scarce
    buckets into buckets that still have capacity.
    """
    counts = {d: int(desired.get(d, 0)) for d in _DIFFICULTY_LEVELS}
    overflow = 0
    for d in _DIFFICULTY_LEVELS:
        if counts[d] > available[d]:
            overflow += counts[d] - available[d]
            counts[d] = available[d]

    if overflow <= 0:
        return counts

    for d in _DIFFICULTY_LEVELS:
        room = max(0, available[d] - counts[d])
        if room <= 0:
            continue
        take = min(room, overflow)
        counts[d] += take
        overflow -= take
        if overflow == 0:
            break

    return counts


def _choose_candidate(
    candidates: List[Question],
    *,
    target_avg_marks: float,
    top_k: int = 8,
) -> Question:
    # Score closer-to-target-average marks higher.
    candidates_sorted = sorted(candidates, key=lambda q: abs(q.marks - target_avg_marks))
    top = candidates_sorted[: min(top_k, len(candidates_sorted))]
    return random.choice(top)


def generate_paper_selection(
    *,
    pool: List[Question],
    total_marks: int,
    units: List[str],
    number_of_questions: int,
    difficulty_distribution: Optional[Dict[DifficultyLevel, int]] = None,
    max_attempts: int = 1500,
) -> List[Question]:
    if number_of_questions <= 0:
        raise PaperGenerationError("number_of_questions must be > 0")
    if total_marks <= 0:
        raise PaperGenerationError("total_marks must be > 0")
    unit_set = set(units)
    filtered_pool = [q for q in pool if q.unit in unit_set]
    if not filtered_pool:
        raise PaperGenerationError("No questions found for the requested units")

    counts = _validate_distribution(difficulty_distribution, number_of_questions)
    if not any(counts.values()):
        counts = _compute_distribution_from_pool(filtered_pool, number_of_questions)

    # Group once to reduce repeated filtering.
    by_d: Dict[DifficultyLevel, List[Question]] = {d: [] for d in _DIFFICULTY_LEVELS}
    for q in filtered_pool:
        by_d[q.difficulty].append(q)

    # Relax strict difficulty feasibility by rebalancing to available buckets.
    available_by_d = {d: len(by_d[d]) for d in _DIFFICULTY_LEVELS}
    counts = _rebalance_distribution_to_pool(counts, available_by_d)
    if sum(counts.values()) < number_of_questions:
        raise PaperGenerationError("Not enough questions in selected units for requested number_of_questions")

    best_selected: List[Question] = []
    best_marks_diff: Optional[int] = None

    for _ in range(max_attempts):
        selected: List[Question] = []
        used_ids = set()
        remaining_marks = total_marks
        remaining_questions = number_of_questions

        # Randomize pools a bit to avoid deterministic tie paths.
        for d in _DIFFICULTY_LEVELS:
            random.shuffle(by_d[d])

        for d in _DIFFICULTY_LEVELS:
            need = counts[d]
            for _i in range(need):
                remaining_questions_after = remaining_questions - 1
                if remaining_questions_after < 0:
                    break

                if remaining_questions <= 0:
                    break

                target_avg = remaining_marks / max(1, remaining_questions_after)
                candidates = [
                    q
                    for q in by_d[d]
                    if q.id not in used_ids
                ]
                if not candidates:
                    # Fail this attempt.
                    selected = []
                    break

                chosen = _choose_candidate(candidates, target_avg_marks=target_avg)
                selected.append(chosen)
                used_ids.add(chosen.id)  # type: ignore[arg-type]
                remaining_marks -= chosen.marks
                remaining_questions -= 1

            if not selected:
                break

        if not selected:
            continue

        if len(selected) != number_of_questions:
            continue

        selected_marks = sum(q.marks for q in selected)
        diff = abs(selected_marks - total_marks)
        if selected_marks == total_marks:
            return selected

        if best_marks_diff is None or diff < best_marks_diff:
            best_selected = selected
            best_marks_diff = diff

    # If exact marks sum wasn't found, return closest valid attempt.
    if best_selected:
        return best_selected

    raise PaperGenerationError("Unable to generate a paper with the given constraints")


def build_generated_paper_payload(
    *,
    title: str,
    total_marks: int,
    selected: List[Question],
    blueprint: Dict[str, Any],
) -> Dict[str, Any]:
    def _enum_value(v: Any) -> str:
        return v.value if hasattr(v, "value") else str(v)

    return {
        "title": title,
        "total_marks": total_marks,
        "blueprint": blueprint,
        "selected_questions": [
            {
                "id": q.id,
                "question_text": q.question_text,
                "subject": q.subject,
                "unit": q.unit,
                "marks": q.marks,
                "part": q.part,
                "difficulty": _enum_value(q.difficulty),
                "bloom_level": _enum_value(q.bloom_level),
                "question_type": _enum_value(q.question_type),
                "source_file_id": q.source_file_id,
            }
            for q in selected
        ],
    }

