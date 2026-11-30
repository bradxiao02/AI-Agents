
from datetime import datetime, timezone

from database.connection import get_connection


SCHEDULE_STATUSES = [
    "Scheduled",
    "Completed",
    "Cancelled",
]


def _normalize_datetime(value, field_name):
    """Validate and normalize an ISO datetime string."""

    if not value:
        raise ValueError(f"{field_name} is required.")

    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
        except (ValueError, TypeError):
            raise ValueError(
                f"{field_name} must be a valid ISO datetime."
            )

    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)

    return parsed.isoformat(timespec="seconds")


def validate_schedule(
    title,
    start_time,
    end_time,
    description="",
    task_id=None,
    status="Scheduled",
):
    """Validate schedule information before saving."""

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Schedule title is required.")

    start = _normalize_datetime(start_time, "Start time")
    end = _normalize_datetime(end_time, "End time")

    if datetime.fromisoformat(end) <= datetime.fromisoformat(start):
        raise ValueError("End time must be later than start time.")

    if status not in SCHEDULE_STATUSES:
        raise ValueError("Invalid schedule status.")

    if task_id is not None:
        if isinstance(task_id, bool) or not isinstance(task_id, int):
            raise ValueError("Task ID must be a valid integer.")

        if task_id <= 0:
            raise ValueError("Task ID must be positive.")

    if description is None:
        description = ""

    if not isinstance(description, str):
        raise ValueError("Description must be text.")

    return {
        "title": title.strip(),
        "description": description.strip(),
        "task_id": task_id,
        "start_time": start,
        "end_time": end,
        "status": status,
    }


def detect_schedule_conflicts(
    start_time,
    end_time,
    exclude_schedule_id=None,
):
    """Find schedules that overlap with a proposed time range."""

    start = _normalize_datetime(start_time, "Start time")
    end = _normalize_datetime(end_time, "End time")

    if datetime.fromisoformat(end) <= datetime.fromisoformat(start):
        raise ValueError("End time must be later than start time.")

    connection = get_connection()

    try:
        query = """
            SELECT *
            FROM schedules
            WHERE status != 'Cancelled'
        """

        parameters = []

        if exclude_schedule_id is not None:
            query += " AND id != ?"
            parameters.append(exclude_schedule_id)

        cursor = connection.cursor()
        cursor.execute(query, parameters)

        schedules = [dict(row) for row in cursor.fetchall()]

        proposed_start = datetime.fromisoformat(start)
        proposed_end = datetime.fromisoformat(end)

        conflicts = []

        for schedule in schedules:
            existing_start = datetime.fromisoformat(
                schedule["start_time"]
            )
            existing_end = datetime.fromisoformat(
                schedule["end_time"]
            )

            if (
                proposed_start < existing_end
                and proposed_end > existing_start
            ):
                conflicts.append(schedule)

        return conflicts

    finally:
        connection.close()


def create_schedule(
    title,
    start_time,
    end_time,
    description="",
    task_id=None,
    status="Scheduled",
):
    """Create a schedule after validation and conflict checking."""

    data = validate_schedule(
        title=title,
        description=description,
        task_id=task_id,
        start_time=start_time,
        end_time=end_time,
        status=status,
    )

    if status != "Cancelled":
        conflicts = detect_schedule_conflicts(
            data["start_time"],
            data["end_time"],
        )

        if conflicts:
            raise ValueError(
                "Schedule conflict detected. "
                "Choose another time or review existing activities."
            )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO schedules (
                task_id,
                title,
                description,
                start_time,
                end_time,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                data["task_id"],
                data["title"],
                data["description"],
                data["start_time"],
                data["end_time"],
                data["status"],
            ),
        )

        connection.commit()

        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_schedule(schedule_id):
    """Retrieve one schedule by ID."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT * FROM schedules WHERE id = ?",
            (schedule_id,),
        )

        row = cursor.fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def get_schedules(
    start_date=None,
    end_date=None,
    status=None,
):
    """Retrieve schedules with optional date and status filters."""

    connection = get_connection()

    try:
        query = "SELECT * FROM schedules WHERE 1=1"
        parameters = []

        if start_date:
            query += " AND date(start_time) >= date(?)"
            parameters.append(str(start_date))

        if end_date:
            query += " AND date(start_time) <= date(?)"
            parameters.append(str(end_date))

        if status:
            if status not in SCHEDULE_STATUSES:
                raise ValueError("Invalid schedule status.")

            query += " AND status = ?"
            parameters.append(status)

        query += " ORDER BY start_time ASC"

        cursor = connection.cursor()
        cursor.execute(query, parameters)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def update_schedule(schedule_id, **updates):
    """Update an existing schedule safely."""

    allowed_fields = {
        "title",
        "description",
        "task_id",
        "start_time",
        "end_time",
        "status",
    }

    if not updates:
        raise ValueError("No schedule updates provided.")

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise ValueError(
            f"Invalid schedule fields: {', '.join(invalid_fields)}"
        )

    existing = get_schedule(schedule_id)

    if existing is None:
        raise ValueError("Schedule not found.")

    data = {
        "title": existing["title"],
        "description": existing["description"] or "",
        "task_id": existing["task_id"],
        "start_time": existing["start_time"],
        "end_time": existing["end_time"],
        "status": existing["status"],
    }

    data.update(updates)

    validated = validate_schedule(**data)

    if validated["status"] != "Cancelled":
        conflicts = detect_schedule_conflicts(
            validated["start_time"],
            validated["end_time"],
            exclude_schedule_id=schedule_id,
        )

        if conflicts:
            raise ValueError(
                "Schedule conflict detected. "
                "Choose another time or review existing activities."
            )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE schedules
            SET task_id = ?,
                title = ?,
                description = ?,
                start_time = ?,
                end_time = ?,
                status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                validated["task_id"],
                validated["title"],
                validated["description"],
                validated["start_time"],
                validated["end_time"],
                validated["status"],
                schedule_id,
            ),
        )

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_schedule(schedule_id):
    """Delete a schedule by ID."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM schedules WHERE id = ?",
            (schedule_id,),
        )

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
