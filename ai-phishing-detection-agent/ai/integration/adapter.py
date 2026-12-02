
"""AI integration adapter for PhishShield AI."""

import logging

from ai.services.explanation_service import ExplanationService
from ai.schemas.explanation import AIExplanation


logger = logging.getLogger(__name__)


class AIExplanationAdapter:
    """Connect the AI explanation service to the orchestrator."""

    def __init__(self, explanation_service=None):
        self.explanation_service = (
            explanation_service
            if explanation_service is not None
            else ExplanationService()
        )

    def __call__(self, payload: dict) -> dict:
        """Generate a validated explanation from detection evidence."""

        try:
            if not isinstance(payload, dict):
                raise ValueError("Invalid explanation payload.")

            analysis_type = payload.get("analysis_type")

            if analysis_type not in {"email", "url", "message"}:
                raise ValueError("Unsupported analysis type.")

            findings = payload.get("findings")

            if findings is None:
                findings = []

            if not isinstance(findings, list):
                raise ValueError("Findings must be a list.")

            ml_result = payload.get("ml_result")

            if ml_result is not None and not isinstance(ml_result, dict):
                raise ValueError("Invalid ML result.")

            assessment = payload.get("risk_assessment")

            if assessment is None:
                assessment = {}

            if not isinstance(assessment, dict):
                raise ValueError("Invalid risk assessment.")

            result = self.explanation_service.generate_explanation(
                analysis_type=analysis_type,
                findings=findings,
                ml_result=ml_result,
                risk_score=assessment.get("risk_score"),
                classification=assessment.get("classification"),
            )

            if not isinstance(result, dict):
                raise ValueError("Invalid explanation service response.")

            explanation_status = result.get("status")

            if explanation_status == "success":
                status = "completed"
            elif explanation_status == "unavailable":
                status = "unavailable"
            else:
                status = "failed"

            explanation_data = result.get("explanation")

            if not isinstance(explanation_data, dict):
                raise ValueError("Invalid explanation structure.")

            validated = AIExplanation.model_validate(explanation_data)

            return {
                "status": status,
                "engine": result.get("engine", "unknown"),
                "model": result.get("model"),
                "explanation": validated.model_dump(),
                "reason": result.get("reason"),
            }

        except Exception:
            logger.exception("AI explanation adapter failed.")

            return {
                "status": "failed",
                "engine": "ai_adapter",
                "model": None,
                "explanation": {
                    "summary": "AI explanation could not be generated.",
                    "explanation": (
                        "The detection results remain available. "
                        "The AI explanation failure does not affect "
                        "the risk assessment."
                    ),
                    "key_observations": [],
                    "recommendations": [
                        "Review the original detection findings.",
                        "Avoid interacting with suspicious links or attachments.",
                    ],
                    "limitations": [
                        "AI explanation generation failed."
                    ],
                },
                "reason": "AI adapter encountered an error.",
            }
