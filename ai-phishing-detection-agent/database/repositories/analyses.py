
"""Repository operations for PhishShield AI analyses."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256

from sqlalchemy import select, desc, asc, func, or_
from sqlalchemy.orm import Session, selectinload

from config.settings import DEFAULT_CONTENT_RETENTION_DAYS
from database.models import (
    Analysis,
    AnalysisEvent,
    AppSetting,
)


ALLOWED_ANALYSIS_TYPES = {"email", "url", "message"}

ALLOWED_STATUSES = {
    "pending",
    "processing",
    "completed",
    "partial",
    "failed",
}

ALLOWED_SORT_FIELDS = {
    "created_at",
    "completed_at",
    "risk_score",
    "status",
    "analysis_type",
}


def calculate_content_hash(content: str) -> str:
    """Calculate the SHA-256 hash of submitted content."""

    return sha256(content.encode("utf-8")).hexdigest()


def get_content_retention_days(session: Session) -> int:
    """Retrieve the configured content retention period."""

    setting = session.scalar(
        select(AppSetting).where(
            AppSetting.setting_key == "content_retention_days"
        )
    )

    try:
        retention_days = (
            int(setting.setting_value)
            if setting
            else DEFAULT_CONTENT_RETENTION_DAYS
        )
    except (TypeError, ValueError):
        retention_days = DEFAULT_CONTENT_RETENTION_DAYS

    if retention_days < 1:
        raise ValueError("Retention must be at least one day.")

    return retention_days


def create_analysis(
    session: Session,
    analysis_type: str,
    submitted_content: str,
    retention_days: int | None = None,
) -> Analysis:
    """Create a new analysis and its submission event."""

    if analysis_type not in ALLOWED_ANALYSIS_TYPES:
        raise ValueError("Unsupported analysis type.")

    if not isinstance(submitted_content, str) or not submitted_content.strip():
        raise ValueError("Submitted content cannot be empty.")

    if retention_days is not None:
        if (
            not isinstance(retention_days, int)
            or isinstance(retention_days, bool)
            or retention_days < 1
        ):
            raise ValueError("Retention must be at least one day.")
    else:
        retention_days = get_content_retention_days(session)

    now = datetime.now(timezone.utc)

    analysis = Analysis(
        analysis_type=analysis_type,
        submitted_content=submitted_content,
        content_hash=calculate_content_hash(submitted_content),
        content_expires_at=now + timedelta(days=retention_days),
        status="pending",
    )

    try:
        session.add(analysis)
        session.flush()

        event = AnalysisEvent(
            analysis_id=analysis.id,
            event_type="submitted",
            event_description="Content submitted for analysis.",
            component="analysis_repository",
        )

        session.add(event)
        session.commit()
        session.refresh(analysis)

        return analysis

    except Exception:
        session.rollback()
        raise


def get_analysis(session: Session, analysis_id: int):
    """Retrieve an analysis by its database ID."""

    statement = select(Analysis).where(
        Analysis.id == analysis_id
    )

    return session.scalar(statement)


def get_analysis_by_uuid(session: Session, analysis_uuid: str):
    """Retrieve an analysis by its UUID."""

    if not isinstance(analysis_uuid, str) or not analysis_uuid.strip():
        raise ValueError("Analysis UUID must be provided.")

    statement = select(Analysis).where(
        Analysis.analysis_uuid == analysis_uuid.strip()
    )

    return session.scalar(statement)


def get_analysis_details(session: Session, analysis_id: int):
    """Retrieve an analysis together with all associated records."""

    statement = (
        select(Analysis)
        .options(
            selectinload(Analysis.findings),
            selectinload(Analysis.indicators),
            selectinload(Analysis.reports),
            selectinload(Analysis.events),
        )
        .where(Analysis.id == analysis_id)
    )

    return session.scalar(statement)


def _validate_filters(
    analysis_type=None,
    status=None,
    classification=None,
    min_risk_score=None,
    max_risk_score=None,
):
    """Validate analysis history filters."""

    if analysis_type is not None:
        if analysis_type not in ALLOWED_ANALYSIS_TYPES:
            raise ValueError("Unsupported analysis type.")

    if status is not None:
        if status not in ALLOWED_STATUSES:
            raise ValueError("Unsupported analysis status.")

    if classification is not None:
        if not isinstance(classification, str) or not classification.strip():
            raise ValueError("Invalid classification.")

    for score in (min_risk_score, max_risk_score):
        if score is not None:
            if (
                not isinstance(score, int)
                or isinstance(score, bool)
                or not 0 <= score <= 100
            ):
                raise ValueError("Risk scores must be between 0 and 100.")

    if (
        min_risk_score is not None
        and max_risk_score is not None
        and min_risk_score > max_risk_score
    ):
        raise ValueError("Minimum risk score cannot exceed maximum.")


def _apply_analysis_filters(
    statement,
    analysis_type=None,
    status=None,
    classification=None,
    min_risk_score=None,
    max_risk_score=None,
    query=None,
):
    """Apply shared filters to analysis queries."""

    _validate_filters(
        analysis_type,
        status,
        classification,
        min_risk_score,
        max_risk_score,
    )

    if analysis_type is not None:
        statement = statement.where(
            Analysis.analysis_type == analysis_type
        )

    if status is not None:
        statement = statement.where(
            Analysis.status == status
        )

    if classification is not None:
        statement = statement.where(
            Analysis.classification.ilike(classification.strip())
        )

    if min_risk_score is not None:
        statement = statement.where(
            Analysis.risk_score >= min_risk_score
        )

    if max_risk_score is not None:
        statement = statement.where(
            Analysis.risk_score <= max_risk_score
        )

    if query is not None:
        if not isinstance(query, str):
            raise ValueError("Search query must be a string.")

        query = query.strip()

        if query:
            pattern = f"%{query}%"

            statement = statement.where(
                or_(
                    Analysis.analysis_uuid.ilike(pattern),
                    Analysis.content_hash.ilike(pattern),
                    Analysis.classification.ilike(pattern),
                    Analysis.analysis_type.ilike(pattern),
                )
            )

    return statement


def _apply_sorting(
    statement,
    sort_by="created_at",
    descending=True,
):
    """Apply validated sorting to an analysis query."""

    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Unsupported analysis sorting field.")

    if not isinstance(descending, bool):
        raise ValueError("Descending must be a boolean.")

    column = getattr(Analysis, sort_by)

    if descending:
        statement = statement.order_by(
            column.desc().nullslast(),
            Analysis.id.desc(),
        )
    else:
        statement = statement.order_by(
            column.asc().nullsfirst(),
            Analysis.id.asc(),
        )

    return statement


def _apply_pagination(statement, limit=50, offset=0):
    """Apply validated pagination."""

    if (
        not isinstance(offset, int)
        or isinstance(offset, bool)
        or offset < 0
    ):
        raise ValueError("Offset must be a non-negative integer.")

    if limit is not None:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit < 1
        ):
            raise ValueError("Limit must be a positive integer.")

    if limit is not None:
        statement = statement.limit(limit)

    if offset:
        statement = statement.offset(offset)

    return statement


def list_analyses(
    session: Session,
    limit: int = 50,
    analysis_type: str | None = None,
    status: str | None = None,
    classification: str | None = None,
    min_risk_score: int | None = None,
    max_risk_score: int | None = None,
    query: str | None = None,
    offset: int = 0,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """Retrieve filtered and paginated analysis history."""

    statement = select(Analysis)

    statement = _apply_analysis_filters(
        statement,
        analysis_type=analysis_type,
        status=status,
        classification=classification,
        min_risk_score=min_risk_score,
        max_risk_score=max_risk_score,
        query=query,
    )

    statement = _apply_sorting(
        statement,
        sort_by,
        descending,
    )

    statement = _apply_pagination(
        statement,
        limit,
        offset,
    )

    return list(session.scalars(statement).all())


def search_analyses(
    session: Session,
    query: str,
    analysis_type: str | None = None,
    status: str | None = None,
    classification: str | None = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """Search historical analyses."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    statement = select(Analysis)

    statement = _apply_analysis_filters(
        statement,
        analysis_type=analysis_type,
        status=status,
        classification=classification,
        query=query,
    )

    statement = _apply_sorting(
        statement,
        sort_by,
        descending,
    )

    statement = _apply_pagination(
        statement,
        limit,
        offset,
    )

    return list(session.scalars(statement).all())


def count_analyses(
    session: Session,
    analysis_type: str | None = None,
    status: str | None = None,
    classification: str | None = None,
    min_risk_score: int | None = None,
    max_risk_score: int | None = None,
    query: str | None = None,
):
    """Count analyses matching the supplied filters."""

    statement = select(func.count(Analysis.id))

    statement = _apply_analysis_filters(
        statement,
        analysis_type=analysis_type,
        status=status,
        classification=classification,
        min_risk_score=min_risk_score,
        max_risk_score=max_risk_score,
        query=query,
    )

    return session.scalar(statement) or 0


def get_analysis_statistics(session: Session):
    """Generate analysis history statistics."""

    total = count_analyses(session)

    status_rows = session.execute(
        select(
            Analysis.status,
            func.count(Analysis.id),
        ).group_by(Analysis.status)
    ).all()

    type_rows = session.execute(
        select(
            Analysis.analysis_type,
            func.count(Analysis.id),
        ).group_by(Analysis.analysis_type)
    ).all()

    classification_rows = session.execute(
        select(
            Analysis.classification,
            func.count(Analysis.id),
        )
        .where(Analysis.classification.is_not(None))
        .group_by(Analysis.classification)
    ).all()

    average_risk = session.scalar(
        select(func.avg(Analysis.risk_score)).where(
            Analysis.risk_score.is_not(None)
        )
    )

    return {
        "total": total,
        "by_status": dict(status_rows),
        "by_type": dict(type_rows),
        "by_classification": dict(classification_rows),
        "average_risk_score": (
            round(float(average_risk), 2)
            if average_risk is not None
            else None
        ),
    }


def update_analysis_status(
    session: Session,
    analysis_id: int,
    status: str,
    description: str | None = None,
):
    """Update analysis status and record the change."""

    if status not in ALLOWED_STATUSES:
        raise ValueError("Invalid analysis status.")

    analysis = get_analysis(session, analysis_id)

    if analysis is None:
        raise ValueError("Analysis not found.")

    try:
        analysis.status = status

        if status in {"completed", "failed"}:
            analysis.completed_at = datetime.now(timezone.utc)

        event = AnalysisEvent(
            analysis_id=analysis.id,
            event_type=f"status_{status}",
            event_description=(
                description or f"Analysis status changed to {status}."
            ),
            component="analysis_repository",
        )

        session.add(event)
        session.commit()
        session.refresh(analysis)

        return analysis

    except Exception:
        session.rollback()
        raise
