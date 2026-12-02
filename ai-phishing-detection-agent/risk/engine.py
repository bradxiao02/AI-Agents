
"""Main risk assessment engine for PhishShield AI."""

import math

from risk.weights import (
    RULES_MAX_POINTS,
    ML_MAX_POINTS,
    THREAT_INTEL_MAX_POINTS,
    TOTAL_MAX_SCORE,
    SAFE_MAX_SCORE,
    SUSPICIOUS_MAX_SCORE,
    THREAT_INTEL_POINTS,
)

from risk.scoring import (
    clamp,
    normalize_confidence,
    calculate_rule_score,
)


class RiskAssessmentEngine:
    """Combine detection evidence into an explainable risk score."""

    def classify(self, score: float) -> str:
        """Convert a numerical score into a risk classification."""

        if not math.isfinite(float(score)):
            return "Unknown"

        if score <= SAFE_MAX_SCORE:
            return "Safe"

        if score <= SUSPICIOUS_MAX_SCORE:
            return "Suspicious"

        return "High Risk"

    def _calculate_ml_score(self, ml_result):
        """Calculate the ML contribution."""

        if not isinstance(ml_result, dict):
            return 0.0, None, "ML result unavailable."

        probability = ml_result.get("phishing_probability")

        try:
            probability = float(probability)
        except (TypeError, ValueError, OverflowError):
            return 0.0, None, "ML probability was missing or invalid."

        if not math.isfinite(probability):
            return 0.0, None, "ML probability was not finite."

        if not 0.0 <= probability <= 1.0:
            return 0.0, None, "ML probability was outside the valid range."

        score = probability * ML_MAX_POINTS

        return round(score, 2), round(probability, 4), None

    def _calculate_threat_intel_score(self, intelligence_results):
        """Calculate threat-intelligence contribution."""

        if intelligence_results is None:
            return 0.0, [], None

        if isinstance(intelligence_results, dict):
            intelligence_results = [intelligence_results]

        if not isinstance(intelligence_results, list):
            return 0.0, [], "Threat intelligence data was invalid."

        unique_indicators = {}

        for result in intelligence_results:
            if not isinstance(result, dict):
                continue

            source_status = str(
                result.get("source_status", "success")
            ).strip().lower()

            if source_status in {"unavailable", "error"}:
                continue

            reputation = str(
                result.get("reputation", "unknown")
            ).strip().lower()

            base_points = THREAT_INTEL_POINTS.get(reputation)

            if base_points is None:
                continue

            confidence = normalize_confidence(
                result.get("confidence"),
                default=1.0,
            )

            points = base_points * confidence

            indicator = (
                result.get("normalized_value")
                or result.get("indicator_value")
                or result.get("indicator")
                or "Unknown indicator"
            )

            key = str(indicator).strip().lower()

            if not key:
                key = "unknown indicator"

            existing = unique_indicators.get(key)

            if existing is None or points > existing["points"]:
                unique_indicators[key] = {
                    "indicator": str(indicator),
                    "reputation": reputation,
                    "points": round(points, 2),
                    "provider": str(
                        result.get("provider", "Unknown")
                    ),
                }

        contributions = sorted(
            unique_indicators.values(),
            key=lambda item: item["points"],
            reverse=True,
        )

        raw_score = sum(
            item["points"] for item in contributions
        )

        score = min(raw_score, THREAT_INTEL_MAX_POINTS)

        return round(score, 2), contributions, None

    def assess(
        self,
        findings=None,
        ml_result=None,
        threat_intelligence=None,
    ):
        """Generate a complete risk assessment."""

        limitations = []

        # 1. Rule-based assessment
        rule_score, rule_contributions = calculate_rule_score(
            findings if findings is not None else [],
            RULES_MAX_POINTS,
        )

        # 2. Machine-learning assessment
        ml_score, ml_probability, ml_error = (
            self._calculate_ml_score(ml_result)
        )

        if ml_error:
            limitations.append(ml_error)

        # 3. Threat-intelligence assessment
        (
            intelligence_score,
            intelligence_contributions,
            intelligence_error,
        ) = self._calculate_threat_intel_score(
            threat_intelligence
        )

        if intelligence_error:
            limitations.append(intelligence_error)

        # 4. Determine source availability.
        # An empty list means the source ran but returned no findings.
        # None means the source was not available or was not run.
        rules_available = findings is not None
        ml_available = ml_probability is not None
        intelligence_available = (
            threat_intelligence is not None
            and intelligence_error is None
        )

        any_engine_available = (
            rules_available
            or ml_available
            or intelligence_available
        )

        # 5. Aggregate scores
        raw_score = (
            rule_score
            + ml_score
            + intelligence_score
        )

        final_score = round(
            clamp(raw_score, 0.0, TOTAL_MAX_SCORE)
        )

        classification = (
            self.classify(final_score)
            if any_engine_available
            else "Unknown"
        )

        # 6. Track engine availability
        engines = {
            "rules": {
                "available": rules_available,
                "score": rule_score,
                "maximum_points": RULES_MAX_POINTS,
            },
            "ml": {
                "available": ml_available,
                "score": ml_score,
                "maximum_points": ML_MAX_POINTS,
            },
            "threat_intelligence": {
                "available": intelligence_available,
                "score": intelligence_score,
                "maximum_points": THREAT_INTEL_MAX_POINTS,
            },
        }

        # 7. Collect contributing factors
        contributing_factors = []

        for item in rule_contributions:
            contributing_factors.append({
                "source": "rules",
                **item,
            })

        for item in intelligence_contributions:
            contributing_factors.append({
                "source": "threat_intelligence",
                **item,
            })

        if ml_probability is not None and ml_score > 0:
            contributing_factors.append({
                "source": "machine_learning",
                "indicator": "Phishing probability",
                "severity": "model prediction",
                "points": ml_score,
                "description": (
                    f"ML model phishing probability: "
                    f"{ml_probability:.1%}"
                ),
            })

        contributing_factors.sort(
            key=lambda item: item["points"],
            reverse=True,
        )

        # 8. Return structured assessment
        return {
            "risk_score": final_score,
            "classification": classification,
            "assessment_status": (
                "available" if any_engine_available else "unavailable"
            ),
            "score_breakdown": {
                "rules": rule_score,
                "machine_learning": ml_score,
                "threat_intelligence": intelligence_score,
                "total": final_score,
            },
            "engine_status": engines,
            "contributing_factors": contributing_factors,
            "limitations": limitations,
            "scoring_policy": {
                "maximum_score": TOTAL_MAX_SCORE,
                "safe_range": "0-29",
                "suspicious_range": "30-69",
                "high_risk_range": "70-100",
            },
        }


# Convenient reusable instance.
risk_engine = RiskAssessmentEngine()
