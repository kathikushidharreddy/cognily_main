from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from docx2txt import process as docx2txt_process
from pypdf import PdfReader


FileType = Literal["pdf", "docx"]


def extract_text(file_path: str, file_type: FileType) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(str(path))

    if file_type == "pdf":
        return _extract_pdf_text(str(path))
    if file_type == "docx":
        return _extract_docx_text(str(path))

    raise ValueError(f"Unsupported file type: {file_type}")


def _extract_pdf_text(file_path: str) -> str:
    reader = PdfReader(file_path)
    texts = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        texts.append(page_text)
    return "\n".join(texts)


def _extract_docx_text(file_path: str) -> str:
    return docx2txt_process(file_path) or ""


def normalize_extracted_text(text: str) -> str:
    # Normalize newlines and common OCR/PDF artifacts.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ")  # non-breaking spaces
    text = re.sub(r"-\n(\w)", r"\1", text)  # join broken words like "exam-\nple"
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

