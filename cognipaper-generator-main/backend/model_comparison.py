"""Train and save Bloom and difficulty models from a cleaned dataset."""

from __future__ import annotations

import argparse
import pickle
from pathlib import Path
from typing import List

import pandas as pd  # type: ignore
from sklearn.feature_extraction.text import TfidfVectorizer  # type: ignore
from sklearn.metrics import accuracy_score, classification_report  # type: ignore
from sklearn.model_selection import train_test_split  # type: ignore
from sklearn.pipeline import Pipeline  # type: ignore
from sklearn.svm import LinearSVC  # type: ignore

from app.utils.bloom_classifier import BloomClassifier


class DiffClassifier:
    MODEL_PATH = Path(__file__).resolve().parent / "models" / "diff_model.pkl"

    def __init__(self, ngram_range=(1, 3), max_features=60000, C=1.0):
        self.ngram_range = ngram_range
        self.max_features = max_features
        self.C = C
        self.pipeline = Pipeline([
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=ngram_range,
                    max_features=max_features,
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LinearSVC(
                    C=C,
                    class_weight="balanced",
                    max_iter=3000,
                ),
            ),
        ])

    @staticmethod
    def _build_text(questions: List[str], marks: List[str]) -> List[str]:
        return [f"{q} marks{mk}".strip() for q, mk in zip(questions, marks)]

    def fit(self, questions: List[str], y: List[str], marks: List[str]) -> "DiffClassifier":
        texts = self._build_text(questions, marks)
        self.pipeline.fit(texts, y)
        return self

    def predict(self, questions: List[str], marks: List[str]) -> List[str]:
        texts = self._build_text(questions, marks)
        return self.pipeline.predict(texts).tolist()

    def save(self, path: Path | str | None = None) -> None:
        path_obj = Path(path or self.MODEL_PATH)
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        with path_obj.open("wb") as f:
            pickle.dump(self, f)
        print(f"Difficulty model saved → {path_obj}")

    @classmethod
    def load(cls, path: Path | str | None = None) -> "DiffClassifier":
        path_obj = Path(path or cls.MODEL_PATH)
        with path_obj.open("rb") as f:
            return pickle.load(f)


def prepare_dataframe(data_path: Path) -> pd.DataFrame:
    df = pd.read_csv(data_path, low_memory=False)
    df = df[df["question"].notna() & df["bloom"].notna() & df["difficulty"].notna()].copy()
    df["question"] = df["question"].astype(str).str.strip()
    df["bloom"] = df["bloom"].astype(str).str.strip()
    df["difficulty"] = df["difficulty"].astype(str).str.strip()
    df["marks"] = df["marks"].fillna("").astype(str).str.strip()
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and save Bloom + Difficulty models.")
    parser.add_argument("--data", required=True, help="Path to dataset_clean.csv")
    parser.add_argument("--bloom-model", default="models/bloom_model.pkl", help="Output bloom model path")
    parser.add_argument("--diff-model", default="models/diff_model.pkl", help="Output difficulty model path")
    parser.add_argument("--test-size", type=float, default=0.2, help="Test holdout size")
    args = parser.parse_args()

    data_path = Path(args.data)
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {data_path}")

    df = prepare_dataframe(data_path)
    print(f"Loaded dataset: {len(df):,} rows")
    print(f"Bloom classes   : {sorted(df['bloom'].unique())}")
    print(f"Difficulty labels: {sorted(df['difficulty'].unique())}")

    bloom = BloomClassifier()
    diff = DiffClassifier()

    X = df["question"].tolist()
    y_bloom = df["bloom"].tolist()
    y_diff = df["difficulty"].tolist()
    marks = df["marks"].tolist()

    Xb_tr, Xb_te, yb_tr, yb_te, mb_tr, mb_te = train_test_split(
        X, y_bloom, marks, test_size=args.test_size, random_state=42, stratify=y_bloom
    )
    bloom.fit(Xb_tr, yb_tr, difficulty=["" for _ in mb_tr], marks=mb_tr)
    bloom_train_acc = accuracy_score(yb_tr, bloom.predict(Xb_tr, difficulty=["" for _ in mb_tr], marks=mb_tr))
    bloom_test_acc = accuracy_score(yb_te, bloom.predict(Xb_te, difficulty=["" for _ in mb_te], marks=mb_te))

    Xd_tr, Xd_te, yd_tr, yd_te, md_tr, md_te = train_test_split(
        X, y_diff, marks, test_size=args.test_size, random_state=42, stratify=y_diff
    )
    diff.fit(Xd_tr, yd_tr, md_tr)
    diff_train_acc = accuracy_score(yd_tr, diff.predict(Xd_tr, md_tr))
    diff_test_acc = accuracy_score(yd_te, diff.predict(Xd_te, md_te))

    bloom_path = Path(args.bloom_model).resolve()
    diff_path = Path(args.diff_model).resolve()
    bloom_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.parent.mkdir(parents=True, exist_ok=True)

    bloom.save(str(bloom_path))
    diff.save(diff_path)

    print("\n=== Model results ===")
    print(f"Bloom training accuracy     : {bloom_train_acc:.4f}")
    print(f"Bloom test accuracy         : {bloom_test_acc:.4f}")
    print("\nBloom classification report:")
    print(classification_report(yb_te, bloom.predict(Xb_te, difficulty=["" for _ in mb_te], marks=mb_te)))
    print(f"Difficulty training accuracy: {diff_train_acc:.4f}")
    print(f"Difficulty test accuracy    : {diff_test_acc:.4f}")
    print("\nDifficulty classification report:")
    print(classification_report(yd_te, diff.predict(Xd_te, md_te)))


if __name__ == "__main__":
    main()
