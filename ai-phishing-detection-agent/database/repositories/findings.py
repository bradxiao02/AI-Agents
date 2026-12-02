
"""Repository operations for analysis findings."""

import json
import math
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import Finding


ALLOWED_SEVERITIES = {
    "low",
    "medium",
    "high",
    "critical",
}

ALLOWED_SORT_FIELDS = {
    "created_at",
    "severity",
    "engine",
    "confidence",
    "indicator",
}


def _validate_analysis_id(analysis_id: int) -> None:
    if not isinstance(analysis_id, int) or isinstance(analysis_id, bool):
        raise ValueError("Analysis ID must be an integer.")

    if analysis_id < 1:
        raise ValueError("Analysis ID must be positive.")


def _validate_pagination(limit: int, offset: int) -> None:
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not isinstance(offset, int) or isinstance(offset, bool):
        raise ValueError("Offset must be an integer.")

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")


def _serialize_evidence(evidence: Any) -> str | None:
    """Convert structured evidence into SQLite-compatible text."""

    if evidence is None:
        return None

    if isinstance(evidence, str):
        return evidence

    if isinstance(evidence, (dict, list)):
        return json.dumps(
            evidence,
            ensure_ascii=False,
            default=str,
        )

    raise TypeError(
        "Evidence must be a string, dictionary, list, or None."
    )


def _validate_finding_data(
    engine: str,
    indicator: str,
    description: str,
    severity: str,
    confidence: float | None,
) -> None:
    for field_name, value in {
        "engine": engine,
        "indicator": indicator,
        "description": description,
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{field_name.capitalize()} must be a non-empty string."
            )

    if severity not in ALLOWED_SEVERITIES:
        raise ValueError("Invalid finding severity.")

    if confidence is not None:
        if isinstance(confidence, bool):
            raise ValueError("Confidence must be numeric.")

        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            raise ValueError("Confidence must be numeric.")

        if not math.isfinite(confidence):
            raise ValueError("Confidence must be finite.")

        if not 0 <= confidence <= 1:
            raise ValueError(
                "Confidence must be between 0 and 1."
            )


def add_finding(
    session: Session,
    analysis_id: int,
    engine: str,
    indicator: str,
    description: str,
    severity: str,
    confidence: float | None = None,
    evidence: Any = None,
):
    """Create and persist an analysis finding."""

    _validate_analysis_id(analysis_id)

    _validate_finding_data(
        engine,
        indicator,
        description,
        severity,
        confidence,
    )

    serialized_evidence = _serialize_evidence(evidence)

    finding = Finding(
        analysis_id=analysis_id,
        engine=engine.strip(),
        indicator=indicator.strip(),
        description=description.strip(),
        severity=severity,
        confidence=confidence,
        evidence=serialized_evidence,
    )

    try:
        session.add(finding)
        session.commit()
        session.refresh(finding)
        return finding

    except Exception:
        session.rollback()
        raise


def get_finding(
    session: Session,
    finding_id: int,
):
    """Retrieve one finding by its database ID."""

    if not isinstance(finding_id, int) or isinstance(finding_id, bool):
        raise ValueError("Finding ID must be an integer.")

    if finding_id < 1:
        raise ValueError("Finding ID must be positive.")

    return session.get(Finding, finding_id)


def get_findings(
    session: Session,
    analysis_id: int,
    severity: str | None = None,
    engine: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """Retrieve findings for an analysis with filtering and pagination."""

    _validate_analysis_id(analysis_id)
    _validate_pagination(limit, offset)

    if severity is not None and severity not in ALLOWED_SEVERITIES:
        raise ValueError("Invalid finding severity.")

    if engine is not None:
        if not isinstance(engine, str) or not engine.strip():
            raise ValueError("Engine must be a non-empty string.")

    if search is not None and not isinstance(search, str):
        raise ValueError("Search must be a string.")

    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Invalid finding sort field.")

    if not isinstance(descending, bool):
        raise ValueError("Descending must be a boolean.")

    statement = select(Finding).where(
        Finding.analysis_id == analysis_id
    )

    if severity:
        statement = statement.where(
            Finding.severity == severity
        )

    if engine:
        statement = statement.where(
            Finding.engine == engine.strip()
        )

    if search and search.strip():
        term = f"%{search.strip()}%"

        statement = statement.where(
            Finding.indicator.ilike(term)
            | Finding.description.ilike(term)
            | Finding.engine.ilike(term)
        )

    sort_column = getattr(Finding, sort_by)

    if descending:
        statement = statement.order_by(sort_column.desc())
    else:
        statement = statement.order_by(sort_column.asc())

    statement = statement.offset(offset).limit(limit)

    return list(session.scalars(statement).all())


def search_findings(
    session: Session,
    query: str,
    analysis_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
):
    """Search finding indicators, descriptions, and detection engines."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    _validate_pagination(limit, offset)

    statement = select(Finding).where(
        Finding.indicator.ilike(f"%{query.strip()}%")
        | Finding.description.ilike(f"%{query.strip()}%")
        | Finding.engine.ilike(f"%{query.strip()}%")
    )

    if analysis_id is not None:
        _validate_analysis_id(analysis_id)

        statement = statement.where(
            Finding.analysis_id == analysis_id
        )

    statement = (
        statement
        .order_by(Finding.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(session.scalars(statement).all())


def count_findings(
    session: Session,
    analysis_id: int | None = None,
    severity: str | None = None,
    engine: str | None = None,
) -> int:
    """Count findings globally or using supplied filters."""

    statement = select(func.count(Finding.id))

    if analysis_id is not None:
        _validate_analysis_id(analysis_id)

        statement = statement.where(
            Finding.analysis_id == analysis_id
        )

    if severity is not None:
        if severity not in ALLOWED_SEVERITIES:
            raise ValueError("Invalid finding severity.")

        statement = statement.where(
            Finding.severity == severity
        )

    if engine is not None:
        if not isinstance(engine, str) or not engine.strip():
            raise ValueError("Engine must be a non-empty string.")

        statement = statement.where(
            Finding.engine == engine.strip()
        )

    return session.scalar(statement) or 0


def get_finding_statistics(
    session: Session,
    analysis_id: int | None = None,
) -> dict:
    """Return finding counts grouped by severity and detection engine."""

    statement = select(
        Finding.severity,
        func.count(Finding.id),
    ).group_by(Finding.severity)

    engine_statement = select(
        Finding.engine,
        func.count(Finding.id),
    ).group_by(Finding.engine)

    if analysis_id is not None:
        _validate_analysis_id(analysis_id)

        statement = statement.where(
            Finding.analysis_id == analysis_id
        )

        engine_statement = engine_statement.where(
            Finding.analysis_id == analysis_id
        )

    severity_rows = session.execute(statement).all()
    engine_rows = session.execute(engine_statement).all()

    by_severity = {
        severity: count
        for severity, count in severity_rows
    }

    by_engine = {
        engine: count
        for engine, count in engine_rows
    }

    for severity in ALLOWED_SEVERITIES:
        by_severity.setdefault(severity, 0)

    return {
        "total": count_findings(session, analysis_id),
        "by_severity": by_severity,
        "by_engine": by_engine,
    }


def delete_finding(
    session: Session,
    finding_id: int,
) -> bool:
    """Delete a finding by ID. Return False if it does not exist."""

    finding = get_finding(session, finding_id)

    if finding is None:
        return False

    try:
        session.delete(finding)
        session.commit()
        return True

    except Exception:
        session.rollback()
        raise
