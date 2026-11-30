
from datetime import date, datetime

from database.connection import get_connection


PRIORITIES = ["Low", "Medium", "High", "Critical"]

STATUSES = [
    "Pending",
    "In Progress",
    "Completed",
    "Cancelled",
]


def normalize_date(value):
    """Convert date strings into date objects when necessary."""

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        return date.fromisoformat(value)

    raise ValueError("Invalid date value.")


def validate_task(
    title,
    priority,
    status,
    start_date=None,
    due_date=None,
    estimated_minutes=None,
):
    """Validate task information before saving."""

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Task title is required.")

    if priority not in PRIORITIES:
        raise ValueError("Invalid task priority.")

    if status not in STATUSES:
        raise ValueError("Invalid task status.")

    start_date = normalize_date(start_date)
    due_date = normalize_date(due_date)

    if start_date and due_date and due_date < start_date:
        raise ValueError("Due date cannot be before the start date.")

    if estimated_minutes is not None:
        if isinstance(estimated_minutes, bool) or not isinstance(
            estimated_minutes, int
        ):
            raise ValueError("Estimated time must be a whole number.")

        if estimated_minutes < 0:
            raise ValueError("Estimated time cannot be negative.")


def get_categories():
    """Retrieve available task categories."""

    connection = get_connection()

    try:
        rows = connection.execute(
            "SELECT id, name FROM categories ORDER BY name"
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def create_task(
    title,
    description="",
    category_id=None,
    priority="Medium",
    status="Pending",
    start_date=None,
    due_date=None,
    estimated_minutes=None,
):
    """Create a new task."""

    start_date = normalize_date(start_date)
    due_date = normalize_date(due_date)

    validate_task(
        title,
        priority,
        status,
        start_date,
        due_date,
        estimated_minutes,
    )

    now = datetime.now().isoformat(timespec="seconds")

    completed_at = now if status == "Completed" else None

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO tasks (
                title,
                description,
                category_id,
                priority,
                status,
                start_date,
                due_date,
                estimated_minutes,
                completed_at,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title.strip(),
                (description or "").strip(),
                category_id,
                priority,
                status,
                start_date.isoformat() if start_date else None,
                due_date.isoformat() if due_date else None,
                estimated_minutes,
                completed_at,
                now,
                now,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_tasks(
    search="",
    priority=None,
    status=None,
    category_id=None,
    sort_by="due_date",
):
    """Retrieve tasks with optional filtering and searching."""

    allowed_sort_columns = {
        "due_date": "tasks.due_date",
        "priority": """
            CASE tasks.priority
                WHEN 'Critical' THEN 1
                WHEN 'High' THEN 2
                WHEN 'Medium' THEN 3
                WHEN 'Low' THEN 4
            END
        """,
        "created_at": "tasks.created_at",
        "title": "tasks.title",
    }

    order_column = allowed_sort_columns.get(
        sort_by,
        "tasks.due_date",
    )

    query = """
        SELECT
            tasks.*,
            categories.name AS category_name
        FROM tasks
        LEFT JOIN categories
            ON tasks.category_id = categories.id
        WHERE 1=1
    """

    parameters = []

    if search and search.strip():
        query += """
            AND (
                tasks.title LIKE ?
                OR tasks.description LIKE ?
            )
        """

        search_value = f"%{search.strip()}%"
        parameters.extend([search_value, search_value])

    if priority and priority != "All":
        query += " AND tasks.priority = ?"
        parameters.append(priority)

    if status and status != "All":
        query += " AND tasks.status = ?"
        parameters.append(status)

    if category_id is not None:
        query += " AND tasks.category_id = ?"
        parameters.append(category_id)

    query += f"""
        ORDER BY
            CASE WHEN tasks.due_date IS NULL THEN 1 ELSE 0 END,
            {order_column} ASC,
            tasks.id DESC
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            query,
            parameters,
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def get_task(task_id):
    """Retrieve one task by its ID."""

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT *
            FROM tasks
            WHERE id = ?
            """,
            (task_id,),
        ).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def update_task(
    task_id,
    title,
    description="",
    category_id=None,
    priority="Medium",
    status="Pending",
    start_date=None,
    due_date=None,
    estimated_minutes=None,
):
    """Update an existing task."""

    start_date = normalize_date(start_date)
    due_date = normalize_date(due_date)

    validate_task(
        title,
        priority,
        status,
        start_date,
        due_date,
        estimated_minutes,
    )

    now = datetime.now().isoformat(timespec="seconds")

    connection = get_connection()

    try:
        existing = connection.execute(
            "SELECT completed_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()

        if existing is None:
            raise ValueError("Task could not be found.")

        completed_at = existing["completed_at"]

        if status == "Completed":
            completed_at = completed_at or now
        else:
            completed_at = None

        connection.execute(
            """
            UPDATE tasks
            SET
                title = ?,
                description = ?,
                category_id = ?,
                priority = ?,
                status = ?,
                start_date = ?,
                due_date = ?,
                estimated_minutes = ?,
                completed_at = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                title.strip(),
                (description or "").strip(),
                category_id,
                priority,
                status,
                start_date.isoformat() if start_date else None,
                due_date.isoformat() if due_date else None,
                estimated_minutes,
                completed_at,
                now,
                task_id,
            ),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_task(task_id):
    """Delete a task by its ID."""

    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,),
        )

        if cursor.rowcount == 0:
            raise ValueError("Task could not be found.")

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_task_status(task_id, status):
    """Update only a task's status."""

    if status not in STATUSES:
        raise ValueError("Invalid task status.")

    task = get_task(task_id)

    if not task:
        raise ValueError("Task could not be found.")

    return update_task(
        task_id=task_id,
        title=task["title"],
        description=task["description"] or "",
        category_id=task["category_id"],
        priority=task["priority"],
        status=status,
        start_date=task["start_date"],
        due_date=task["due_date"],
        estimated_minutes=task["estimated_minutes"],
    )
