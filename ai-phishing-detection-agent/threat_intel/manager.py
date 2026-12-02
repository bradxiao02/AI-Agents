
"""Threat intelligence orchestration and provider management."""

import logging
import os

from concurrent.futures import ThreadPoolExecutor, as_completed

from threat_intel.cache import (
    get_cached_result,
    save_cached_result,
)

from threat_intel.models import ThreatIntelResult
from threat_intel.normalizer import normalize_indicator

from threat_intel.providers import (
    URLhausProvider,
    VirusTotalProvider,
)


logger = logging.getLogger(__name__)


def _environment_enabled():
    return os.getenv(
        "THREAT_INTEL_ENABLED", "false"
    ).strip().lower() in {"true", "1", "yes"}


class ThreatIntelligenceManager:
    """Coordinate external reputation lookups and local caching."""

    def __init__(
        self,
        providers=None,
        enabled=None,
        max_workers=4,
    ):
        if (
            isinstance(max_workers, bool)
            or not isinstance(max_workers, int)
            or max_workers < 1
        ):
            raise ValueError("max_workers must be a positive integer.")

        self.enabled = (
            _environment_enabled()
            if enabled is None
            else bool(enabled)
        )

        self.max_workers = min(max_workers, 8)

        self.providers = (
            [
                URLhausProvider(),
                VirusTotalProvider(),
            ]
            if providers is None
            else list(providers)
        )

        for provider in self.providers:
            if not callable(getattr(provider, "lookup", None)):
                raise ValueError("Every provider must implement lookup().")

            if not isinstance(getattr(provider, "name", None), str):
                raise ValueError("Every provider must have a valid name.")

            if not provider.name.strip():
                raise ValueError("Provider names cannot be empty.")

    def _unavailable_result(
        self,
        indicator,
        indicator_type,
        provider,
        message,
        status="unavailable",
    ):
        return ThreatIntelResult(
            indicator_type=indicator_type,
            indicator_value=indicator,
            provider=provider,
            reputation="unknown",
            confidence=0.0,
            source_status=status,
            error=message,
        )

    def _lookup_provider(
        self,
        provider,
        indicator,
        indicator_type,
    ):
        """Check cache before querying a provider."""

        try:
            cached = get_cached_result(
                indicator,
                indicator_type,
                provider.name,
            )

            if cached is not None:
                return cached

        except Exception:
            logger.warning(
                "Threat intelligence cache read failed for %s.",
                provider.name,
            )

        try:
            result = provider.lookup(
                indicator,
                indicator_type,
            )

            if not isinstance(result, ThreatIntelResult):
                raise TypeError(
                    "Provider returned an invalid result object."
                )

            if (
                result.indicator_type != indicator_type
                or result.indicator_value != indicator
                or result.provider != provider.name
            ):
                raise ValueError(
                    "Provider returned mismatched indicator metadata."
                )

            if result.source_status in {"success", "not_found"}:
                try:
                    save_cached_result(result)
                except Exception:
                    logger.warning(
                        "Threat intelligence cache write failed for %s.",
                        provider.name,
                    )

            return result

        except Exception:
            logger.exception(
                "Threat intelligence provider failed: %s",
                provider.name,
            )

            return self._unavailable_result(
                indicator,
                indicator_type,
                provider.name,
                "Provider could not complete the lookup.",
                status="error",
            )

    def lookup(self, indicator, indicator_type):
        """Look up one indicator across configured providers."""

        try:
            if not isinstance(indicator_type, str):
                raise ValueError("Indicator type must be a string.")

            indicator_type = indicator_type.strip().lower()

            normalized = normalize_indicator(
                indicator,
                indicator_type,
            )

        except (ValueError, TypeError) as exc:
            return {
                "status": "invalid_input",
                "indicator": str(indicator)[:200],
                "results": [],
                "errors": [str(exc)],
            }

        if not self.enabled:
            return {
                "status": "disabled",
                "indicator": normalized,
                "results": [],
                "errors": [
                    "External threat intelligence is disabled."
                ],
            }

        if not self.providers:
            return {
                "status": "unavailable",
                "indicator": normalized,
                "results": [],
                "errors": [
                    "No threat intelligence providers are configured."
                ],
            }

        results = []

        with ThreadPoolExecutor(
            max_workers=self.max_workers
        ) as executor:

            futures = {
                executor.submit(
                    self._lookup_provider,
                    provider,
                    normalized,
                    indicator_type,
                ): provider
                for provider in self.providers
            }

            for future in as_completed(futures):
                provider = futures[future]

                try:
                    result = future.result()
                    results.append(result)

                except Exception:
                    logger.exception(
                        "Failed to retrieve provider result: %s",
                        provider.name,
                    )

                    results.append(
                        self._unavailable_result(
                            normalized,
                            indicator_type,
                            provider.name,
                            "Provider result could not be retrieved.",
                            status="error",
                        )
                    )

        successful = [
            result for result in results
            if result.source_status == "success"
        ]

        if successful:
            status = "completed"

        elif results and all(
            result.source_status == "not_found"
            for result in results
        ):
            status = "no_results"

        elif results and all(
            result.source_status == "unavailable"
            for result in results
        ):
            status = "unavailable"

        else:
            status = "partial_or_unavailable"

        return {
            "status": status,
            "indicator": normalized,
            "results": [
                result.model_dump(mode="json")
                for result in results
            ],
            "errors": [
                result.error
                for result in results
                if result.error
            ],
        }

    def lookup_many(self, indicators):
        """Look up multiple indicators sequentially."""

        if not isinstance(indicators, (list, tuple)):
            raise ValueError("Indicators must be supplied as a list.")

        results = []

        for item in indicators:
            if not isinstance(item, dict):
                continue

            results.append(
                self.lookup(
                    item.get("value", ""),
                    item.get("type", ""),
                )
            )

        return results


# Reusable manager instance.
threat_intel_manager = ThreatIntelligenceManager()
