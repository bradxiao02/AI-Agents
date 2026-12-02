
"""URLhaus threat intelligence provider."""

import os
import requests

from threat_intel.models import ThreatIntelResult
from threat_intel.providers.base import ThreatIntelProvider


class URLhausProvider(ThreatIntelProvider):
    name = "URLhaus"

    API_URL = "https://urlhaus-api.abuse.ch/v1/url/"

    def __init__(self, api_key=None, timeout=10):
        self.api_key = api_key or os.getenv("URLHAUS_AUTH_KEY")
        self.timeout = timeout

    def lookup(self, indicator, indicator_type):
        if indicator_type != "url":
            return ThreatIntelResult(
                indicator_type=indicator_type,
                indicator_value=indicator,
                provider=self.name,
                reputation="unknown",
                source_status="not_found",
                error="URLhaus URL lookup does not support this indicator type.",
            )

        if not self.api_key:
            return ThreatIntelResult(
                indicator_type="url",
                indicator_value=indicator,
                provider=self.name,
                reputation="unknown",
                source_status="unavailable",
                error="URLhaus API key is not configured.",
            )

        try:
            response = requests.post(
                self.API_URL,
                headers={"Auth-Key": self.api_key},
                data={"url": indicator},
                timeout=self.timeout,
                allow_redirects=False,
            )

            if response.status_code == 429:
                return self._error(indicator, "Provider rate limit reached.")

            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict):
                return self._error(
                    indicator,
                    "Provider returned an invalid response.",
                )

            query_status = data.get("query_status")

            if query_status == "no_results":
                return ThreatIntelResult(
                    indicator_type="url",
                    indicator_value=indicator,
                    provider=self.name,
                    reputation="unknown",
                    source_status="not_found",
                    evidence=["No matching URLhaus record was returned."],
                )

            if query_status != "ok":
                return self._error(
                    indicator,
                    "Provider returned an unrecognised response.",
                )

            threat = str(data.get("threat", "")).lower()
            url_status = str(data.get("url_status", "")).lower()

            tags = data.get("tags") or []
            if not isinstance(tags, list):
                tags = []

            evidence = [
                f"Threat category: {threat or 'unspecified'}",
                f"URL status: {url_status or 'unspecified'}",
            ]

            evidence.extend(
                f"Provider tag: {str(tag)[:100]}"
                for tag in tags[:10]
            )

            return ThreatIntelResult(
                indicator_type="url",
                indicator_value=indicator,
                provider=self.name,
                reputation="malicious",
                confidence=0.98,
                source_status="success",
                evidence=evidence,
            )

        except requests.Timeout:
            return self._error(indicator, "Provider request timed out.")

        except requests.RequestException:
            return self._error(indicator, "Provider request failed.")

        except (ValueError, TypeError, AttributeError):
            return self._error(indicator, "Provider response was invalid.")

    def _error(self, indicator, message):
        return ThreatIntelResult(
            indicator_type="url",
            indicator_value=indicator,
            provider=self.name,
            reputation="unknown",
            source_status="error",
            error=message,
        )
