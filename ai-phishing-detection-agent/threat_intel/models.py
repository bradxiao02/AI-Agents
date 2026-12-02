
"""Standardised threat intelligence result models."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Reputation = Literal[
    "malicious",
    "phishing",
    "suspicious",
    "clean",
    "unknown",
]


class ThreatIntelResult(BaseModel):
    """Normalised result returned by a threat intelligence provider."""

    model_config = ConfigDict(extra="forbid")

    indicator_type: Literal["url", "domain", "ip"]
    indicator_value: str = Field(min_length=1, max_length=4096)

    provider: str = Field(min_length=1, max_length=100)

    reputation: Reputation = "unknown"

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    ) 

    source_status: Literal[
        "success",
        "not_found",
        "unavailable",
        "error",
    ] = "success"

    evidence: list[str] = Field(default_factory=list, max_length=20)

    checked_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    from_cache: bool = False

    error: str | None = None
