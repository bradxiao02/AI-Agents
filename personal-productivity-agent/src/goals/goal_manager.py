
from datetime import date, datetime

from database.connection import get_connection


GOAL_STATUSES = [
    "Active",
    "Completed",
    "Paused",
    "Cancelled",
]


def validate_goal(
    title,
    description="",
    target_date=None,
    status="Active",
    progress=0,
):
    """Validate goal information."""

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Goal title is required.")

    if not isinstance(description, str):
        raise ValueError("Goal description must be text.")

    if target_date:
        try:
            target_date = date.fromisoformat(
                str(target_date)
            ).isoformat()
        except ValueError:
            raise ValueError("Target date must be a valid date.")

    if status not in GOAL_STATUSES:
        raise ValueError("Invalid goal status.")

    if isinstance(progress, bool) or not isinstance(progress, (int, float)):
        raise ValueError("Progress must be a number.")

    if not 0 <= progress <= 100:
        raise ValueError("Progress must be between 0 and 100.")

    progress = int(progress)

    if status == "Completed":
        progress = 100

    return {
        "title": title.strip(),
        "description": description.strip(),
        "target_date": target_date,
        "status": status,
        "progress": progress,
    }


def create_goal(
    title,
    description="",
    target_date=None,
    status="Active",
    progress=0,
):
    """Create a new goal."""

    data = validate_goal(
        title,
        description,
        target_date,
        status,
        progress,
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO goals (
                title,
                description,
                target_date,
                status,
                progress
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["title"],
                data["description"],
                data["target_date"],
                data["status"],
                data["progress"],
            ),
        )

        connection.commit()

        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_goal(goal_id):
    """Retrieve one goal."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT * FROM goals WHERE id = ?",
            (goal_id,),
        )

        row = cursor.fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def get_goals(status=None):
    """Retrieve goals, optionally filtered by status."""

    connection = get_connection()

    try:
        query = "SELECT * FROM goals"
        parameters = []

        if status:
            if status not in GOAL_STATUSES:
                raise ValueError("Invalid goal status.")

            query += " WHERE status = ?"
            parameters.append(status)

        query += " ORDER BY target_date IS NULL, target_date ASC"

        cursor = connection.cursor()
        cursor.execute(query, parameters)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def update_goal(goal_id, **updates):
    """Update goal details."""

    allowed_fields = {
        "title",
        "description",
        "target_date",
        "status",
        "progress",
    }

    if not updates:
        raise ValueError("No goal updates provided.")

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise ValueError(
            f"Invalid goal fields: {', '.join(invalid_fields)}"
        )

    existing = get_goal(goal_id)

    if existing is None:
        raise ValueError("Goal not found.")

    data = {
        "title": existing["title"],
        "description": existing["description"] or "",
        "target_date": existing["target_date"],
        "status": existing["status"],
        "progress": existing["progress"],
    }

    data.update(updates)

    validated = validate_goal(**data)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE goals
            SET title = ?,
                description = ?,
                target_date = ?,
                status = ?,
                progress = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                validated["title"],
                validated["description"],
                validated["target_date"],
                validated["status"],
                validated["progress"],
                goal_id,
            ),
        )

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_goal(goal_id):
    """Delete a goal and its milestones."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM milestones WHERE goal_id = ?",
            (goal_id,),
        )

        cursor.execute(
            "DELETE FROM goals WHERE id = ?",
            (goal_id,),
        )

        deleted = cursor.rowcount > 0

        connection.commit()

        return deleted

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# MILESTONE MANAGEMENT
# ==========================================

def create_milestone(
    goal_id,
    title,
    description="",
    target_date=None,
):
    """Create a milestone belonging to an existing goal."""

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Milestone title is required.")

    if not isinstance(description, str):
        raise ValueError("Milestone description must be text.")

    if target_date:
        try:
            target_date = date.fromisoformat(
                str(target_date)
            ).isoformat()
        except ValueError:
            raise ValueError("Milestone target date is invalid.")

    if get_goal(goal_id) is None:
        raise ValueError("Associated goal does not exist.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO milestones (
                goal_id,
                title,
                description,
                target_date,
                is_completed
            )
            VALUES (?, ?, ?, ?, 0)
            """,
            (
                goal_id,
                title.strip(),
                description.strip(),
                target_date,
            ),
        )

        milestone_id = cursor.lastrowid

        connection.commit()

        return milestone_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_milestones(goal_id):
    """Retrieve all milestones belonging to a goal."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM milestones
            WHERE goal_id = ?
            ORDER BY target_date IS NULL, target_date ASC, id ASC
            """,
            (goal_id,),
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_milestone(milestone_id):
    """Retrieve one milestone."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT * FROM milestones WHERE id = ?",
            (milestone_id,),
        )

        row = cursor.fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def update_milestone(
    milestone_id,
    title=None,
    description=None,
    target_date=None,
    is_completed=None,
):
    """Update milestone information."""

    existing = get_milestone(milestone_id)

    if existing is None:
        raise ValueError("Milestone not found.")

    new_title = (
        existing["title"] if title is None else title
    )

    new_description = (
        existing["description"] or ""
        if description is None
        else description
    )

    new_target_date = (
        existing["target_date"]
        if target_date is None
        else target_date
    )

    new_completed = (
        bool(existing["is_completed"])
        if is_completed is None
        else is_completed
    )

    if not isinstance(new_title, str) or not new_title.strip():
        raise ValueError("Milestone title is required.")

    if not isinstance(new_description, str):
        raise ValueError("Milestone description must be text.")

    if not isinstance(new_completed, bool):
        raise ValueError("Milestone completion must be True or False.")

    if new_target_date:
        try:
            new_target_date = date.fromisoformat(
                str(new_target_date)
            ).isoformat()
        except ValueError:
            raise ValueError("Milestone target date is invalid.")

    completed_at = (
        datetime.now().isoformat(timespec="seconds")
        if new_completed
        else None
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE milestones
            SET title = ?,
                description = ?,
                target_date = ?,
                is_completed = ?,
                completed_at = ?
            WHERE id = ?
            """,
            (
                new_title.strip(),
                new_description.strip(),
                new_target_date,
                int(new_completed),
                completed_at,
                milestone_id,
            ),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    recalculate_goal_progress(existing["goal_id"])

    return True


def delete_milestone(milestone_id):
    """Delete a milestone and recalculate its goal progress."""

    existing = get_milestone(milestone_id)

    if existing is None:
        return False

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM milestones WHERE id = ?",
            (milestone_id,),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    recalculate_goal_progress(existing["goal_id"])

    return True


def recalculate_goal_progress(goal_id):
    """Calculate goal progress from completed milestones."""

    milestones = get_milestones(goal_id)

    if not milestones:
        return get_goal(goal_id)["progress"]

    completed = sum(
        bool(item["is_completed"])
        for item in milestones
    )

    progress = round(
        (completed / len(milestones)) * 100
    )

    goal = get_goal(goal_id)

    if goal is None:
        raise ValueError("Goal not found.")

    # Preserve terminal and paused goal states.
    if goal["status"] in ("Cancelled", "Paused"):
        return goal["progress"]

    status = (
        "Completed"
        if progress == 100
        else "Active"
    )

    update_goal(
        goal_id,
        progress=progress,
        status=status,
    )

    return progress

