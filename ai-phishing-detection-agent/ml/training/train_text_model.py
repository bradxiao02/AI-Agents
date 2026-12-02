
"""Train and evaluate the phishing text classification model."""

import json
from pathlib import Path

import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from ml.training.data_utils import load_labeled_dataset


BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = BASE_DIR / "ml" / "datasets" / "text_dataset.csv"
ARTIFACT_DIR = BASE_DIR / "ml" / "artifacts"

MODEL_PATH = ARTIFACT_DIR / "text_classifier.joblib"
METRICS_PATH = ARTIFACT_DIR / "text_metrics.json"


def train_text_model():
    """Train, evaluate and save the text phishing classifier."""

    texts, labels = load_labeled_dataset(
        str(DATASET_PATH),
        "text",
    )

    if len(texts) < 20:
        raise ValueError(
            "At least 20 samples are required to begin training. "
            "Use a larger, representative dataset for meaningful evaluation."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=0.20,
        random_state=42,
        stratify=labels,
    )

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                ngram_range=(1, 2),
                max_features=20000,
                sublinear_tf=True,
            ),
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    metrics = {
        "model": "text_tfidf_logistic_regression",
        "version": "1.0.0",
        "samples": len(texts),
        "training_samples": len(X_train),
        "testing_samples": len(X_test),
        "accuracy": accuracy_score(y_test, predictions),
        "precision": precision_score(
            y_test,
            predictions,
            zero_division=0,
        ),
        "recall": recall_score(
            y_test,
            predictions,
            zero_division=0,
        ),
        "f1_score": f1_score(
            y_test,
            predictions,
            zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(
            y_test,
            predictions,
        ).tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            target_names=["legitimate", "phishing"],
            zero_division=0,
            output_dict=True,
        ),
    }

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": model,
            "model_name": "text_tfidf_logistic_regression",
            "model_version": "1.0.0",
        },
        MODEL_PATH,
    )

    METRICS_PATH.write_text(
        json.dumps(metrics, indent=4),
        encoding="utf-8",
    )

    print("Text model training completed.")
    print(json.dumps(metrics, indent=4))

    return metrics


if __name__ == "__main__":
    train_text_model()
