
"""Shared finding structure for PhishShield AI."""

from datetime import datetime, timezone


VALID_SEVERITIES = {
    "info",
    "low",
    "medium",
    "high",
    "critical",
}


def create_finding(
    *,
    indicator,
    severity,
    confidence,
    description,
    evidence=None,
    source="rules",
    normalized_value=None,
):
    """Create a consistently structured security finding."""

    severity = str(severity).lower()

    if severity not in VALID_SEVERITIES:
        raise ValueError(f"Unsupported severity: {severity}")

    confidence = max(0.0, min(float(confidence), 1.0))
    indicator = str(indicator).strip()

    return {
        "engine": source,
        "indicator": indicator,
        "indicator_value": indicator,
        "normalized_value": (
            str(normalized_value).strip().lower()
            if normalized_value
            else indicator.lower()
        ),
        "severity": severity,
        "confidence": round(confidence, 4),
        "description": str(description),
        "evidence": str(evidence or ""),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
