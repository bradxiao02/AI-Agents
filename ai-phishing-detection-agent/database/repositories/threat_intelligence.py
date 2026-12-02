
"""Repository operations for persistent threat intelligence results."""

import json
import math
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database.models import ThreatIntelligence


ALLOWED_INDICATOR_TYPES = {
    "url",
    "domain",
    "ip",
    "email",
    "hash",
}

ALLOWED_SORT_FIELDS = {
    "id",
    "indicator_type",
    "indicator_value",
    "provider",
    "reputation",
    "confidence",
    "checked_at",
    "expires_at",
}


def _validate_pagination(limit: int, offset: int) -> None:
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not isinstance(offset, int) or isinstance(offset, bool):
        raise ValueError("Offset must be an integer.")

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")


def _validate_indicator(
    indicator_type: str,
    indicator_value: str,
    provider: str,
) -> None:
    if not isinstance(indicator_type, str):
        raise ValueError("Indicator type must be a string.")

    if indicator_type.strip().lower() not in ALLOWED_INDICATOR_TYPES:
        raise ValueError("Unsupported indicator type.")

    for name, value in {
        "Indicator value": indicator_value,
        "Provider": provider,
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string.")


def _serialize_response(raw_response: Any) -> str | None:
    if raw_response is None:
        return None

    if isinstance(raw_response, str):
        return raw_response

    if isinstance(raw_response, (dict, list)):
        return json.dumps(
            raw_response,
            ensure_ascii=False,
            default=str,
        )

    raise TypeError(
        "Raw response must be a string, dictionary, list, or None."
    )


def _validate_confidence(confidence: float | None) -> None:
    if confidence is None:
        return

    if isinstance(confidence, bool):
        raise ValueError("Confidence must be numeric.")

    try:
        value = float(confidence)
    except (TypeError, ValueError):
        raise ValueError("Confidence must be numeric.")

    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(
            "Confidence must be finite and between 0 and 1."
        )


def _validate_datetime(value: datetime | None, name: str) -> None:
    if value is not None and not isinstance(value, datetime):
        raise ValueError(f"{name} must be a datetime or None.")


def add_or_update_threat_intelligence(
    session: Session,
    indicator_type: str,
    indicator_value: str,
    provider: str,
    reputation: str | None = None,
    confidence: float | None = None,
    raw_response: Any = None,
    expires_at: datetime | None = None,
):
    """Insert a provider result or update its existing cache record."""

    _validate_indicator(
        indicator_type,
        indicator_value,
        provider,
    )
    _validate_confidence(confidence)
    _validate_datetime(expires_at, "Expiry")

    if reputation is not None:
        if not isinstance(reputation, str):
            raise ValueError("Reputation must be a string or None.")

    serialized_response = _serialize_response(raw_response)

    normalized_type = indicator_type.strip().lower()
    normalized_value = indicator_value.strip()
    normalized_provider = provider.strip()

    try:
        statement = (
            select(ThreatIntelligence)
            .where(
                ThreatIntelligence.indicator_type == normalized_type,
                ThreatIntelligence.indicator_value == normalized_value,
                ThreatIntelligence.provider == normalized_provider,
            )
            .order_by(ThreatIntelligence.checked_at.desc())
        )

        record = session.scalars(statement).first()

        if record is None:
            record = ThreatIntelligence(
                indicator_type=normalized_type,
                indicator_value=normalized_value,
                provider=normalized_provider,
                reputation=reputation,
                confidence=confidence,
                raw_response=serialized_response,
                checked_at=datetime.now(timezone.utc),
                expires_at=expires_at,
            )
            session.add(record)
        else:
            record.reputation = reputation
            record.confidence = confidence
            record.raw_response = serialized_response
            record.checked_at = datetime.now(timezone.utc)
            record.expires_at = expires_at

        session.commit()
        session.refresh(record)
        return record

    except Exception:
        session.rollback()
        raise


def get_threat_intelligence(
    session: Session,
    record_id: int,
):
    """Retrieve one threat intelligence record by ID."""

    if not isinstance(record_id, int) or isinstance(record_id, bool):
        raise ValueError("Record ID must be an integer.")

    if record_id < 1:
        raise ValueError("Record ID must be positive.")

    return session.get(ThreatIntelligence, record_id)


def get_threat_intelligence_by_indicator(
    session: Session,
    indicator_type: str,
    indicator_value: str,
    provider: str | None = None,
    include_expired: bool = False,
):
    """Retrieve provider results for a particular indicator."""

    if not isinstance(indicator_type, str):
        raise ValueError("Indicator type must be a string.")

    if indicator_type.strip().lower() not in ALLOWED_INDICATOR_TYPES:
        raise ValueError("Unsupported indicator type.")

    if not isinstance(indicator_value, str) or not indicator_value.strip():
        raise ValueError("Indicator value cannot be empty.")

    if not isinstance(include_expired, bool):
        raise ValueError("include_expired must be a boolean.")

    statement = select(ThreatIntelligence).where(
        ThreatIntelligence.indicator_type == indicator_type.strip().lower(),
        ThreatIntelligence.indicator_value == indicator_value.strip(),
    )

    if provider is not None:
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("Provider must be a non-empty string.")

        statement = statement.where(
            ThreatIntelligence.provider == provider.strip()
        )

    if not include_expired:
        now = datetime.now(timezone.utc)
        statement = statement.where(
            or_(
                ThreatIntelligence.expires_at.is_(None),
                ThreatIntelligence.expires_at > now,
            )
        )

    statement = statement.order_by(
        ThreatIntelligence.checked_at.desc()
    )

    return list(session.scalars(statement).all())


def list_threat_intelligence(
    session: Session,
    indicator_type: str | None = None,
    provider: str | None = None,
    reputation: str | None = None,
    include_expired: bool = True,
    limit: int = 100,
    offset: int = 0,
    sort_by: str = "checked_at",
    descending: bool = True,
):
    """List threat intelligence records with filters and pagination."""

    _validate_pagination(limit, offset)

    if indicator_type is not None:
        if indicator_type.strip().lower() not in ALLOWED_INDICATOR_TYPES:
            raise ValueError("Unsupported indicator type.")

        indicator_type = indicator_type.strip().lower()

    if provider is not None:
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("Provider must be a non-empty string.")

    if reputation is not None:
        if not isinstance(reputation, str) or not reputation.strip():
            raise ValueError("Reputation must be a non-empty string.")

    if not isinstance(include_expired, bool):
        raise ValueError("include_expired must be a boolean.")

    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Invalid sort field.")

    if not isinstance(descending, bool):
        raise ValueError("Descending must be a boolean.")

    statement = select(ThreatIntelligence)

    if indicator_type:
        statement = statement.where(
            ThreatIntelligence.indicator_type == indicator_type
        )

    if provider:
        statement = statement.where(
            ThreatIntelligence.provider == provider.strip()
        )

    if reputation:
        statement = statement.where(
            ThreatIntelligence.reputation == reputation.strip()
        )

    if not include_expired:
        now = datetime.now(timezone.utc)
        statement = statement.where(
            or_(
                ThreatIntelligence.expires_at.is_(None),
                ThreatIntelligence.expires_at > now,
            )
        )

    sort_column = getattr(ThreatIntelligence, sort_by)

    statement = statement.order_by(
        sort_column.desc() if descending else sort_column.asc()
    )

    statement = statement.offset(offset).limit(limit)

    return list(session.scalars(statement).all())


def search_threat_intelligence(
    session: Session,
    query: str,
    limit: int = 100,
    offset: int = 0,
):
    """Search indicator values, provider names, and reputations."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    _validate_pagination(limit, offset)

    term = f"%{query.strip()}%"

    statement = select(ThreatIntelligence).where(
        or_(
            ThreatIntelligence.indicator_value.ilike(term),
            ThreatIntelligence.provider.ilike(term),
            ThreatIntelligence.reputation.ilike(term),
            ThreatIntelligence.indicator_type.ilike(term),
        )
    )

    statement = (
        statement
        .order_by(ThreatIntelligence.checked_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(session.scalars(statement).all())


def count_threat_intelligence(
    session: Session,
    indicator_type: str | None = None,
    provider: str | None = None,
    reputation: str | None = None,
    include_expired: bool = True,
) -> int:
    """Count threat intelligence records using optional filters."""

    statement = select(func.count(ThreatIntelligence.id))

    if indicator_type is not None:
        if indicator_type.strip().lower() not in ALLOWED_INDICATOR_TYPES:
            raise ValueError("Unsupported indicator type.")

        statement = statement.where(
            ThreatIntelligence.indicator_type == indicator_type.strip().lower()
        )

    if provider is not None:
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("Provider must be a non-empty string.")

        statement = statement.where(
            ThreatIntelligence.provider == provider.strip()
        )

    if reputation is not None:
        if not isinstance(reputation, str) or not reputation.strip():
            raise ValueError("Reputation must be a non-empty string.")

        statement = statement.where(
            ThreatIntelligence.reputation == reputation.strip()
        )

    if not include_expired:
        now = datetime.now(timezone.utc)
        statement = statement.where(
            or_(
                ThreatIntelligence.expires_at.is_(None),
                ThreatIntelligence.expires_at > now,
            )
        )

    return session.scalar(statement) or 0


def get_threat_intelligence_statistics(
    session: Session,
) -> dict:
    """Return record counts grouped by provider, type, and reputation."""

    provider_rows = session.execute(
        select(
            ThreatIntelligence.provider,
            func.count(ThreatIntelligence.id),
        ).group_by(ThreatIntelligence.provider)
    ).all()

    type_rows = session.execute(
        select(
            ThreatIntelligence.indicator_type,
            func.count(ThreatIntelligence.id),
        ).group_by(ThreatIntelligence.indicator_type)
    ).all()

    reputation_rows = session.execute(
        select(
            ThreatIntelligence.reputation,
            func.count(ThreatIntelligence.id),
        )
        .where(ThreatIntelligence.reputation.is_not(None))
        .group_by(ThreatIntelligence.reputation)
    ).all()

    now = datetime.now(timezone.utc)

    expired_count = session.scalar(
        select(func.count(ThreatIntelligence.id)).where(
            ThreatIntelligence.expires_at.is_not(None),
            ThreatIntelligence.expires_at <= now,
        )
    ) or 0

    return {
        "total": count_threat_intelligence(session),
        "expired": expired_count,
        "by_provider": dict(provider_rows),
        "by_indicator_type": dict(type_rows),
        "by_reputation": dict(reputation_rows),
    }


def delete_threat_intelligence(
    session: Session,
    record_id: int,
) -> bool:
    """Delete one threat intelligence cache record."""

    record = get_threat_intelligence(session, record_id)

    if record is None:
        return False

    try:
        session.delete(record)
        session.commit()
        return True

    except Exception:
        session.rollback()
        raise


def cleanup_expired_threat_intelligence(
    session: Session,
) -> int:
    """Delete expired provider cache records and return deleted count."""

    now = datetime.now(timezone.utc)

    try:
        statement = select(ThreatIntelligence).where(
            ThreatIntelligence.expires_at.is_not(None),
            ThreatIntelligence.expires_at <= now,
        )

        expired_records = list(session.scalars(statement).all())
        deleted_count = len(expired_records)

        for record in expired_records:
            session.delete(record)

        session.commit()
        return deleted_count

    except Exception:
        session.rollback()
        raise
