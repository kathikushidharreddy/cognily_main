"""Prediction helpers for Bloom and difficulty models."""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

MODEL_DIR = Path(__file__).resolve().parent / "models"
BLOOM_MODEL_PATH = MODEL_DIR / "bloom_model.pkl"
DIFF_MODEL_PATH = MODEL_DIR / "diff_model.pkl"

BLOOM_LABELS = {
    "L1": "Remember",
    "L2": "Understand",
    "L3": "Apply",
    "L4": "Analyze",
    "L5": "Evaluate",
    "L6": "Create",
}


def _load_pickle(path: Path) -> Any:
    with path.open("rb") as f:
        return pickle.load(f)


def load_models(
    bloom_path: Optional[str] = None,
    diff_path: Optional[str] = None,
) -> Tuple[Any, Any]:
    bloom_file = Path(bloom_path) if bloom_path else BLOOM_MODEL_PATH
    diff_file = Path(diff_path) if diff_path else DIFF_MODEL_PATH

    bloom_model = None
    diff_model = None

    if bloom_file.exists():
        bloom_model = _load_pickle(bloom_file)
    if diff_file.exists():
        diff_model = _load_pickle(diff_file)

    return bloom_model, diff_model


def _safe_str(value: Optional[str]) -> str:
    return (value or "").strip()


def _bloom_label_to_level(label: str) -> str:
    return BLOOM_LABELS.get(label.upper(), label)


def predict_single(
    question: str,
    difficulty: Optional[str] = None,
    marks: Optional[str] = None,
    bloom_model: Any = None,
    diff_model: Any = None,
) -> Dict[str, str]:
    question_text = _safe_str(question)
    difficulty_hint = _safe_str(difficulty)
    marks_str = _safe_str(marks)

    predicted_difficulty = difficulty_hint or ""
    if not predicted_difficulty and diff_model is not None:
        try:
            predicted_difficulty = diff_model.predict([question_text], marks=[marks_str])[0]
        except Exception:
            predicted_difficulty = "Medium"

    if not predicted_difficulty:
        predicted_difficulty = "Medium"

    predicted_bloom = "L2"
    bloom_level = "Understand"
    if bloom_model is not None:
        try:
            predicted_bloom = bloom_model.predict(
                [question_text],
                difficulty=[predicted_difficulty],
                marks=[marks_str],
            )[0]
            bloom_level = _bloom_label_to_level(predicted_bloom)
        except Exception:
            predicted_bloom = "L2"
            bloom_level = _bloom_label_to_level(predicted_bloom)
    else:
        bloom_level = _bloom_label_to_level(predicted_bloom)

    return {
        "difficulty": predicted_difficulty,
        "bloom": predicted_bloom,
        "bloom_level": bloom_level,
    }
