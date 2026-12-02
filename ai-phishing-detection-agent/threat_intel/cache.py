
"""SQLite-backed threat intelligence cache."""

import json

from datetime import datetime, timedelta, timezone

from pydantic import ValidationError
from sqlalchemy import select

from database.connection import SessionLocal
from database.models import ThreatIntelligence

from threat_intel.models import ThreatIntelResult


SUCCESS_CACHE_HOURS = 24
NOT_FOUND_CACHE_HOURS = 1


def get_cached_result(indicator, indicator_type, provider):
    """Retrieve a valid cached provider result."""

    now = datetime.now(timezone.utc)

    with SessionLocal() as session:
        statement = select(ThreatIntelligence).where(
            ThreatIntelligence.indicator_type == indicator_type,
            ThreatIntelligence.indicator_value == indicator,
            ThreatIntelligence.provider == provider,
            ThreatIntelligence.expires_at > now,
        )

        record = session.scalar(statement)

        if record is None:
            return None

        try:
            payload = json.loads(record.raw_response or "{}")

            if not isinstance(payload, dict):
                return None

            evidence = payload.get("evidence", [])

            if not isinstance(evidence, list):
                return None

            result_data = {
                "indicator_type": record.indicator_type,
                "indicator_value": record.indicator_value,
                "provider": record.provider,
                "reputation": record.reputation,
                "confidence": record.confidence,
                "source_status": payload.get(
                    "source_status", "success"
                ),
                "evidence": evidence,
                "checked_at": record.checked_at,
                "from_cache": True,
            }

            return ThreatIntelResult.model_validate(result_data)

        except (
            ValueError,
            TypeError,
            ValidationError,
            AttributeError,
        ):
            return None


def save_cached_result(result: ThreatIntelResult):
    """Save successful or no-match results to SQLite."""

    if not isinstance(result, ThreatIntelResult):
        raise TypeError("Expected a ThreatIntelResult instance.")

    if result.source_status not in {"success", "not_found"}:
        return

    now = datetime.now(timezone.utc)

    ttl = (
        timedelta(hours=NOT_FOUND_CACHE_HOURS)
        if result.source_status == "not_found"
        else timedelta(hours=SUCCESS_CACHE_HOURS)
    )

    payload = {
        "source_status": result.source_status,
        "evidence": result.evidence,
    }

    values = {
        "indicator_type": result.indicator_type,
        "indicator_value": result.indicator_value,
        "provider": result.provider,
        "reputation": result.reputation,
        "confidence": result.confidence,
        "raw_response": json.dumps(payload, allow_nan=False),
        "checked_at": now,
        "expires_at": now + ttl,
    }

    with SessionLocal() as session:
        statement = select(ThreatIntelligence).where(
            ThreatIntelligence.indicator_type == result.indicator_type,
            ThreatIntelligence.indicator_value == result.indicator_value,
            ThreatIntelligence.provider == result.provider,
        )

        record = session.scalar(statement)

        if record is None:
            session.add(ThreatIntelligence(**values))
        else:
            for field, value in values.items():
                setattr(record, field, value)

        session.commit()
