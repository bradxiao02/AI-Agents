
"""Repository operations for analysis events."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import AnalysisEvent


ALLOWED_SORT_FIELDS = {
    "id",
    "timestamp",
    "event_type",
    "component",
}


def _validate_analysis_id(analysis_id):
    if (
        isinstance(analysis_id, bool)
        or not isinstance(analysis_id, int)
        or analysis_id <= 0
    ):
        raise ValueError("analysis_id must be a positive integer")


def _validate_pagination(limit, offset):
    if limit is not None:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit <= 0
        ):
            raise ValueError("limit must be a positive integer")

    if (
        isinstance(offset, bool)
        or not isinstance(offset, int)
        or offset < 0
    ):
        raise ValueError("offset must be a non-negative integer")


def _validate_text(value, field, max_length=None):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")

    value = value.strip()

    if max_length and len(value) > max_length:
        raise ValueError(
            f"{field} must not exceed {max_length} characters"
        )

    return value


def _validate_sort(sort_by, descending):
    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Invalid event sort field")

    if not isinstance(descending, bool):
        raise ValueError("descending must be a boolean")


def add_event(
    session: Session,
    analysis_id: int,
    event_type: str,
    description: str,
    component: str,
):
    """Create and persist an analysis event."""

    _validate_analysis_id(analysis_id)

    event_type = _validate_text(
        event_type, "event_type", 50
    )
    description = _validate_text(
        description, "description"
    )
    component = _validate_text(
        component, "component", 50
    )

    event = AnalysisEvent(
        analysis_id=analysis_id,
        event_type=event_type,
        event_description=description,
        component=component,
    )

    try:
        session.add(event)
        session.commit()
        session.refresh(event)
        return event
    except Exception:
        session.rollback()
        raise


def get_event(session: Session, event_id: int):
    """Retrieve one event by its database ID."""

    if (
        isinstance(event_id, bool)
        or not isinstance(event_id, int)
        or event_id <= 0
    ):
        raise ValueError("event_id must be a positive integer")

    return session.get(AnalysisEvent, event_id)


def get_events(
    session: Session,
    analysis_id: int,
    event_type: str | None = None,
    component: str | None = None,
    search: str | None = None,
    limit: int | None = None,
    offset: int = 0,
    sort_by: str = "timestamp",
    descending: bool = False,
):
    """Retrieve events for an analysis with optional filters."""

    _validate_analysis_id(analysis_id)
    _validate_pagination(limit, offset)
    _validate_sort(sort_by, descending)

    statement = select(AnalysisEvent).where(
        AnalysisEvent.analysis_id == analysis_id
    )

    if event_type is not None:
        event_type = _validate_text(
            event_type, "event_type", 50
        )
        statement = statement.where(
            AnalysisEvent.event_type == event_type
        )

    if component is not None:
        component = _validate_text(
            component, "component", 50
        )
        statement = statement.where(
            AnalysisEvent.component == component
        )

    if search is not None:
        search = _validate_text(search, "search")
        pattern = f"%{search}%"
        statement = statement.where(
            AnalysisEvent.event_description.ilike(pattern)
        )

    sort_column = getattr(AnalysisEvent, sort_by)

    if descending:
        statement = statement.order_by(sort_column.desc())
    else:
        statement = statement.order_by(sort_column.asc())

    if limit is not None:
        statement = statement.limit(limit)

    if offset:
        statement = statement.offset(offset)

    return list(session.scalars(statement).all())


def search_events(
    session: Session,
    query: str,
    analysis_id: int | None = None,
    limit: int | None = None,
    offset: int = 0,
):
    """Search event descriptions, optionally within one analysis."""

    query = _validate_text(query, "query")
    _validate_pagination(limit, offset)

    statement = select(AnalysisEvent).where(
        AnalysisEvent.event_description.ilike(f"%{query}%")
    )

    if analysis_id is not None:
        _validate_analysis_id(analysis_id)
        statement = statement.where(
            AnalysisEvent.analysis_id == analysis_id
        )

    statement = statement.order_by(
        AnalysisEvent.timestamp.desc()
    )

    if limit is not None:
        statement = statement.limit(limit)

    if offset:
        statement = statement.offset(offset)

    return list(session.scalars(statement).all())


def count_events(
    session: Session,
    analysis_id: int | None = None,
    event_type: str | None = None,
    component: str | None = None,
):
    """Count events using optional filters."""

    statement = select(func.count(AnalysisEvent.id))

    if analysis_id is not None:
        _validate_analysis_id(analysis_id)
        statement = statement.where(
            AnalysisEvent.analysis_id == analysis_id
        )

    if event_type is not None:
        event_type = _validate_text(
            event_type, "event_type", 50
        )
        statement = statement.where(
            AnalysisEvent.event_type == event_type
        )

    if component is not None:
        component = _validate_text(
            component, "component", 50
        )
        statement = statement.where(
            AnalysisEvent.component == component
        )

    return session.scalar(statement) or 0


def get_event_statistics(
    session: Session,
    analysis_id: int | None = None,
):
    """Return event counts grouped by type and component."""

    base_filter = []

    if analysis_id is not None:
        _validate_analysis_id(analysis_id)
        base_filter.append(
            AnalysisEvent.analysis_id == analysis_id
        )

    total = session.scalar(
        select(func.count(AnalysisEvent.id)).where(*base_filter)
    ) or 0

    type_rows = session.execute(
        select(
            AnalysisEvent.event_type,
            func.count(AnalysisEvent.id),
        )
        .where(*base_filter)
        .group_by(AnalysisEvent.event_type)
    ).all()

    component_rows = session.execute(
        select(
            AnalysisEvent.component,
            func.count(AnalysisEvent.id),
        )
        .where(*base_filter)
        .group_by(AnalysisEvent.component)
    ).all()

    return {
        "total": total,
        "by_event_type": {
            event_type: count
            for event_type, count in type_rows
        },
        "by_component": {
            component: count
            for component, count in component_rows
        },
    }


def delete_event(session: Session, event_id: int):
    """Delete one event by ID."""

    event = get_event(session, event_id)

    if event is None:
        return False

    try:
        session.delete(event)
        session.commit()
        return True
    except Exception:
        session.rollback()
        raise
