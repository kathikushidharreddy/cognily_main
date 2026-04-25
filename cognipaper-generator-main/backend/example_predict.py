"""Example usage: load trained models and predict Bloom + difficulty for one question."""

from pathlib import Path

from predict import load_models, predict_single


def main() -> None:
    bloom_model, diff_model = load_models()
    if bloom_model is None or diff_model is None:
        raise SystemExit(
            "Missing model files. Train the models first with: "
            "python backend/bloom_classifier.py --train --data dataset_clean.csv "
            "and python backend/difficulty_classifier.py --train --data dataset_clean.csv"
        )

    question = "Analyze the time complexity of quicksort"
    result = predict_single(
        question,
        difficulty=None,
        marks=None,
        bloom_model=bloom_model,
        diff_model=diff_model,
    )

    print("Question:", question)
    print("Prediction:", result)


if __name__ == "__main__":
    main()
