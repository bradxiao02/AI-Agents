
"""AI explanation service for PhishShield AI."""

import logging

from pydantic import ValidationError

from ai.evidence import prepare_evidence
from ai.ollama_client import OllamaClient, OllamaError
from ai.prompts.explanation import (
    SYSTEM_PROMPT,
    build_explanation_prompt,
)
from ai.schemas.explanation import AIExplanation


logger = logging.getLogger(__name__)


class ExplanationService:

    def __init__(self, client: OllamaClient | None = None):
        self.client = client if client is not None else OllamaClient()

    def generate_explanation(
        self,
        analysis_type: str,
        findings: list[dict],
        ml_result: dict | None = None,
        risk_score: int | None = None,
        classification: str | None = None,
    ) -> dict:

        try:
            evidence = prepare_evidence(
                analysis_type=analysis_type,
                findings=findings,
                ml_result=ml_result,
                risk_score=risk_score,
                classification=classification,
            )

            if not self.client.is_available():
                return self._fallback(
                    "Local AI service is unavailable."
                )

            prompt = build_explanation_prompt(evidence)

            raw_response = self.client.generate(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt,
                temperature=0.2,
            )

            if not isinstance(raw_response, str):
                raise ValueError("Invalid AI response type.")

            explanation = AIExplanation.model_validate_json(
                raw_response
            )

            return {
                "status": "success",
                "engine": "ollama",
                "model": self.client.model,
                "explanation": explanation.model_dump(),
            }

        except OllamaError:
            logger.warning(
                "Ollama explanation generation failed.",
                exc_info=True,
            )
            return self._fallback(
                "Local AI explanation generation failed."
            )

        except ValidationError:
            logger.warning(
                "AI response failed schema validation.",
                exc_info=True,
            )
            return self._fallback(
                "AI returned an invalid explanation."
            )

        except (ValueError, TypeError):
            logger.warning(
                "Invalid evidence or AI response encountered.",
                exc_info=True,
            )
            return self._fallback(
                "The supplied evidence or AI response was invalid."
            )

        except Exception:
            logger.exception(
                "Unexpected AI explanation service failure."
            )
            return self._fallback(
                "An unexpected error prevented AI explanation generation."
            )

    @staticmethod
    def _fallback(reason: str) -> dict:
        return {
            "status": "unavailable",
            "engine": "fallback",
            "model": None,
            "reason": reason,
            "explanation": {
                "summary": (
                    "Automated AI explanation is currently unavailable."
                ),
                "explanation": (
                    "The detection results remain available. "
                    "The absence of an AI explanation does not change "
                    "the risk assessment."
                ),
                "key_observations": [],
                "recommendations": [
                    "Review the detection findings.",
                    "Avoid interacting with suspicious links or attachments.",
                    "Use the original detection evidence when making "
                    "security decisions.",
                ],
                "limitations": [
                    "No AI-generated explanation was produced."
                ],
            },
        }
