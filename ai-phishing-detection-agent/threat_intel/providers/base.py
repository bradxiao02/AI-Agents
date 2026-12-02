
"""Base interface for threat intelligence providers."""

from abc import ABC, abstractmethod

from threat_intel.models import ThreatIntelResult


class ThreatIntelProvider(ABC):
    """Contract that every provider must implement."""

    name: str

    @abstractmethod
    def lookup(
        self,
        indicator: str,
        indicator_type: str,
    ) -> ThreatIntelResult:
        """Look up an indicator and return a standardised result."""
        raise NotImplementedError
