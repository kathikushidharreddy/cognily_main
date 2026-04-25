"""Bloom taxonomy classifier using machine learning."""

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


class BloomClassifier:
    """Machine learning classifier for Bloom taxonomy levels."""

    MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "bloom_model.pkl"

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
    def _build_text(questions: List[str], difficulties: List[str], marks: List[str]) -> List[str]:
        return [f"{q} difficulty{diff} marks{mk}".strip() for q, diff, mk in zip(questions, difficulties, marks)]

    def fit(self, questions: List[str], y: List[str], difficulties: List[str], marks: List[str]) -> "BloomClassifier":
        X = self._build_text(questions, difficulties, marks)
        self.pipeline.fit(X, y)
        return self

    def predict(self, questions: List[str], difficulties: List[str], marks: List[str]) -> List[str]:
        X = self._build_text(questions, difficulties, marks)
        return self.pipeline.predict(X).tolist()

    @classmethod
    def load(cls, path: str) -> "BloomClassifier":
        with open(path, "rb") as f:
            return pickle.load(f)

    def save(self, path: str) -> None:
        with open(path, "wb") as f:
            pickle.dump(self, f)


def main() -> None:
    """Train and save Bloom classifier model."""
    parser = argparse.ArgumentParser(description="Train Bloom classifier")
    parser.add_argument("--train", action="store_true", help="Train the model")
    parser.add_argument("--data", required=True, help="Path to training data CSV")
    parser.add_argument("--test-size", type=float, default=0.2, help="Test set size")
    parser.add_argument("--output", default=str(BloomClassifier.MODEL_PATH), help="Output model path")

    args = parser.parse_args()

    if not args.train:
        parser.error("--train is required")

    # Load data
    df = pd.read_csv(args.data)
    required_cols = ["question", "bloom", "difficulty", "marks"]
    if not all(col in df.columns for col in required_cols):
        raise ValueError(f"CSV must contain columns: {required_cols}")

    # Prepare data
    questions = df["question"].fillna("").astype(str).tolist()
    blooms = df["bloom"].fillna("L2").astype(str).str.upper().tolist()
    difficulties = df["difficulty"].fillna("Medium").astype(str).tolist()
    marks = df["marks"].fillna("5").astype(str).tolist()

    # Split data
    X_train, X_test, y_train, y_test, diff_train, diff_test, marks_train, marks_test = train_test_split(
        questions, blooms, difficulties, marks, test_size=args.test_size, random_state=42
    )

    # Train model
    model = BloomClassifier()
    model.fit(X_train, y_train, diff_train, marks_train)

    # Evaluate
    y_pred = model.predict(X_test, diff_test, marks_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred)

    print(f"Model accuracy: {accuracy:.3f}")
    print("\nClassification Report:")
    print(report)

    # Save model
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    model.save(args.output)
    print(f"Model saved to: {args.output}")


if __name__ == "__main__":
    main()