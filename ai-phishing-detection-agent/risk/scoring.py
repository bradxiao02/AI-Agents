
"""Scoring utilities for the PhishShield AI risk engine."""

import math

from risk.weights import (
    SEVERITY_POINTS,
    DEFAULT_FINDING_CONFIDENCE,
    DEFAULT_RULE_RELIABILITY,
    MIN_CONFIDENCE,
    MAX_CONFIDENCE,
)


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Keep a numeric value within a defined range."""
    return max(minimum, min(value, maximum))


def normalize_confidence(
    value,
    default=DEFAULT_FINDING_CONFIDENCE,
):
    """Normalize confidence to a finite value between 0 and 1."""

    try:
        confidence = float(value)

        if not math.isfinite(confidence):
            confidence = default

    except (TypeError, ValueError, OverflowError):
        confidence = default

    return clamp(
        confidence,
        MIN_CONFIDENCE,
        MAX_CONFIDENCE,
    )


def calculate_rule_contributions(findings):
    """
    Calculate rule-based contributions.

    Duplicate indicators contribute only their highest individual
    contribution, preventing repeated evidence from inflating scores.
    """

    unique_findings = {}

    if not isinstance(findings, (list, tuple)):
        return []

    for index, finding in enumerate(findings):

        if not isinstance(finding, dict):
            continue

        severity = str(
            finding.get("severity", "low")
        ).strip().lower()

        base_points = SEVERITY_POINTS.get(severity)

        if base_points is None:
            continue

        confidence = normalize_confidence(
            finding.get("confidence")
        )

        reliability = normalize_confidence(
            finding.get(
                "reliability",
                DEFAULT_RULE_RELIABILITY,
            ),
            default=DEFAULT_RULE_RELIABILITY,
        )

        contribution = base_points * confidence * reliability

        indicator = (
            finding.get("normalized_value")
            or finding.get("indicator_value")
            or finding.get("indicator")
        )

        normalized_indicator = (
            str(indicator).strip().lower()
            if indicator is not None
            else ""
        )

        if normalized_indicator:
            deduplication_key = normalized_indicator
        else:
            description = str(
                finding.get("description", "")
            ).strip()

            engine = str(
                finding.get("engine", "rules")
            ).strip()

            deduplication_key = (
                f"finding:{engine}:{description}:{index}"
            )

        existing = unique_findings.get(deduplication_key)

        if existing is None or contribution > existing["points"]:
            unique_findings[deduplication_key] = {
                "indicator": (
                    normalized_indicator or "General finding"
                ),
                "severity": severity,
                "points": contribution,
                "description": str(
                    finding.get("description", "Security finding")
                ),
            }

    return sorted(
        unique_findings.values(),
        key=lambda item: item["points"],
        reverse=True,
    )


def calculate_rule_score(findings, maximum_points):
    """Calculate a capped rule-based score."""

    try:
        maximum_points = float(maximum_points)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "Maximum points must be a valid number."
        ) from exc

    if not math.isfinite(maximum_points) or maximum_points < 0:
        raise ValueError(
            "Maximum points must be finite and non-negative."
        )

    contributions = calculate_rule_contributions(findings)

    raw_score = sum(
        item["points"] for item in contributions
    )

    score = min(raw_score, maximum_points)

    return round(score, 2), contributions
