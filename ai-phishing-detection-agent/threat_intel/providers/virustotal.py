
"""VirusTotal threat intelligence provider."""

import base64
import os

import requests

from threat_intel.models import ThreatIntelResult
from threat_intel.providers.base import ThreatIntelProvider


class VirusTotalProvider(ThreatIntelProvider):
    name = "VirusTotal"

    API_BASE = "https://www.virustotal.com/api/v3"

    def __init__(self, api_key=None, timeout=10):
        self.api_key = api_key or os.getenv("VIRUSTOTAL_API_KEY")
        self.timeout = timeout

    def _build_endpoint(self, indicator, indicator_type):
        if indicator_type == "url":
            url_id = base64.urlsafe_b64encode(
                indicator.encode("utf-8")
            ).decode("ascii").rstrip("=")

            return f"{self.API_BASE}/urls/{url_id}"

        if indicator_type == "domain":
            return f"{self.API_BASE}/domains/{indicator}"

        if indicator_type == "ip":
            return f"{self.API_BASE}/ip_addresses/{indicator}"

        raise ValueError("Unsupported indicator type.")

    def lookup(self, indicator, indicator_type):
        if not self.api_key:
            return self._unavailable(
                indicator,
                indicator_type,
                "VirusTotal API key is not configured.",
            )

        try:
            endpoint = self._build_endpoint(
                indicator,
                indicator_type,
            )

            response = requests.get(
                endpoint,
                headers={
                    "x-apikey": self.api_key,
                    "Accept": "application/json",
                },
                timeout=self.timeout,
                allow_redirects=False,
            )

            if response.status_code == 404:
                return ThreatIntelResult(
                    indicator_type=indicator_type,
                    indicator_value=indicator,
                    provider=self.name,
                    reputation="unknown",
                    source_status="not_found",
                    evidence=["No matching VirusTotal record was found."],
                )

            if response.status_code == 429:
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal rate limit reached.",
                )

            response.raise_for_status()

            payload = response.json()

            if not isinstance(payload, dict):
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal returned an invalid response.",
                )

            data = payload.get("data")

            if not isinstance(data, dict):
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal response is missing valid data.",
                )

            attributes = data.get("attributes")

            if not isinstance(attributes, dict):
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal response contains invalid attributes.",
                )

            stats = attributes.get("last_analysis_stats", {})

            if not isinstance(stats, dict):
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal returned invalid analysis statistics.",
                )

            try:
                counts = {
                    key: int(stats.get(key, 0))
                    for key in (
                        "malicious",
                        "suspicious",
                        "harmless",
                        "undetected",
                    )
                }
            except (ValueError, TypeError, OverflowError):
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal returned invalid detection counts.",
                )

            if any(value < 0 for value in counts.values()):
                return self._error(
                    indicator,
                    indicator_type,
                    "VirusTotal returned negative detection counts.",
                )

            malicious = counts["malicious"]
            suspicious = counts["suspicious"]
            harmless = counts["harmless"]
            undetected = counts["undetected"]

            total = sum(counts.values())

            if total == 0:
                reputation = "unknown"
                confidence = 0.0

            elif malicious > 0:
                reputation = "malicious"
                confidence = min(
                    0.98,
                    0.70 + (malicious / total) * 0.28,
                )

            elif suspicious > 0:
                reputation = "suspicious"
                confidence = min(
                    0.85,
                    0.60 + (suspicious / total) * 0.25,
                )

            elif harmless > 0:
                reputation = "clean"
                confidence = 0.70

            else:
                reputation = "unknown"
                confidence = 0.0

            evidence = [
                f"Malicious detections: {malicious}",
                f"Suspicious detections: {suspicious}",
                f"Harmless detections: {harmless}",
                f"Undetected results: {undetected}",
            ]

            return ThreatIntelResult(
                indicator_type=indicator_type,
                indicator_value=indicator,
                provider=self.name,
                reputation=reputation,
                confidence=round(confidence, 4),
                source_status="success",
                evidence=evidence,
            )

        except requests.Timeout:
            return self._error(
                indicator,
                indicator_type,
                "VirusTotal request timed out.",
            )

        except requests.RequestException:
            return self._error(
                indicator,
                indicator_type,
                "VirusTotal request failed.",
            )

        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            return self._error(
                indicator,
                indicator_type,
                "VirusTotal returned an invalid response.",
            )

    def _error(self, indicator, indicator_type, message):
        return ThreatIntelResult(
            indicator_type=indicator_type,
            indicator_value=indicator,
            provider=self.name,
            reputation="unknown",
            source_status="error",
            error=message,
        )

    def _unavailable(self, indicator, indicator_type, message):
        return ThreatIntelResult(
            indicator_type=indicator_type,
            indicator_value=indicator,
            provider=self.name,
            reputation="unknown",
            source_status="unavailable",
            error=message,
        )
