
"""Central rule-based detection engine."""

import logging

from detection.rules.email_rules import analyze_email
from detection.rules.url_rules import analyze_url
from detection.rules.message_rules import analyze_message


logger = logging.getLogger(__name__)


class RuleDetectionEngine:
    """Coordinate email, URL and message detection."""

    def _run_analysis(self, analyzer, content, analysis_type):
        if not isinstance(content, str) or not content.strip():
            return {
                "engine": "rules",
                "analysis_type": analysis_type,
                "status": "invalid_input",
                "findings": [],
                "error": "Input must be a non-empty string.",
            }

        try:
            findings = analyzer(content)

            return {
                "engine": "rules",
                "analysis_type": analysis_type,
                "status": "completed",
                "findings": findings,
                "finding_count": len(findings),
                "error": None,
            }

        except Exception:
            logger.exception(
                "Rule detection failed for %s analysis.",
                analysis_type,
            )

            return {
                "engine": "rules",
                "analysis_type": analysis_type,
                "status": "failed",
                "findings": [],
                "finding_count": 0,
                "error": "Detection could not be completed.",
            }

    def analyze_email(self, email_content: str) -> dict:
        return self._run_analysis(
            analyze_email,
            email_content,
            "email",
        )

    def analyze_url(self, url: str) -> dict:
        return self._run_analysis(
            analyze_url,
            url,
            "url",
        )

    def analyze_message(self, message: str) -> dict:
        return self._run_analysis(
            analyze_message,
            message,
            "message",
        )


# Reusable engine instance.
rule_engine = RuleDetectionEngine()
