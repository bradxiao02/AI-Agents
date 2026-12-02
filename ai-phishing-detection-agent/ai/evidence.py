
"""Prepare validated detection evidence for AI explanations."""

import json
import math
from typing import Any


ALLOWED_SEVERITIES = {
    "low",
    "medium",
    "high",
    "critical",
}

ALLOWED_ANALYSIS_TYPES = {
    "email",
    "url",
    "message",
}


def sanitise_text(value: Any, max_length: int = 500) -> str:
    """Convert a value to bounded, control-character-clean text."""

    if value is None:
        return ""

    if isinstance(value, (dict, list, tuple)):
        try:
            text = json.dumps(
                value,
                ensure_ascii=False,
                default=str,
            )
        except (TypeError, ValueError):
            text = str(value)
    else:
        text = str(value)

    text = "".join(
        char for char in text
        if char in "\n\t" or ord(char) >= 32
    )

    return text[:max_length]


def prepare_evidence(
    analysis_type: str,
    findings: list[dict],
    ml_result: dict | None = None,
    risk_score: int | None = None,
    classification: str | None = None,
) -> dict:
    """Validate and prepare evidence for the AI explanation engine."""

    if analysis_type not in ALLOWED_ANALYSIS_TYPES:
        raise ValueError("Unsupported analysis type.")

    if risk_score is not None:
        if (
            isinstance(risk_score, bool)
            or not isinstance(risk_score, int)
            or not 0 <= risk_score <= 100
        ):
            raise ValueError(
                "Risk score must be an integer between 0 and 100."
            )

    if not isinstance(findings, list):
        raise ValueError("Findings must be provided as a list.")

    safe_findings = []

    for finding in findings[:30]:
        if not isinstance(finding, dict):
            continue

        severity = str(
            finding.get("severity", "low")
        ).lower()

        if severity not in ALLOWED_SEVERITIES:
            severity = "low"

        safe_findings.append({
            "engine": sanitise_text(
                finding.get("engine"),
                50,
            ),
            "indicator": sanitise_text(
                finding.get("indicator"),
                100,
            ),
            "description": sanitise_text(
                finding.get("description"),
                300,
            ),
            "severity": severity,
            "evidence": sanitise_text(
                finding.get("evidence"),
                500,
            ),
        })

    safe_ml_result = None

    if ml_result is not None:
        if not isinstance(ml_result, dict):
            raise ValueError("ML result must be a dictionary.")

        prediction = str(
            ml_result.get("prediction", "")
        ).lower()

        if prediction not in {"phishing", "legitimate"}:
            prediction = "unknown"

        probability = ml_result.get(
            "phishing_probability"
        )

        if probability is not None:
            if isinstance(probability, bool):
                raise ValueError("Invalid ML probability.")

            try:
                probability = float(probability)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "Invalid ML probability."
                ) from exc

            if (
                not math.isfinite(probability)
                or not 0 <= probability <= 1
            ):
                raise ValueError(
                    "ML probability must be between 0 and 1."
                )

        safe_ml_result = {
            "prediction": prediction,
            "phishing_probability": probability,
            "model": sanitise_text(
                ml_result.get("model"),
                100,
            ),
            "model_version": sanitise_text(
                ml_result.get("model_version"),
                30,
            ),
        }

    return {
        "analysis_type": analysis_type,
        "risk_score": risk_score,
        "classification": sanitise_text(
            classification,
            30,
        ),
        "findings": safe_findings,
        "ml_result": safe_ml_result,
    }
