
"""ML integration adapter for PhishShield AI."""

import logging
import re

from html.parser import HTMLParser
from email import policy
from email.parser import Parser

from ml.inference.predictor import predict_url, predict_text

logger = logging.getLogger(__name__)

MAX_EMAIL_SIZE = 2_000_000


class _HTMLTextExtractor(HTMLParser):
    """Extract readable HTML text while ignoring non-visible content."""

    BLOCKED_TAGS = {"script", "style", "noscript", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_tag = None

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.BLOCKED_TAGS:
            self.skip_tag = tag.lower()

    def handle_endtag(self, tag):
        if self.skip_tag == tag.lower():
            self.skip_tag = None

    def handle_data(self, data):
        if self.skip_tag is None and data.strip():
            self.parts.append(data.strip())

    def get_text(self):
        return " ".join(self.parts)


class MLAnalysisAdapter:
    """Connect PhishShield AI analysis requests to trained ML models."""

    @staticmethod
    def _extract_email_body(raw_email: str) -> str:
        """Extract readable email content without classifying headers."""

        if not isinstance(raw_email, str) or not raw_email.strip():
            raise ValueError("Email content cannot be empty.")

        if len(raw_email) > MAX_EMAIL_SIZE:
            raise ValueError("Email exceeds the supported analysis size.")

        message = Parser(policy=policy.default).parsestr(raw_email)

        text_parts = []
        html_parts = []

        for part in message.walk():
            if part.get_content_maintype() == "multipart":
                continue

            if part.get_content_disposition() == "attachment":
                continue

            content_type = part.get_content_type()

            if content_type not in {"text/plain", "text/html"}:
                continue

            try:
                content = part.get_content()
            except Exception:
                continue

            if not isinstance(content, str):
                continue

            if content_type == "text/plain":
                text_parts.append(content)
            else:
                html_parts.append(content)

        # Prefer plain text when available.
        if text_parts:
            body = "\n".join(text_parts)

        elif html_parts:
            extracted_parts = []

            for html in html_parts:
                extractor = _HTMLTextExtractor()
                extractor.feed(html)
                extractor.close()
                extracted_parts.append(extractor.get_text())

            body = " ".join(extracted_parts)

        else:
            # Support simple email content without MIME headers.
            body = raw_email

        body = re.sub(r"\s+", " ", body).strip()

        if not body:
            raise ValueError(
                "No readable email body was available for ML analysis."
            )

        return body

    def __call__(self, content: str, analysis_type: str) -> dict:
        """Run the appropriate ML classifier."""

        if not isinstance(content, str) or not content.strip():
            return {
                "status": "failed",
                "engine": "ml_engine",
                "prediction": None,
                "phishing_probability": None,
                "error": "ML input cannot be empty.",
            }

        if analysis_type not in {"url", "email", "message"}:
            return {
                "status": "failed",
                "engine": "ml_engine",
                "prediction": None,
                "phishing_probability": None,
                "error": "Unsupported analysis type.",
            }

        try:
            if analysis_type == "url":
                prediction = predict_url(content)

            elif analysis_type == "email":
                email_body = self._extract_email_body(content)
                prediction = predict_text(email_body)

            else:
                prediction = predict_text(content)

            return {
                "status": "completed",
                **prediction,
            }

        except FileNotFoundError:
            logger.warning(
                "ML model artifact is unavailable for %s analysis.",
                analysis_type,
            )

            return {
                "status": "unavailable",
                "engine": "ml_engine",
                "prediction": None,
                "phishing_probability": None,
                "model": None,
                "model_version": None,
                "error": (
                    "The required ML model has not been trained "
                    "or its artifact is unavailable."
                ),
            }

        except ValueError as exc:
            logger.warning(
                "ML input could not be processed for %s analysis: %s",
                analysis_type,
                str(exc),
            )

            return {
                "status": "failed",
                "engine": "ml_engine",
                "prediction": None,
                "phishing_probability": None,
                "error": str(exc),
            }

        except Exception:
            logger.exception("Unexpected ML inference error.")

            return {
                "status": "failed",
                "engine": "ml_engine",
                "prediction": None,
                "phishing_probability": None,
                "error": "ML inference could not be completed.",
            }
