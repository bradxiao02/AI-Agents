
"""SQLAlchemy database models for PhishShield AI."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now():
    return datetime.now(timezone.utc)


def generate_uuid():
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Analysis(Base):
    __tablename__ = "analyses"

    __table_args__ = (
        Index("ix_analyses_created_at", "created_at"),
        Index("ix_analyses_analysis_type", "analysis_type"),
        Index("ix_analyses_status", "status"),
        Index("ix_analyses_content_hash", "content_hash"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    analysis_uuid: Mapped[str] = mapped_column(
        String(36), unique=True, default=generate_uuid, nullable=False
    )

    analysis_type: Mapped[str] = mapped_column(String(20), nullable=False)

    submitted_content: Mapped[str | None] = mapped_column(Text, nullable=True)

    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )

    content_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    content_purged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    classification: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    findings: Mapped[list["Finding"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )

    indicators: Mapped[list["Indicator"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )

    reports: Mapped[list["Report"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )

    events: Mapped[list["AnalysisEvent"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class Finding(Base):
    __tablename__ = "findings"

    __table_args__ = (
        Index("ix_findings_analysis_id", "analysis_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )

    engine: Mapped[str] = mapped_column(String(30), nullable=False)
    indicator: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    analysis: Mapped["Analysis"] = relationship(back_populates="findings")


class Indicator(Base):
    __tablename__ = "indicators"

    __table_args__ = (
        Index("ix_indicators_analysis_id", "analysis_id"),
        Index("ix_indicators_value", "indicator_type", "indicator_value"),
        Index(
            "ix_indicators_normalized_value",
            "indicator_type",
            "normalized_value",
        ),
        Index(
            "ix_indicators_analysis_lookup",
            "analysis_id",
            "indicator_type",
            "normalized_value",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )

    indicator_type: Mapped[str] = mapped_column(String(30), nullable=False)
    indicator_value: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)

    is_suspicious: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    analysis: Mapped["Analysis"] = relationship(back_populates="indicators")


class ThreatIntelligence(Base):
    __tablename__ = "threat_intelligence"

    __table_args__ = (
        Index(
            "ix_threat_intelligence_lookup",
            "indicator_type",
            "indicator_value",
            "provider",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    indicator_type: Mapped[str] = mapped_column(String(30), nullable=False)
    indicator_value: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    reputation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_response: Mapped[str | None] = mapped_column(Text, nullable=True)

    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Report(Base):
    __tablename__ = "reports"

    __table_args__ = (
        Index("ix_reports_analysis_id", "analysis_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )

    report_uuid: Mapped[str] = mapped_column(
        String(36), unique=True, default=generate_uuid, nullable=False
    )

    report_type: Mapped[str] = mapped_column(String(10), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)

    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="generated", nullable=False
    )

    analysis: Mapped["Analysis"] = relationship(back_populates="reports")


class AppSetting(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    setting_key: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )

    setting_value: Mapped[str] = mapped_column(Text, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class AnalysisEvent(Base):
    __tablename__ = "analysis_events"

    __table_args__ = (
        Index("ix_events_analysis_id", "analysis_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )

    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    event_description: Mapped[str] = mapped_column(Text, nullable=False)
    component: Mapped[str] = mapped_column(String(50), nullable=False)

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    analysis: Mapped["Analysis"] = relationship(back_populates="events")
