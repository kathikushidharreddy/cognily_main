from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from .extractor import normalize_extracted_text


@dataclass(frozen=True)
class QuestionDraft:
    question_text: str
    marks: int
    part: Optional[str]
    subject: str
    unit: str


_QUESTION_START_RE = re.compile(r"(?m)^\s*(?:Q\s*)?(?P<num>\d+)\s*(?:[.)-]|\s)\s*")
_PART_RE = re.compile(r"(?m)^\s*\(?\s*(?P<letter>[a-zA-Z])\s*\)\s*")
_MARKS_RE_NUMBER_FIRST = re.compile(r"(?i)\b(?P<marks>\d+)\s*marks?\b")
_MARKS_RE_LABEL_FIRST = re.compile(r"(?i)\bmarks?\s*[:\-]?\s*(?P<marks>\d+)\b")
_MARKS_RE_BRACKET_ONLY = re.compile(r"(?i)(?:\(|\[)\s*(?P<marks>\d{1,2})\s*(?:\)|\])")
_MARKS_RE_SUFFIX_M = re.compile(r"(?i)\b(?P<marks>\d{1,2})\s*m\b")
_PART_PAT = re.compile(r"^\s*Part\s*[-–—:]?\s*([A-Z])\b", re.IGNORECASE)
_OR_ONLY_PAT = re.compile(r"^\s*OR\s*$", re.IGNORECASE)
_MARKS_PAT = re.compile(r"(?:\(|\[)\s*(\d+)\s*(?:M|MARKS?)\s*(?:\)|\])", re.IGNORECASE)
_FROM_UNIT_PAT = re.compile(r"\bFrom\s+Unit\s*[-–—:]?\s*([IVX]+)\b", re.IGNORECASE)
_QNO_CELL_PAT = re.compile(r"^\s*(\d{1,3})\s*\.?\s*$")

_ROMAN_TO_INT = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
}


def _extract_marks(text: str) -> int:
    if not text:
        return 0

    m = _MARKS_RE_NUMBER_FIRST.search(text)
    if m:
        return int(m.group("marks"))

    m = _MARKS_RE_LABEL_FIRST.search(text)
    if m:
        return int(m.group("marks"))

    m = _MARKS_RE_BRACKET_ONLY.search(text)
    if m:
        return int(m.group("marks"))

    m = _MARKS_RE_SUFFIX_M.search(text)
    if m:
        return int(m.group("marks"))

    return 0


def _strip_marks_tokens(text: str) -> str:
    # Remove trailing "4 marks" fragments when they get embedded in text.
    text = re.sub(r"(?i)\b\d+\s*marks?\b", "", text)
    text = re.sub(r"(?i)\bmarks?\s*[:\-]?\s*\d+\b", "", text)
    text = re.sub(r"(?i)(?:\(|\[)\s*\d{1,2}\s*(?:\)|\])", "", text)
    text = re.sub(r"(?i)\b\d{1,2}\s*m\b", "", text)
    # Normalize whitespace afterwards.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_question_blocks(text: str) -> List[str]:
    matches = list(_QUESTION_START_RE.finditer(text))
    if not matches:
        # Fallback: treat whole text as a single block; downstream may still extract (a), (b).
        return [text.strip()] if text.strip() else []

    blocks: List[str] = []
    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end].strip()
        if block:
            blocks.append(block)
    return blocks


def _split_into_parts(block_text: str) -> List[tuple[str, str]]:
    parts = list(_PART_RE.finditer(block_text))
    if not parts or len(parts) == 1:
        # Treat as single question (parts usually show up at least twice).
        return []

    segments: List[tuple[str, str]] = []
    for i, m in enumerate(parts):
        start = m.end()
        end = parts[i + 1].start() if i + 1 < len(parts) else len(block_text)
        letter = m.group("letter").upper()
        seg = block_text[start:end].strip()
        if seg:
            segments.append((letter, seg))
    return segments


def extract_questions_from_text(text: str, *, subject: str, unit: str) -> List[QuestionDraft]:
    """
    Splits extracted text into question (and sub-part) drafts.
    Classification (difficulty/bloom/type) happens elsewhere.
    """
    normalized = normalize_extracted_text(text)
    if not normalized:
        return []

    drafts: List[QuestionDraft] = []
    blocks = _split_question_blocks(normalized)
    for block in blocks:
        # First, attempt to split (a)/(b)/(c) inside the block.
        part_segments = _split_into_parts(block)
        if part_segments:
            block_marks = _extract_marks(block)
            for letter, seg in part_segments:
                marks = _extract_marks(seg) or block_marks
                q_text = _strip_marks_tokens(seg)
                if not q_text:
                    continue
                drafts.append(
                    QuestionDraft(
                        question_text=q_text,
                        marks=marks,
                        part=letter,
                        subject=subject,
                        unit=unit,
                    )
                )
            continue

        # Otherwise treat the whole block as one question.
        marks = _extract_marks(block)
        q_text = _strip_marks_tokens(block)
        if not q_text:
            continue
        drafts.append(
            QuestionDraft(
                question_text=q_text,
                marks=marks,
                part=None,
                subject=subject,
                unit=unit,
            )
        )

    return drafts


def _roman_to_int(r: str) -> Optional[int]:
    return _ROMAN_TO_INT.get((r or "").strip().upper())


def _table_matrix(table) -> List[List[str]]:
    out: List[List[str]] = []
    for row in table.rows:
        r: List[str] = []
        for cell in row.cells:
            t = (cell.text or "").strip()
            t = re.sub(r"[ \t]+", " ", t)
            t = re.sub(r"\n{2,}", "\n", t)
            r.append(t)
        out.append(r)
    return out


def _best_question_text(cells: List[str]) -> str:
    candidates: List[str] = []
    for c in cells:
        if not c:
            continue
        if _OR_ONLY_PAT.fullmatch(c):
            continue
        if _QNO_CELL_PAT.fullmatch(c):
            continue
        if _MARKS_PAT.fullmatch(c):
            continue
        c2 = _MARKS_PAT.sub("", c).strip()
        if c2:
            candidates.append(c2)
    if not candidates:
        return ""
    return max(candidates, key=len).strip()


def _extract_unit_and_clean(text: str) -> Tuple[Optional[int], str]:
    if not text:
        return None, ""
    unit = None
    m = _FROM_UNIT_PAT.search(text)
    if m:
        unit = _roman_to_int(m.group(1))
        text = _FROM_UNIT_PAT.sub("", text).strip(" -–—:")
    return unit, text.strip()


def extract_questions_from_docx_tables(
    file_path: str,
    *,
    subject: str,
    default_unit: str,
) -> List[QuestionDraft]:
    """
    Robust DOCX table parser inspired by the provided extraction logic.
    Returns QuestionDraft rows for DB ingestion.
    """
    try:
        from docx import Document  # type: ignore
    except ImportError as e:
        raise RuntimeError("python-docx is required for DOCX table parsing") from e

    doc = Document(str(file_path))
    current_part = ""
    for p in doc.paragraphs:
        t = (p.text or "").strip()
        pm = _PART_PAT.match(t)
        if pm:
            current_part = pm.group(1).upper()

    drafts: List[QuestionDraft] = []

    for table in doc.tables:
        mat = _table_matrix(table)
        if not mat:
            continue

        for r in mat:
            cells = [c.strip() for c in r if c and c.strip()]
            if not cells:
                continue

            # Skip pure OR rows. Current DB schema has no or_group fields.
            if any(_OR_ONLY_PAT.fullmatch(c) for c in cells):
                continue

            qno = None
            for c in cells:
                m = _QNO_CELL_PAT.fullmatch(c)
                if m:
                    qno = m.group(1)
                    break
            if not qno:
                continue

            marks: Optional[int] = None
            for c in cells:
                mm = _MARKS_PAT.search(c)
                if mm:
                    marks = int(mm.group(1))
                    break

            qtext_raw = _best_question_text(cells)
            unit_num, qtext = _extract_unit_and_clean(qtext_raw)

            if not qtext:
                continue

            part = current_part
            # Preserve your intended rule-of-thumb.
            if marks == 2:
                part = "A"
            elif marks == 8:
                part = "B"

            # Keep qno in question text to preserve provenance.
            if qno:
                qtext = f"Q{qno}. {qtext}"

            resolved_unit = default_unit
            if unit_num is not None:
                resolved_unit = str(unit_num)

            drafts.append(
                QuestionDraft(
                    question_text=qtext,
                    marks=marks or 0,
                    part=part or None,
                    subject=subject,
                    unit=resolved_unit,
                )
            )

    return drafts

