"""
extract_single.py  —  Single DOCX Question Extractor
═════════════════════════════════════════════════════
Extracts questions from ONE .docx file and writes to a CSV.

Uses trained ML classifiers (LinearSVC + TF-IDF, 228k dataset):
  • Bloom classifier : 93.21% accuracy  (L1–L6)
  • Difficulty clf   : 99.99% accuracy  (Easy / Medium / Hard)

Usage:
    python extract_single.py path/to/paper.docx [--out output.csv] [--models ./models]

Output columns (24):
    id, q_no, question, bloom, bloom_source, bloom_label,
    co, marks, difficulty, section,
    subject, subject_code, code, date, session,
    exam_period, year, semester, department, exam_type, max_marks,
    repeat_count, repeated_in, source
"""

import os
import re
import sys
import argparse
import pandas as pd
from docx import Document
import joblib

# ── PATHS ─────────────────────────────────────────────────────────────────────
DEFAULT_MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")

# ── BLOOM TAXONOMY (fallback labels) ─────────────────────────────────────────
BLOOM_LABELS = {
    "L1": "Remember", "L2": "Understand", "L3": "Apply",
    "L4": "Analyze",  "L5": "Evaluate",   "L6": "Create",
}

BLOOM_VERB_MAP = {
    "create":"L6","design":"L6","construct":"L6","formulate":"L6","develop":"L6",
    "compose":"L6","build":"L6","devise":"L6","plan":"L6","produce":"L6",
    "generate":"L6","invent":"L6","assemble":"L6","compile":"L6","hypothesize":"L6",
    "imagine":"L6","originate":"L6","propose":"L6",
    "evaluate":"L5","appraise":"L5","argue":"L5","defend":"L5","judge":"L5",
    "justify":"L5","rate":"L5","support":"L5","value":"L5","critique":"L5",
    "determine":"L5","grade":"L5","rank":"L5","recommend":"L5","verify":"L5",
    "validate":"L5",
    "analyze":"L4","analyse":"L4","differentiate":"L4","distinguish":"L4",
    "examine":"L4","inspect":"L4","investigate":"L4","separate":"L4",
    "deduce":"L4","infer":"L4","correlate":"L4","break":"L4","measure":"L4",
    "test":"L4","assess":"L4",
    "apply":"L3","calculate":"L3","demonstrate":"L3","operate":"L3","solve":"L3",
    "use":"L3","complete":"L3","change":"L3","compute":"L3","discover":"L3",
    "manipulate":"L3","modify":"L3","predict":"L3","prepare":"L3","relate":"L3",
    "sketch":"L3","outline":"L3","compare":"L3","contrast":"L3","illustrate":"L3",
    "show":"L3","discuss":"L3","interpret":"L3",
    "explain":"L2","summarize":"L2","summarise":"L2","classify":"L2",
    "paraphrase":"L2","estimate":"L2","indicate":"L2","locate":"L2","report":"L2",
    "restate":"L2","review":"L2","translate":"L2","generalize":"L2","extend":"L2",
    "describe":"L2","why":"L2","what":"L2",
    "define":"L1","list":"L1","recall":"L1","name":"L1","state":"L1",
    "identify":"L1","label":"L1","match":"L1","memorize":"L1","repeat":"L1",
    "reproduce":"L1","select":"L1","write":"L1","recognize":"L1","tell":"L1",
    "record":"L1","underline":"L1","cite":"L1","enumerate":"L1","mention":"L1",
    "give":"L1","note":"L1",
}

BLOOM_TO_DIFF = {
    "L1":"Easy","L2":"Easy","L3":"Medium","L4":"Hard","L5":"Hard","L6":"Hard",
}

COLUMN_ORDER = [
    "id","q_no","question","bloom","bloom_source","bloom_label",
    "co","marks","difficulty","section","subject","subject_code",
    "code","date","session","exam_period","year","semester",
    "department","exam_type","max_marks","repeat_count","repeated_in","source",
]

# ── REGEX ──────────────────────────────────────────────────────────────────────
RE_BLOOM_TAG = re.compile(r'\b(L[1-6])\b', re.I)
RE_CO        = re.compile(r'\b(CO\s*\d+)\b', re.I)
RE_MARKS     = re.compile(
    r'\[(\d+)\s*[Mm]\]|\((\d+)\s*[Mm]arks?\)|\((\d+)\s*[Mm]\)'
    r'|\b(\d+)\s*[Mm]arks?\b|[Mm]arks?\s*[:=]\s*(\d+)|\b(\d+)\s*[Mm]\b', re.I)
RE_SECTION   = re.compile(r'Part\s*[-–]?\s*([A-Za-z])', re.I)
RE_UNIT      = re.compile(r'UNIT\s*[-–]?\s*([IVX\d]+)', re.I)
RE_QNUM      = re.compile(
    r'^(?:Q\.?\s*)?(\d+)\s*[a-z]?\s*[.\)]\s*|^\(([ivxIVX]+|[a-z])\)\s*|^(\d+)\s{2,}',
    re.MULTILINE)
RE_CODE      = re.compile(r'Code\s*No\s*[:\s]+([A-Z0-9]+)', re.I)
RE_DATE      = re.compile(r'Date\s*[:\s]+(\d{1,2}-[A-Za-z]+-\d{4})', re.I)
RE_SESSION   = re.compile(r'\((FN|AN)\)', re.I)
RE_PERIOD    = re.compile(r'Examination\s*,?\s*([A-Za-z]+-\d{4}|[A-Za-z]+\s+\d{4})', re.I)
RE_YEAR      = re.compile(r'(I{1,3}V?|IV|[1-4](?:st|nd|rd|th)?)\s*[-\s]?Year', re.I)
RE_SEM       = re.compile(r'(I{1,2}|[12](?:st|nd)?)\s*[-\s]?Sem(?:ester)?', re.I)
RE_EXAMTYPE  = re.compile(r'\(([^)]*(?:Regular|Supplementary)[^)]*)\)', re.I)
RE_MMARKS    = re.compile(r'Max\.?Marks\s*[:\s]*(\d+)', re.I)
RE_DEPT      = re.compile(r'\b(EEE|ECE|CSE|IT|ME|CE|CHEM|PHY|AIDS|AIML|CSD|DS)\b')
RE_BLOOM_LEGEND = re.compile(r'^(Remember|Understand|Apply|Anal[yz]e|Evaluate|Create)$', re.I)


# ═══════════════════════════════════════════════════════════════════════════════
# ML CLASSIFIER WRAPPER
# ═══════════════════════════════════════════════════════════════════════════════

class MLClassifier:
    """Wraps the trained LinearSVC + TF-IDF pipelines."""

    def __init__(self, models_dir: str):
        bloom_path = os.path.join(models_dir, "bloom_clf.joblib")
        diff_path  = os.path.join(models_dir, "diff_clf.joblib")
        self.bloom_clf = joblib.load(bloom_path) if os.path.exists(bloom_path) else None
        self.diff_clf  = joblib.load(diff_path)  if os.path.exists(diff_path)  else None
        if self.bloom_clf:
            print(f"  [ML] Bloom classifier loaded from {bloom_path}")
        if self.diff_clf:
            print(f"  [ML] Difficulty classifier loaded from {diff_path}")

    def _feature(self, question: str, marks: str, difficulty: str) -> str:
        marks_feat = str(float(marks)) if str(marks).replace('.','').isdigit() else '0'
        return f"{question} MARKS_{marks_feat} DIFF_{difficulty}"

    def predict_bloom(self, question: str, marks: str = "", difficulty: str = "Medium") -> tuple:
        """Returns (bloom_level, source) — 'ml' if classifier used, else 'keyword'."""
        if self.bloom_clf:
            feat = self._feature(question, marks, difficulty)
            lvl  = self.bloom_clf.predict([feat])[0]
            return lvl, "ml"
        found = None
        for word in re.split(r'\W+', question.lower()):
            word = word.rstrip('.,;:')
            if word in BLOOM_VERB_MAP:
                cand = BLOOM_VERB_MAP[word]
                if found is None or int(cand[1]) > int(found[1]):
                    found = cand
        return (found or "L2"), "keyword"

    def predict_difficulty(self, question: str, marks: str = "", bloom: str = "L2") -> str:
        if self.diff_clf:
            feat = self._feature(question, marks, bloom)
            return self.diff_clf.predict([feat])[0]
        try:
            m = float(marks)
            if m <= 2: return "Easy"
            if m <= 8: return "Medium"
            return "Hard"
        except (TypeError, ValueError):
            return BLOOM_TO_DIFF.get(bloom, "Medium")


# ═══════════════════════════════════════════════════════════════════════════════
# BLOOM RESOLUTION  (paper cell > inline tag > ML > keyword > marks)
# ═══════════════════════════════════════════════════════════════════════


def resolve_bloom(paper_value: str, question_text: str, marks_str: str,
                  doc_legend: dict, ml: MLClassifier) -> tuple:
    def make(lvl, src):
        lvl = lvl.upper()
        return lvl, src, BLOOM_LABELS.get(lvl, "")

    if paper_value:
        m = RE_BLOOM_TAG.search(paper_value)
        if m: return make(m.group(1), "paper")

    m = RE_BLOOM_TAG.search(question_text)
    if m: return make(m.group(1), "inline")

    if doc_legend:
        for word in re.split(r'\W+', question_text.lower()):
            if word in doc_legend:
                return make(doc_legend[word], "legend")

    diff_hint = BLOOM_TO_DIFF.get("L2", "Medium")
    lvl, src = ml.predict_bloom(question_text, marks_str, diff_hint)
    return make(lvl, src)


def difficulty_from_ml(question: str, marks: str, bloom: str, ml: MLClassifier) -> str:
    return ml.predict_difficulty(question, marks, bloom, ml)


# ═══════════════════════════════════════════════════════════════════════════════
# FIELD HELPERS
# ═══════════════════════════════════════════════════════════════════════════════


def extract_co(text: str) -> str:
    m = RE_CO.search(text)
    return re.sub(r'\s+', '', m.group(1)).upper() if m else ""


def extract_marks(text: str) -> str:
    m = RE_MARKS.search(text)
    return next((g for g in (m.groups() if m else []) if g), "")


def clean_question(text: str) -> str:
    t = re.sub(r'\[(\d+)\s*[Mm]\]',      '', text)
    t = re.sub(r'\(\d+\s*[Mm]arks?\)',    '', t, flags=re.I)
    t = re.sub(r'\(\d+\s*[Mm]\)',         '', t, flags=re.I)
    t = re.sub(r'\b\d+\s*[Mm]arks?\b',    '', t, flags=re.I)
    t = re.sub(r'[Mm]arks?\s*[:=]\s*\d+', '', t, flags=re.I)
    t = re.sub(r'\bL[1-6]\b',             '', t, flags=re.I)
    t = re.sub(r'\bCO\s*\d+\b',           '', t, flags=re.I)
    t = re.sub(r'^(?:Q\.?\s*)?\d+\s*[a-z]?\s*[.\)]\s*', '', t.lstrip(), flags=re.I)
    t = re.sub(r'^\([ivxIVXa-z]+\)\s*',   '', t.lstrip())
    return re.sub(r'\s{2,}', ' ', t).strip(" \t.,")


# ═══════════════════════════════════════════════════════════════════════════════
# DOCUMENT BLOOM LEGEND
# ═══════════════════════════════════════════════════════════════════════


def extract_bloom_legend(doc) -> dict:
    legend = {}
    for table in doc.tables:
        cells_flat = [c.text.strip() for row in table.rows for c in row.cells]
        has_verb  = any(RE_BLOOM_LEGEND.match(c) for c in cells_flat)
        has_level = any(RE_BLOOM_TAG.match(c) for c in cells_flat)
        if not (has_verb and has_level):
            continue
        for row in table.rows:
            row_cells = [c.text.strip() for c in row.cells]
            i = 0
            while i < len(row_cells) - 1:
                a, b = row_cells[i], row_cells[i+1]
                if RE_BLOOM_LEGEND.match(a) and RE_BLOOM_TAG.match(b):
                    legend[a.lower()] = b.upper()
                elif RE_BLOOM_TAG.match(a) and RE_BLOOM_LEGEND.match(b):
                    legend[b.lower()] = a.upper()
                i += 2
        if legend:
            break
    return legend


# ═══════════════════════════════════════════════════════════════════════════════
# METADATA EXTRACTION
# ═══════════════════════════════════════════════════════════════════════


def extract_metadata(doc, filename: str) -> dict:
    meta = dict(
        subject="", subject_code="", code="", date="", session="",
        exam_period="", year="", semester="", department="",
        exam_type="", max_marks=""
    )
    paras = [p.text for p in doc.paragraphs]

    for line in paras:
        line = line.strip()
        if not line: continue
        if not meta["code"]:
            m = RE_CODE.search(line)
            if m: meta["code"] = m.group(1).strip()
        if not meta["date"]:
            m = RE_DATE.search(line)
            if m: meta["date"] = m.group(1).strip()
        if not meta["session"]:
            m = RE_SESSION.search(line)
            if m: meta["session"] = m.group(1).upper()
        if not meta["max_marks"]:
            m = RE_MMARKS.search(line)
            if m: meta["max_marks"] = m.group(1).strip()
        if not meta["exam_period"]:
            m = RE_PERIOD.search(line)
            if m: meta["exam_period"] = m.group(1).strip()
        if not meta["year"]:
            m = RE_YEAR.search(line)
            if m: meta["year"] = m.group(0).strip()
        if not meta["semester"]:
            m = RE_SEM.search(line)
            if m: meta["semester"] = m.group(0).strip()
        if not meta["exam_type"]:
            m = RE_EXAMTYPE.search(line)
            if m: meta["exam_type"] = m.group(1).strip()
        if not meta["subject"] and RE_DEPT.search(line):
            skip = r'Note|Time|Max|Marks|Examination|B\.Tech|Answer|ANSWER'
            if not re.search(skip, line, re.I):
                subj = re.sub(r'\s*\(.*', '', line).strip()
                if len(subj) > 2:
                    meta["subject"] = subj
                codes = re.findall(r'\(([^)]+)\)', line)
                for c in codes:
                    if not RE_DEPT.search(c):
                        meta["subject_code"] = c.strip()
                        break
                depts = RE_DEPT.findall(line)
                meta["department"] = ", ".join(dict.fromkeys(depts))

    fname = os.path.splitext(filename)[0]
    if not meta["date"]:
        m = re.search(r'(\d{2}-\d{2}-\d{4})', fname)
        if m: meta["date"] = m.group(1)
    if not meta["department"]:
        depts = RE_DEPT.findall(fname)
        if depts: meta["department"] = ", ".join(dict.fromkeys(depts))
    if not meta["exam_type"]:
        if re.search(r'Supple', fname, re.I): meta["exam_type"] = "Supplementary"
        elif re.search(r'Regular', fname, re.I): meta["exam_type"] = "Regular"
    if not meta["subject"]:
        m = re.match(r'^[_\-\d]*[-_]([A-Z][A-Z0-9 _]*)[-_]', fname, re.I)
        if m: meta["subject"] = m.group(1).strip("_ ").replace("_", " ")

    return meta


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION MAP
# ═══════════════════════════════════════════════════════════════════════════════


def build_section_map(doc) -> dict:
    body = doc.element.body
    W    = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    smap, current, tidx = {}, "Unknown", 0
    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            txt = "".join(t.text for t in child.iter(f"{{{W}}}t") if t.text).strip()
            ms = RE_SECTION.search(txt)
            mu = RE_UNIT.search(txt)
            if ms:   current = f"Part {ms.group(1).upper()}"
            elif mu: current = f"Unit {mu.group(1).upper()}"
        elif tag == "tbl":
            smap[tidx] = current
            tidx += 1
    return smap


# ═══════════════════════════════════════════════════════════════════════════════
# TABLE DETECTION
# ═══════════════════════════════════════════════════════════════════════════════


def is_question_table(table) -> bool:
    if len(table.rows) < 2 or len(table.columns) < 3:
        return False
    hdr = " ".join(c.text.strip().upper() for c in table.rows[0].cells)
    return bool(re.search(r'BCLL|BLOOM|CO[S(]?|MARKS?', hdr))


# ═══════════════════════════════════════════════════════════════════════════════
# MODE A — TABLE PARSER
# ═══════════════════════════════════════════════════════════════════════════════


def parse_table(table, section: str, source: str, meta: dict,
                doc_legend: dict, ml: MLClassifier, id_ctr: int) -> tuple:
    rows_out = []
    header   = [c.text.strip().upper() for c in table.rows[0].cells]

    def find_col(*patterns):
        for i, h in enumerate(header):
            if h and any(re.search(p, h) for p in patterns):
                return i
        return None

    idx_bloom = find_col(r'BCLL', r'BLOOM', r'^BL$')
    idx_co    = find_col(r'CO\(?S\)?', r'^CO$')
    idx_marks = find_col(r'MARKS?')
    idx_no    = find_col(r'^\d*NO\.?$', r'^S\.?NO', r'^Q\.?NO', r'^NO$', r'^#$')
    idx_q     = find_col(r'QUESTION', r'DESCRIPTION')

    if idx_q is None:
        taken = {idx_bloom, idx_co, idx_marks, idx_no}
        best, bl = None, -1
        for ci in range(len(header)):
            if ci in taken: continue
            total = sum(len(r.cells[ci].text) for r in table.rows[1:]
                        if ci < len(r.cells))
            if total > bl:
                bl, best = total, ci
        idx_q = best if best is not None else (1 if len(header) >= 2 else 0)

    if idx_no is None:
        for ci in range(len(header)):
            if ci == idx_q: continue
            sample = [r.cells[ci].text.strip() for r in table.rows[1:]
                      if ci < len(r.cells)]
            if all(re.match(r'^\d{1,2}[.\)]*$', s) or s == '' for s in sample):
                idx_no = ci
                break

    def cell(row, idx):
        if idx is None or idx >= len(row.cells): return ""
        return row.cells[idx].text.strip()

    for row in table.rows[1:]:
        q_raw       = cell(row, idx_q)
        paper_bloom = cell(row, idx_bloom) if idx_bloom is not None else ""
        co_raw      = cell(row, idx_co)    if idx_co    is not None else ""
        marks_raw   = cell(row, idx_marks) if idx_marks is not None else ""
        q_no        = cell(row, idx_no).strip(" .\t") if idx_no is not None else ""

        if not q_raw or len(q_raw) < 10: continue
        if q_raw.upper() in ("OR","BCLL","MARKS","CO","CO(S)","Q.NO"): continue

        co      = extract_co(co_raw) or extract_co(q_raw)
        marks   = extract_marks(marks_raw) or extract_marks(q_raw)
        q_clean = clean_question(q_raw)
        if len(q_clean) < 5: continue

        bloom, b_src, b_label = resolve_bloom(paper_bloom, q_raw, marks, doc_legend, ml)
        difficulty = difficulty_from_ml(q_clean, marks, bloom, ml)

        rows_out.append({
            **meta,
            "id": id_ctr, "q_no": q_no,
            "question": q_clean,
            "bloom": bloom, "bloom_source": b_src, "bloom_label": b_label,
            "co": co, "marks": marks, "difficulty": difficulty,
            "section": section, "source": source,
        })
        id_ctr += 1

    return rows_out, id_ctr


# ═══════════════════════════════════════════════════════════════════════════════
# MODE B — INLINE PARAGRAPH PARSER
# ═══════════════════════════════════════════════════════════════════════


def looks_like_question(text: str) -> bool:
    t = text.strip()
    if not t or len(t) < 15: return False
    if re.match(r'^(?:Q\.?\s*)?\d+\s*[a-z]?\s*[.\)]\s*\S', t, re.I): return True
    if re.match(r'^\(\s*(?:[ivx]+|[a-z])\s*\)\s*\S', t, re.I): return True
    if re.match(r'^\d+\s{2,}\S', t): return True
    return False


def extract_inline_questions(doc, meta: dict, source: str,
                              doc_legend: dict, ml: MLClassifier, id_ctr: int) -> tuple:
    rows_out = []
    current_section = "Unknown"
    paras = [p.text for p in doc.paragraphs]

    i = 0
    while i < len(paras):
        line = paras[i].strip()
        ms = RE_SECTION.search(line)
        mu = RE_UNIT.search(line)
        if ms:   current_section = f"Part {ms.group(1).upper()}"
        elif mu: current_section = f"Unit {mu.group(1).upper()}"

        if not looks_like_question(line):
            i += 1
            continue

        q_lines, j, blank_run = [line], i + 1, 0
        while j < len(paras):
            nxt = paras[j].strip()
            if looks_like_question(nxt): break
            if not nxt:
                blank_run += 1
                if blank_run >= 2: break
                j += 1
                continue
            blank_run = 0
            q_lines.append(nxt)
            j += 1

        full_q  = " ".join(q_lines)
        nm      = RE_QNUM.match(line)
        q_no    = next((g for g in (nm.groups() if nm else []) if g), "")
        co      = extract_co(full_q)
        marks   = extract_marks(full_q)
        q_clean = clean_question(full_q)

        if len(q_clean) < 10:
            i = j; continue
        if re.match(r'^(OR|Note|Instructions?)\b', q_clean, re.I):
            i = j; continue

        bloom, b_src, b_label = resolve_bloom("", full_q, marks, doc_legend, ml)
        difficulty = difficulty_from_ml(q_clean, marks, bloom, ml)

        rows_out.append({
            **meta,
            "id": id_ctr, "q_no": q_no,
            "question": q_clean,
            "bloom": bloom, "bloom_source": b_src, "bloom_label": b_label,
            "co": co, "marks": marks, "difficulty": difficulty,
            "section": current_section, "source": source,
        })
        id_ctr += 1
        i = j

    return rows_out, id_ctr


# ═══════════════════════════════════════════════════════════════════════════════
# PROCESS ONE FILE
# ═══════════════════════════════════════════════════════════════════════════════


def process_file(filepath: str, id_ctr: int, ml: MLClassifier) -> tuple:
    source = os.path.basename(filepath)
    data   = []

    try:
        doc = Document(filepath)
    except Exception as e:
        print(f"  [SKIP] Cannot open {source}: {e}")
        return data, id_ctr

    all_text = " ".join(p.text for p in doc.paragraphs)
    readable = re.sub(r'[^\x20-\x7E]', '', all_text).strip()
    if len(readable) < 30 and not doc.tables:
        print(f"  [SKIP] Encrypted / empty: {source}")
        return data, id_ctr

    meta       = extract_metadata(doc, source)
    doc_legend = extract_bloom_legend(doc)
    q_tables   = [(i, t) for i, t in enumerate(doc.tables) if is_question_table(t)]

    if q_tables:
        section_map = build_section_map(doc)
        for t_idx, table in q_tables:
            section = section_map.get(t_idx, "Unknown")
            rows, id_ctr = parse_table(table, section, source, meta, doc_legend, ml, id_ctr)
            data.extend(rows)
        print(f"  [TABLE]  {source}  →  {len(data)} question(s)"
              + (f"  (legend={len(doc_legend)} verbs)" if doc_legend else ""))
    else:
        rows, id_ctr = extract_inline_questions(doc, meta, source, doc_legend, ml, id_ctr)
        data.extend(rows)
        if data:
            print(f"  [INLINE] {source}  →  {len(data)} question(s)")
        else:
            print(f"  [WARN]   {source}  →  0 questions (encrypted or unsupported format)")

    return data, id_ctr


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════


def main():
    parser = argparse.ArgumentParser(
        description="Extract questions from a single DOCX file using ML classifiers.")
    parser.add_argument("docx_file", help="Path to the .docx exam paper")
    parser.add_argument("--out",    default="",
                        help="Output CSV path (default: <docx_name>_questions.csv)")
    parser.add_argument("--models", default=DEFAULT_MODELS_DIR,
                        help=f"Folder containing bloom_clf.joblib + diff_clf.joblib "
                             f"(default: {DEFAULT_MODELS_DIR})")
    args = parser.parse_args()

    if not os.path.isfile(args.docx_file):
        print(f"Error: file not found: {args.docx_file}")
        sys.exit(1)

    out_file = args.out or (
        os.path.splitext(args.docx_file)[0] + "_questions.csv"
    )

    print(f"\n{'━'*60}")
    print(f"  SNIST Single-File Extractor  (ML-powered)")
    print(f"  Input  : {args.docx_file}")
    print(f"  Output : {out_file}")
    print(f"  Models : {args.models}")
    print(f"{'━'*60}\n")

    ml = MLClassifier(args.models)

    data, _ = process_file(args.docx_file, 1, ml)

    if not data:
        print("\n  No questions extracted.")
        sys.exit(0)

    df = pd.DataFrame(data)
    df["repeat_count"] = 1
    df["repeated_in"]  = ""
    for col in COLUMN_ORDER:
        if col not in df.columns:
            df[col] = ""
    df = df[[c for c in COLUMN_ORDER if c in df.columns]]
    df.to_csv(out_file, index=False)

    print(f"\n{'━'*60}")
    print(f"  ✓ Saved  {len(df)} question(s)  →  {out_file}")
    print(f"\n  Bloom distribution (ML-classified):")
    for v, c in df["bloom"].value_counts().sort_index().items():
        bar = "█" * int(30 * c / len(df))
        print(f"    {v} ({BLOOM_LABELS.get(v,'?'):10s})  {c:5d}  {bar}")
    print(f"\n  Difficulty distribution:")
    for v, c in df["difficulty"].value_counts().items():
        print(f"    {v:<8s}  {c:5d}")
    if df["subject"].iloc[0]:
        print(f"\n  Subject    : {df['subject'].iloc[0]}")
    if df["department"].iloc[0]:
        print(f"  Department : {df['department'].iloc[0]}")
    print(f"{'━'*60}\n")


if __name__ == "__main__":
    main()
