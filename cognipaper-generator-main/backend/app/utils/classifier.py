from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from ..models import BloomLevel, DifficultyLevel, QuestionType

try:
    from .bloom_classifier import BloomClassifier
except ImportError:
    BloomClassifier = None  # type: ignore[assignment]

try:
    from .difficulty_classifier import DifficultyClassifier
except ImportError:
    DifficultyClassifier = None  # type: ignore[assignment]

_BLOOM_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "bloom_model.pkl"
_DIFF_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "difficulty_model.pkl"
_bloom_model: Optional["BloomClassifier"] = None
_diff_model: Optional["DifficultyClassifier"] = None


def _load_bloom_model() -> Optional["BloomClassifier"]:
    global _bloom_model
    if _bloom_model is not None:
        return _bloom_model

    if BloomClassifier is None:
        return None

    try:
        if _BLOOM_MODEL_PATH.exists():
            _bloom_model = BloomClassifier.load(str(_BLOOM_MODEL_PATH))
        return _bloom_model
    except Exception:
        return None


def _load_diff_model() -> Optional["DifficultyClassifier"]:
    global _diff_model
    if _diff_model is not None:
        return _diff_model

    if DifficultyClassifier is None:
        return None

    try:
        if _DIFF_MODEL_PATH.exists():
            _diff_model = DifficultyClassifier.load(str(_DIFF_MODEL_PATH))
        return _diff_model
    except Exception:
        return None


_DIFF_HINT_PAT = re.compile(r"(?i)\b(?:difficulty|difficulty level|level)\s*[:\-]?\s*(easy|medium|hard)\b")
_BLOOM_HINT_PAT = re.compile(
    r"(?i)\b(?:bloom(?:'s)?\s*level|bloom level|bloom)\s*[:\-]?\s*(L[1-6]|remember|understand|apply|analyze|evaluate|create)\b"
)


def _map_bloom_label(label: str) -> BloomLevel:
    label = (label or "").strip().upper()
    return {
        "L1": BloomLevel.remember,
        "REMEMBER": BloomLevel.remember,
        "L2": BloomLevel.understand,
        "UNDERSTAND": BloomLevel.understand,
        "L3": BloomLevel.apply,
        "APPLY": BloomLevel.apply,
        "L4": BloomLevel.analyze,
        "ANALYZE": BloomLevel.analyze,
        "L5": BloomLevel.evaluate,
        "EVALUATE": BloomLevel.evaluate,
        "L6": BloomLevel.create,
        "CREATE": BloomLevel.create,
    }.get(label, BloomLevel.understand)


def _map_diff_label(label: str) -> DifficultyLevel:
    label = (label or "").strip().lower()
    return {
        "easy": DifficultyLevel.easy,
        "medium": DifficultyLevel.medium,
        "hard": DifficultyLevel.hard,
    }.get(label, DifficultyLevel.medium)


def normalize_for_classification(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def _difficulty_heuristic(question_text: str, marks: int) -> DifficultyLevel:
    if marks <= 5:
        return DifficultyLevel.easy
    if 6 <= marks <= 10:
        return DifficultyLevel.medium
    return DifficultyLevel.hard


def _bloom_heuristic(question_text: str, marks: int = 0) -> BloomLevel:
    text = normalize_for_classification(question_text)

    # Order matters: more specific levels first.
    if any(k in text for k in ["define", "list"]):
        return BloomLevel.remember
    if any(k in text for k in ["explain", "describe", "summarize"]):
        return BloomLevel.understand
    if any(k in text for k in ["solve", "calculate", "compute", "use", "apply"]):
        return BloomLevel.apply
    if any(k in text for k in ["analyze", "compare", "differentiate", "contrast"]):
        return BloomLevel.analyze

    # Fallback: most questions are explanatory/theoretical in practice.
    return BloomLevel.understand


def _extract_difficulty_label(question_text: str) -> Optional[DifficultyLevel]:
    match = _DIFF_HINT_PAT.search(question_text)
    if not match:
        return None
    return _map_diff_label(match.group(1))


def _extract_bloom_label(question_text: str) -> Optional[BloomLevel]:
    match = _BLOOM_HINT_PAT.search(question_text)
    if not match:
        return None
    return _map_bloom_label(match.group(1))


def extract_difficulty(question_text: str, marks: int) -> DifficultyLevel:
    return _extract_difficulty_label(question_text) or _difficulty_heuristic(question_text, marks)


def extract_bloom(question_text: str, marks: int = 0) -> BloomLevel:
    return _extract_bloom_label(question_text) or _bloom_heuristic(question_text, marks)


def _predict_difficulty(question_text: str, marks: int) -> tuple[DifficultyLevel, bool]:
    if model := _load_diff_model():
        try:
            label = model.predict([question_text])[0]
            return _map_diff_label(label), True
        except Exception:
            pass
    return _difficulty_heuristic(question_text, marks), False


def _predict_bloom(question_text: str, marks: int = 0) -> tuple[BloomLevel, bool]:
    if model := _load_bloom_model():
        try:
            predicted_difficulty, _ = _predict_difficulty(question_text, marks)
            label = model.predict(
                [question_text],
                difficulty=[predicted_difficulty.value],
                marks=[str(marks)],
            )[0]
            return _map_bloom_label(str(label)), True
        except Exception:
            pass
    return _bloom_heuristic(question_text, marks), False


def predict_difficulty(question_text: str, marks: int) -> DifficultyLevel:
    predicted, _ = _predict_difficulty(question_text, marks)
    return predicted


def predict_bloom(question_text: str, marks: int = 0) -> BloomLevel:
    predicted, _ = _predict_bloom(question_text, marks)
    return predicted


def resolve_difficulty(question_text: str, marks: int) -> DifficultyLevel:
    extracted = extract_difficulty(question_text, marks)
    predicted, used_model = _predict_difficulty(question_text, marks)
    if not used_model or extracted == predicted:
        return extracted
    return predicted


def resolve_bloom(question_text: str, marks: int = 0) -> BloomLevel:
    extracted = extract_bloom(question_text, marks)
    predicted, used_model = _predict_bloom(question_text, marks)
    if not used_model or extracted == predicted:
        return extracted
    return predicted


def difficulty_from_marks(question_text: str, marks: int) -> DifficultyLevel:
    return predict_difficulty(question_text, marks)


def bloom_from_text(question_text: str, marks: int = 0) -> BloomLevel:
    return predict_bloom(question_text, marks)


def question_type_from_text(question_text: str) -> QuestionType:
    text = normalize_for_classification(question_text)
    if any(k in text for k in ["solve", "calculate", "compute", "derive", "prove"]):
        return QuestionType.problem
    return QuestionType.theory

