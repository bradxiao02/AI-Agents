
"""Repository operations for generated analysis reports."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import Report


ALLOWED_REPORT_TYPES = {"pdf", "json"}

ALLOWED_REPORT_STATUSES = {
    "generated",
    "failed",
    "pending",
}

ALLOWED_SORT_FIELDS = {
    "id",
    "generated_at",
    "report_type",
    "status",
}


def _validate_id(value: int, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer.")

    if value < 1:
        raise ValueError(f"{name} must be positive.")


def _validate_pagination(limit: int, offset: int) -> None:
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not isinstance(offset, int) or isinstance(offset, bool):
        raise ValueError("Offset must be an integer.")

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")


def add_report(
    session: Session,
    analysis_id: int,
    report_type: str,
    file_path: str,
):
    """Create and persist a generated report record."""

    _validate_id(analysis_id, "Analysis ID")

    if not isinstance(report_type, str):
        raise ValueError("Report type must be a string.")

    report_type = report_type.strip().lower()

    if report_type not in ALLOWED_REPORT_TYPES:
        raise ValueError("Only PDF and JSON reports are supported.")

    if not isinstance(file_path, str) or not file_path.strip():
        raise ValueError("File path must be a non-empty string.")

    report = Report(
        analysis_id=analysis_id,
        report_type=report_type,
        file_path=file_path.strip(),
        status="generated",
    )

    try:
        session.add(report)
        session.commit()
        session.refresh(report)
        return report

    except Exception:
        session.rollback()
        raise


def get_report(
    session: Session,
    report_id: int,
):
    """Retrieve a report by database ID."""

    _validate_id(report_id, "Report ID")

    return session.get(Report, report_id)


def get_reports(
    session: Session,
    analysis_id: int,
    report_type: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
    sort_by: str = "generated_at",
    descending: bool = True,
):
    """Retrieve reports for an analysis with filtering and pagination."""

    _validate_id(analysis_id, "Analysis ID")
    _validate_pagination(limit, offset)

    if report_type is not None:
        if not isinstance(report_type, str):
            raise ValueError("Invalid report type.")

        report_type = report_type.strip().lower()

        if report_type not in ALLOWED_REPORT_TYPES:
            raise ValueError("Invalid report type.")

    if status is not None and status not in ALLOWED_REPORT_STATUSES:
        raise ValueError("Invalid report status.")

    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValueError("Invalid report sort field.")

    if not isinstance(descending, bool):
        raise ValueError("Descending must be a boolean.")

    statement = select(Report).where(
        Report.analysis_id == analysis_id
    )

    if report_type:
        statement = statement.where(
            Report.report_type == report_type
        )

    if status:
        statement = statement.where(
            Report.status == status
        )

    sort_column = getattr(Report, sort_by)

    statement = statement.order_by(
        sort_column.desc() if descending else sort_column.asc()
    )

    statement = statement.offset(offset).limit(limit)

    return list(session.scalars(statement).all())


def get_all_reports(
    session: Session,
    report_type: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    """Retrieve reports across all analyses."""

    _validate_pagination(limit, offset)

    statement = select(Report)

    if report_type is not None:
        if report_type not in ALLOWED_REPORT_TYPES:
            raise ValueError("Invalid report type.")

        statement = statement.where(
            Report.report_type == report_type
        )

    if status is not None:
        if status not in ALLOWED_REPORT_STATUSES:
            raise ValueError("Invalid report status.")

        statement = statement.where(
            Report.status == status
        )

    statement = (
        statement
        .order_by(Report.generated_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(session.scalars(statement).all())


def search_reports(
    session: Session,
    query: str,
    analysis_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
):
    """Search report metadata without reading report file contents."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    _validate_pagination(limit, offset)

    statement = select(Report).where(
        Report.file_path.ilike(f"%{query.strip()}%")
        | Report.report_type.ilike(f"%{query.strip()}%")
        | Report.status.ilike(f"%{query.strip()}%")
    )

    if analysis_id is not None:
        _validate_id(analysis_id, "Analysis ID")

        statement = statement.where(
            Report.analysis_id == analysis_id
        )

    statement = (
        statement
        .order_by(Report.generated_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(session.scalars(statement).all())


def count_reports(
    session: Session,
    analysis_id: int | None = None,
    report_type: str | None = None,
    status: str | None = None,
) -> int:
    """Count reports globally or using supplied filters."""

    statement = select(func.count(Report.id))

    if analysis_id is not None:
        _validate_id(analysis_id, "Analysis ID")

        statement = statement.where(
            Report.analysis_id == analysis_id
        )

    if report_type is not None:
        if report_type not in ALLOWED_REPORT_TYPES:
            raise ValueError("Invalid report type.")

        statement = statement.where(
            Report.report_type == report_type
        )

    if status is not None:
        if status not in ALLOWED_REPORT_STATUSES:
            raise ValueError("Invalid report status.")

        statement = statement.where(
            Report.status == status
        )

    return session.scalar(statement) or 0


def get_report_statistics(
    session: Session,
    analysis_id: int | None = None,
) -> dict:
    """Return report counts grouped by type and status."""

    type_statement = select(
        Report.report_type,
        func.count(Report.id),
    ).group_by(Report.report_type)

    status_statement = select(
        Report.status,
        func.count(Report.id),
    ).group_by(Report.status)

    if analysis_id is not None:
        _validate_id(analysis_id, "Analysis ID")

        type_statement = type_statement.where(
            Report.analysis_id == analysis_id
        )

        status_statement = status_statement.where(
            Report.analysis_id == analysis_id
        )

    type_rows = session.execute(type_statement).all()
    status_rows = session.execute(status_statement).all()

    by_type = dict(type_rows)
    by_status = dict(status_rows)

    for report_type in ALLOWED_REPORT_TYPES:
        by_type.setdefault(report_type, 0)

    for report_status in ALLOWED_REPORT_STATUSES:
        by_status.setdefault(report_status, 0)

    return {
        "total": count_reports(session, analysis_id),
        "by_type": by_type,
        "by_status": by_status,
    }


def update_report_status(
    session: Session,
    report_id: int,
    status: str,
):
    """Update report generation status."""

    _validate_id(report_id, "Report ID")

    if status not in ALLOWED_REPORT_STATUSES:
        raise ValueError("Invalid report status.")

    report = get_report(session, report_id)

    if report is None:
        raise ValueError("Report not found.")

    try:
        report.status = status
        session.commit()
        session.refresh(report)
        return report

    except Exception:
        session.rollback()
        raise


def delete_report(
    session: Session,
    report_id: int,
) -> bool:
    """Delete a report database record without deleting its file."""

    _validate_id(report_id, "Report ID")

    report = get_report(session, report_id)

    if report is None:
        return False

    try:
        session.delete(report)
        session.commit()
        return True

    except Exception:
        session.rollback()
        raise

