"""
Text extraction from PDF, DOCX, TXT files.
Parses extracted text into candidate Question rows.
"""
import re
from typing import List, Dict, Any

def extract_text(file_path: str, file_type: str) -> str:
    ext = file_type.lower().lstrip(".")
    if ext == "pdf":
        return _extract_pdf(file_path)
    elif ext == "docx":
        return _extract_docx(file_path)
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

def _extract_pdf(path: str) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        return f"[PDF extraction error: {e}]"

def _extract_docx(path: str) -> str:
    try:
        import docx2txt
        return docx2txt.process(path)
    except Exception as e:
        return f"[DOCX extraction error: {e}]"

def parse_questions(text: str) -> List[Dict[str, Any]]:
    """Heuristic parser: extract numbered questions from raw text."""
    from app.services.intelligence import classify_bloom, classify_difficulty

    lines = text.split("\n")
    questions = []
    current = []
    marks = None

    numbered_re = re.compile(r"^\s*(\d+)[.)\s]\s+(.+)")
    marks_re = re.compile(r"\[(\d+)\s*(?:marks?|m)\]|\((\d+)\s*(?:marks?|m)\)", re.I)
    part_re = re.compile(r"(section|part)\s*([ab])", re.I)

    def flush(buf, marks_val):
        if not buf:
            return
        text_joined = " ".join(buf).strip()
        if len(text_joined) < 10:
            return
        m_match = marks_re.search(text_joined)
        detected_marks = float(m_match.group(1) or m_match.group(2)) if m_match else marks_val
        p_match = part_re.search(text_joined)
        part = p_match.group(2).upper() if p_match else None
        bloom = classify_bloom(text_joined)
        difficulty = classify_difficulty(detected_marks)
        questions.append({
            "question_text": text_joined,
            "marks": detected_marks,
            "part": part,
            "bloom_level": bloom,
            "difficulty": difficulty,
            "unit": None,
            "subject": None,
            "qtype": None,
        })

    for line in lines:
        line = line.strip()
        if not line:
            continue
        m = numbered_re.match(line)
        if m:
            flush(current, marks)
            current = [m.group(2)]
        else:
            if current:
                current.append(line)

    flush(current, marks)
    return questions
