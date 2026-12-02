from pathlib import Path

import joblib
import pandas as pd

from ml.features.url_features import extract_url_features


BASE_DIR = Path(__file__).resolve().parents[2]

ARTIFACT_DIR = BASE_DIR / "ml" / "artifacts"

URL_MODEL_PATH = ARTIFACT_DIR / "url_classifier.joblib"
TEXT_MODEL_PATH = ARTIFACT_DIR / "text_classifier.joblib"


def _load_model(model_path: Path):
    if not model_path.exists():
        raise FileNotFoundError(
            f"Model artifact not found: {model_path.name}. "
            "Train the model before requesting predictions."
        )

    # Only load model artifacts created and trusted by this application.
    return joblib.load(model_path)


def _format_prediction(model_bundle, probability: float) -> dict:
    probability = float(probability)

    return {
        "engine": "ml_engine",
        "prediction": (
            "phishing" if probability >= 0.5 else "legitimate"
        ),
        "phishing_probability": round(probability, 4),
        "model": model_bundle.get("model_name", "unknown"),
        "model_version": model_bundle.get("model_version", "unknown"),
    }


def predict_url(url: str) -> dict:
    model_bundle = _load_model(URL_MODEL_PATH)

    features = extract_url_features(url)

    dataframe = pd.DataFrame([features])

    dataframe = dataframe[
        model_bundle["feature_columns"]
    ]

    model = model_bundle["model"]

    probabilities = model.predict_proba(dataframe)[0]

    phishing_index = list(model.classes_).index(1)

    return _format_prediction(
        model_bundle,
        probabilities[phishing_index],
    )


def predict_text(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text content cannot be empty.")

    model_bundle = _load_model(TEXT_MODEL_PATH)

    model = model_bundle["model"]

    probabilities = model.predict_proba([text])[0]

    classifier = model.named_steps["classifier"]

    phishing_index = list(classifier.classes_).index(1)

    return _format_prediction(
        model_bundle,
        probabilities[phishing_index],
    )