
"""Repository operations for IOC indicators."""

from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session

from database.models import Indicator


ALLOWED_TYPES = {"url", "domain", "ip", "email", "hash"}

ALLOWED_SORT_FIELDS = {
    "created_at",
    "indicator_value",
    "indicator_type",
    "is_suspicious",
}


def _validate_type(indicator_type):
    if indicator_type is not None and indicator_type not in ALLOWED_TYPES:
        raise ValueError("Unsupported indicator type.")


def _validate_pagination(limit, offset):
    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    if limit is not None and limit < 1:
        raise ValueError("Limit must be positive.")


def _apply_pagination(statement, limit=None, offset=0):
    _validate_pagination(limit, offset)

    if limit is not None:
        statement = statement.limit(limit)

    if offset:
        statement = statement.offset(offset)

    return statement


def _apply_sorting(statement, sort_by="created_at", descending=True):
    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Unsupported sorting field.")

    column = getattr(Indicator, sort_by)

    if descending:
        statement = statement.order_by(column.desc(), Indicator.id.desc())
    else:
        statement = statement.order_by(column.asc(), Indicator.id.asc())

    return statement


def _apply_filters(
    statement,
    indicator_type=None,
    is_suspicious=None,
    query=None,
):
    _validate_type(indicator_type)

    if indicator_type is not None:
        statement = statement.where(
            Indicator.indicator_type == indicator_type
        )

    if is_suspicious is not None:
        if not isinstance(is_suspicious, bool):
            raise ValueError("Suspicious filter must be a boolean.")

        statement = statement.where(
            Indicator.is_suspicious.is_(is_suspicious)
        )

    if query is not None:
        if not isinstance(query, str):
            raise ValueError("Search query must be a string.")

        query = query.strip()

        if query:
            pattern = f"%{query}%"

            statement = statement.where(
                or_(
                    Indicator.indicator_value.ilike(pattern),
                    Indicator.normalized_value.ilike(pattern),
                )
            )

    return statement


def add_indicator(
    session: Session,
    analysis_id: int,
    indicator_type: str,
    indicator_value: str,
    source: str,
    normalized_value: str | None = None,
    is_suspicious: bool = False,
):
    """Add an indicator while preventing duplicates within one analysis."""

    _validate_type(indicator_type)

    if not isinstance(indicator_value, str) or not indicator_value.strip():
        raise ValueError("Indicator value must be a non-empty string.")

    if not isinstance(source, str) or not source.strip():
        raise ValueError("Indicator source must be a non-empty string.")

    if normalized_value is not None:
        if not isinstance(normalized_value, str) or not normalized_value.strip():
            raise ValueError("Normalized value must be a non-empty string.")

    if not isinstance(is_suspicious, bool):
        raise ValueError("Suspicious status must be a boolean.")

    if not isinstance(analysis_id, int) or isinstance(analysis_id, bool):
        raise ValueError("Analysis ID must be an integer.")

    lookup_value = normalized_value or indicator_value

    try:
        statement = select(Indicator).where(
            Indicator.analysis_id == analysis_id,
            Indicator.indicator_type == indicator_type,
            or_(
                Indicator.normalized_value == lookup_value,
                Indicator.indicator_value == indicator_value,
            ),
        )

        existing = session.scalar(statement)

        if existing:
            if is_suspicious:
                existing.is_suspicious = True

            session.commit()
            session.refresh(existing)
            return existing

        indicator = Indicator(
            analysis_id=analysis_id,
            indicator_type=indicator_type,
            indicator_value=indicator_value,
            normalized_value=normalized_value,
            source=source,
            is_suspicious=is_suspicious,
        )

        session.add(indicator)
        session.commit()
        session.refresh(indicator)

        return indicator

    except Exception:
        session.rollback()
        raise


def get_indicators(
    session: Session,
    analysis_id: int,
    indicator_type: str | None = None,
    is_suspicious: bool | None = None,
    limit: int | None = None,
    offset: int = 0,
    query: str | None = None,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """Retrieve indicators belonging to a specific analysis."""

    if not isinstance(analysis_id, int) or isinstance(analysis_id, bool):
        raise ValueError("Analysis ID must be an integer.")

    statement = select(Indicator).where(
        Indicator.analysis_id == analysis_id
    )

    statement = _apply_filters(
        statement,
        indicator_type,
        is_suspicious,
        query,
    )

    statement = _apply_sorting(statement, sort_by, descending)
    statement = _apply_pagination(statement, limit, offset)

    return list(session.scalars(statement).all())


def get_all_indicators(
    session: Session,
    indicator_type: str | None = None,
    is_suspicious: bool | None = None,
    limit: int | None = None,
    offset: int = 0,
    query: str | None = None,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """Retrieve indicators across all analyses."""

    statement = select(Indicator)

    statement = _apply_filters(
        statement,
        indicator_type,
        is_suspicious,
        query,
    )

    statement = _apply_sorting(statement, sort_by, descending)
    statement = _apply_pagination(statement, limit, offset)

    return list(session.scalars(statement).all())


def search_indicators(
    session: Session,
    query: str,
    indicator_type: str | None = None,
    is_suspicious: bool | None = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """Search IOC values and normalized values."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    return get_all_indicators(
        session,
        indicator_type=indicator_type,
        is_suspicious=is_suspicious,
        limit=limit,
        offset=offset,
        query=query,
        sort_by=sort_by,
        descending=descending,
    )


def get_ioc_history(
    session: Session,
    indicator_type: str,
    indicator_value: str,
):
    """
    Retrieve every occurrence of an IOC across analyses.

    Matches either the normalized value or the original value.
    Historical records are preserved.
    """

    _validate_type(indicator_type)

    if not isinstance(indicator_value, str) or not indicator_value.strip():
        raise ValueError("Indicator value must be a non-empty string.")

    value = indicator_value.strip()

    statement = select(Indicator).where(
        Indicator.indicator_type == indicator_type,
        or_(
            Indicator.normalized_value == value,
            Indicator.indicator_value == value,
        ),
    )

    statement = statement.order_by(
        Indicator.created_at.desc(),
        Indicator.id.desc(),
    )

    return list(session.scalars(statement).all())


def get_unique_iocs(
    session: Session,
    indicator_type: str | None = None,
    is_suspicious: bool | None = None,
    query: str | None = None,
    limit: int | None = None,
    offset: int = 0,
    sort_by: str = "created_at",
    descending: bool = True,
):
    """
    Return one representative record per normalized IOC.

    Original Indicator records remain untouched.
    Suspicious occurrences take priority when selecting representatives.
    """

    _validate_type(indicator_type)
    _validate_pagination(limit, offset)

    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Unsupported sorting field.")

    indicators = get_all_indicators(
        session,
        indicator_type=indicator_type,
        is_suspicious=is_suspicious,
        query=query,
    )

    unique = {}

    for indicator in indicators:
        value = indicator.normalized_value or indicator.indicator_value
        key = (indicator.indicator_type, value)

        existing = unique.get(key)

        if existing is None:
            unique[key] = indicator

        elif indicator.is_suspicious and not existing.is_suspicious:
            unique[key] = indicator

    results = list(unique.values())

    def sort_value(indicator):
        value = getattr(indicator, sort_by)

        if sort_by == "created_at":
            return value or ""

        if sort_by == "indicator_value":
            return (value or "").lower()

        if sort_by == "indicator_type":
            return (value or "").lower()

        return bool(value)

    results.sort(
        key=lambda item: (
            sort_value(item),
            item.id,
        ),
        reverse=descending,
    )

    if offset:
        results = results[offset:]

    if limit is not None:
        results = results[:limit]

    return results


def count_indicators(
    session: Session,
    indicator_type: str | None = None,
    is_suspicious: bool | None = None,
    query: str | None = None,
):
    """Count IOC occurrences using the supplied filters."""

    statement = select(func.count(Indicator.id))

    statement = _apply_filters(
        statement,
        indicator_type,
        is_suspicious,
        query,
    )

    return session.scalar(statement) or 0


def count_unique_iocs(
    session: Session,
    indicator_type: str | None = None,
    is_suspicious: bool | None = None,
    query: str | None = None,
):
    """Count unique IOC values after deduplication."""

    return len(
        get_unique_iocs(
            session,
            indicator_type=indicator_type,
            is_suspicious=is_suspicious,
            query=query,
        )
    )
