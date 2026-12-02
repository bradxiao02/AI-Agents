
"""Central analysis orchestrator for PhishShield AI."""

import logging
import math

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from application.models import AnalysisRequest, AnalysisResult
from application.indicator_extractor import extract_external_urls

from detection import rule_engine
from risk import risk_engine
from threat_intel.manager import threat_intel_manager

from ml.integration import MLAnalysisAdapter
from ai.integration import AIExplanationAdapter


logger = logging.getLogger(__name__)


class AnalysisOrchestrator:
    """Coordinate phishing detection, intelligence and assessment."""

    def __init__(
        self,
        ml_analyzer=None,
        explanation_generator=None,
        rules=None,
        risk_assessor=None,
        intelligence_manager=None,
        max_workers=4,
    ):
        if (
            isinstance(max_workers, bool)
            or not isinstance(max_workers, int)
            or max_workers < 1
        ):
            raise ValueError("max_workers must be a positive integer.")

        self.rules = rules if rules is not None else rule_engine

        self.ml_analyzer = (
            ml_analyzer if ml_analyzer is not None
            else MLAnalysisAdapter()
        )

        self.explanation_generator = (
            explanation_generator if explanation_generator is not None
            else AIExplanationAdapter()
        )

        self.risk_assessor = (
            risk_assessor if risk_assessor is not None
            else risk_engine
        )

        self.intelligence_manager = (
            intelligence_manager if intelligence_manager is not None
            else threat_intel_manager
        )

        self.max_workers = min(max_workers, 8)

    # ---------------------------------------------------------
    # RULE-BASED DETECTION
    # ---------------------------------------------------------

    def _run_rules(self, content, analysis_type):
        """Run the appropriate specialised rule detector."""

        method_names = {
            "email": "analyze_email",
            "url": "analyze_url",
            "message": "analyze_message",
        }

        try:
            method_name = method_names.get(analysis_type)

            if method_name is None:
                raise ValueError("Unsupported analysis type.")

            analyzer = getattr(self.rules, method_name)
            result = analyzer(content)

            if not isinstance(result, dict):
                raise ValueError("Invalid rule engine response.")

            if result.get("status") != "completed":
                return {
                    **result,
                    "status": "failed",
                    "findings": [],
                }

            findings = result.get("findings")

            if not isinstance(findings, list):
                raise ValueError("Rule engine returned invalid findings.")

            return {
                **result,
                "findings": findings,
            }

        except Exception:
            logger.exception("Rule-based analysis failed.")

            return {
                "status": "failed",
                "findings": [],
                "count": 0,
                "error": "Rule-based analysis could not be completed.",
            }

    # ---------------------------------------------------------
    # MACHINE LEARNING
    # ---------------------------------------------------------

    def _run_ml(self, content, analysis_type):
        """Run the configured ML analysis adapter."""

        if self.ml_analyzer is None:
            return {
                "status": "unavailable",
                "prediction": None,
                "phishing_probability": None,
                "error": "ML analyzer is not configured.",
            }

        try:
            result = self.ml_analyzer(content, analysis_type)

            if not isinstance(result, dict):
                raise ValueError("Invalid ML response.")

            result = dict(result)
            probability = result.get("phishing_probability")

            if probability is not None:
                if isinstance(probability, bool):
                    raise ValueError("Invalid ML probability.")

                probability = float(probability)

                if (
                    not math.isfinite(probability)
                    or not 0 <= probability <= 1
                ):
                    raise ValueError(
                        "ML probability must be between 0 and 1."
                    )

                result["phishing_probability"] = probability

            return result

        except Exception:
            logger.exception("Machine learning analysis failed.")

            return {
                "status": "failed",
                "engine": "ml_engine",
                "prediction": None,
                "phishing_probability": None,
                "error": "ML analysis could not be completed.",
            }

    # ---------------------------------------------------------
    # THREAT INTELLIGENCE
    # ---------------------------------------------------------

    def _run_threat_intelligence(self, content, analysis_type):
        """Look up extracted URLs using configured providers."""

        if not getattr(self.intelligence_manager, "enabled", False):
            return None

        try:
            urls = extract_external_urls(content, analysis_type)

            if not urls:
                return None

        except Exception:
            logger.exception("External indicator extraction failed.")
            return None

        results = []

        for url in urls:
            try:
                lookup = self.intelligence_manager.lookup(url, "url")

                if not isinstance(lookup, dict):
                    continue

                lookup_status = lookup.get("status", "unknown")
                provider_results = lookup.get("results", [])

                if not isinstance(provider_results, list):
                    continue

                for item in provider_results:
                    if isinstance(item, dict):
                        result = dict(item)
                        result["lookup_status"] = lookup_status
                        results.append(result)

            except Exception:
                logger.exception("Threat intelligence lookup failed.")

        return results

    # ---------------------------------------------------------
    # ENGINE AVAILABILITY
    # ---------------------------------------------------------

    def _engine_availability(
        self,
        rule_result,
        ml_result,
        intel_results,
        ai_result,
    ):
        """Summarise engine availability and execution status."""

        ml_status = ml_result.get("status", "unknown")

        intel_enabled = getattr(
            self.intelligence_manager,
            "enabled",
            False,
        )

        successful_intel = any(
            item.get("source_status") in {"success", "not_found"}
            for item in (intel_results or [])
        )

        if not intel_enabled:
            intel_status = "disabled"
        elif intel_results is None:
            intel_status = "no_indicators"
        elif successful_intel:
            intel_status = "completed"
        else:
            intel_status = "unavailable"

        return {
            "rules": {
                "available": rule_result.get("status") == "completed",
                "status": rule_result.get("status"),
            },
            "machine_learning": {
                "available": (
                    ml_status == "completed"
                    and ml_result.get("phishing_probability") is not None
                ),
                "status": ml_status,
            },
            "threat_intelligence": {
                "available": successful_intel,
                "enabled": intel_enabled,
                "status": intel_status,
            },
            "ai_explanation": {
                "available": ai_result.get("status") == "completed",
                "status": ai_result.get("status"),
            },
        }

    # ---------------------------------------------------------
    # AI EXPLANATION
    # ---------------------------------------------------------

    def _generate_explanation(self, payload):
        """Generate an evidence-grounded AI explanation."""

        if self.explanation_generator is None:
            return {
                "status": "unavailable",
                "summary": "AI explanation service is not configured.",
            }

        try:
            result = self.explanation_generator(payload)

            if hasattr(result, "model_dump"):
                result = result.model_dump(mode="json")

            if not isinstance(result, dict):
                raise ValueError("Invalid AI explanation response.")

            status = result.get("status", "failed")

            if status not in {"completed", "unavailable", "failed"}:
                status = "failed"

            return {
                **result,
                "status": status,
            }

        except Exception:
            logger.exception("AI explanation generation failed.")

            return {
                "status": "failed",
                "engine": "ai_engine",
                "summary": "AI explanation could not be generated.",
                "explanation": (
                    "Detection results remain available. "
                    "The AI failure does not affect risk assessment."
                ),
            }

    # ---------------------------------------------------------
    # MAIN ANALYSIS WORKFLOW
    # ---------------------------------------------------------

    def analyze(self, analysis_type, content):
        """Execute a complete phishing analysis workflow."""

        request = AnalysisRequest(
            analysis_type=analysis_type,
            content=content,
        )

        started_at = datetime.now(timezone.utc)

        # Run independent detection engines concurrently.
        with ThreadPoolExecutor(
            max_workers=self.max_workers
        ) as executor:

            rule_future = executor.submit(
                self._run_rules,
                request.content,
                request.analysis_type,
            )

            ml_future = executor.submit(
                self._run_ml,
                request.content,
                request.analysis_type,
            )

            intel_future = executor.submit(
                self._run_threat_intelligence,
                request.content,
                request.analysis_type,
            )

            rule_result = rule_future.result()
            ml_result = ml_future.result()
            intelligence_results = intel_future.result()

        # Never interpret failed rules as a clean result.
        rules_available = rule_result.get("status") == "completed"

        findings = (
            rule_result.get("findings", [])
            if rules_available
            else None
        )

        usable_ml_result = (
            ml_result
            if (
                ml_result.get("status") == "completed"
                and ml_result.get("phishing_probability") is not None
            )
            else None
        )

        # Only usable intelligence results contribute to risk.
        usable_intelligence = None

        if intelligence_results is not None:
            usable_intelligence = [
                item
                for item in intelligence_results
                if item.get("source_status") in {"success", "not_found"}
            ]

            if not usable_intelligence:
                usable_intelligence = None

        # Calculate authoritative risk assessment.
        try:
            assessment = self.risk_assessor.assess(
                findings=findings,
                ml_result=usable_ml_result,
                threat_intelligence=usable_intelligence,
            )

            if not isinstance(assessment, dict):
                raise ValueError("Invalid risk assessment response.")

        except Exception as exc:
            logger.exception("Risk assessment failed.")
            raise RuntimeError(
                "Analysis could not produce a reliable risk assessment."
            ) from exc

        limitations = list(assessment.get("limitations", []))

        if not rules_available:
            limitations.append(
                "Rule-based analysis did not complete successfully."
            )

        if ml_result.get("status") in {"failed", "unavailable"}:
            limitations.append(
                ml_result.get(
                    "error",
                    "Machine learning analysis was unavailable.",
                )
            )

        if (
            getattr(self.intelligence_manager, "enabled", False)
            and intelligence_results is not None
            and usable_intelligence is None
        ):
            limitations.append(
                "External threat intelligence did not return usable results."
            )

        # AI explains existing evidence; it never changes the score.
        explanation_payload = {
            "analysis_type": request.analysis_type,
            "findings": findings or [],
            "ml_result": usable_ml_result,
            "risk_assessment": assessment,
            "threat_intelligence": intelligence_results or [],
        }

        ai_explanation = self._generate_explanation(
            explanation_payload
        )

        if ai_explanation.get("status") != "completed":
            limitations.append(
                "AI-generated explanation was unavailable."
            )

        # Determine overall execution status.
        if not rules_available:
            status = "failed"
        elif ml_result.get("status") in {"failed", "unavailable"}:
            status = "partial"
        else:
            status = "completed"

        completed_at = datetime.now(timezone.utc)

        engine_status = self._engine_availability(
            rule_result,
            ml_result,
            intelligence_results,
            ai_explanation,
        )

        result = AnalysisResult(
            analysis_type=request.analysis_type,
            status=status,
            risk_score=assessment["risk_score"],
            classification=assessment["classification"],
            findings=findings or [],
            ml_result=ml_result,
            threat_intelligence=intelligence_results or [],
            score_breakdown=assessment["score_breakdown"],
            engine_status=engine_status,
            ai_explanation=ai_explanation,
            limitations=list(dict.fromkeys(limitations)),
            created_at=started_at,
            completed_at=completed_at,
        )

        return result.model_dump(mode="json")


# Reusable orchestrator instance.
analysis_orchestrator = AnalysisOrchestrator()
