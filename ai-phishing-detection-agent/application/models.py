
"""Application-level data models for PhishShield AI."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


AnalysisType = Literal["email", "url", "message"]


class AnalysisRequest(BaseModel):
    """Validated request submitted for phishing analysis."""

    model_config = ConfigDict(extra="forbid")

    analysis_type: AnalysisType
    content: str = Field(min_length=1, max_length=2_000_000)


class AnalysisResult(BaseModel):
    """Unified output produced by the analysis orchestrator."""

    model_config = ConfigDict(extra="allow")

    analysis_id: str = Field(default_factory=lambda: str(uuid4()))

    analysis_type: AnalysisType

    status: Literal[
        "completed",
        "partial",
        "failed",
    ]

    risk_score: int = Field(default=0, ge=0, le=100)

    classification: str = "Unknown"

    findings: list[dict] = Field(default_factory=list)

    ml_result: dict | None = None

    threat_intelligence: list[dict] = Field(default_factory=list)

    score_breakdown: dict = Field(default_factory=dict)

    engine_status: dict = Field(default_factory=dict)

    ai_explanation: dict | None = None

    limitations: list[str] = Field(default_factory=list)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    completed_at: datetime | None = None

