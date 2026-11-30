
from datetime import date

from database.connection import get_connection


def get_productivity_context():
    """Retrieve tasks and goals from the database for AI processing."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id, title, description, priority, status,
                start_date, due_date, estimated_minutes,
                completed_at, created_at
            FROM tasks
            ORDER BY
                CASE priority
                    WHEN 'Critical' THEN 1
                    WHEN 'High' THEN 2
                    WHEN 'Medium' THEN 3
                    WHEN 'Low' THEN 4
                    ELSE 5
                END,
                due_date IS NULL,
                due_date ASC
        """)

        tasks = [dict(row) for row in cursor.fetchall()]

        cursor.execute("""
            SELECT
                id, title, description,
                target_date, status, progress
            FROM goals
            ORDER BY target_date IS NULL, target_date ASC
        """)

        goals = [dict(row) for row in cursor.fetchall()]

        today = date.today().isoformat()

        summary = {
            "total_tasks": len(tasks),
            "completed_tasks": 0,
            "pending_tasks": 0,
            "in_progress_tasks": 0,
            "overdue_tasks": 0,
            "total_goals": len(goals),
        }

        for task in tasks:
            status = task["status"]

            if status == "Completed":
                summary["completed_tasks"] += 1
            elif status == "Pending":
                summary["pending_tasks"] += 1
            elif status == "In Progress":
                summary["in_progress_tasks"] += 1

            due_date = task["due_date"]

            if (
                status not in ("Completed", "Cancelled")
                and due_date
                and str(due_date) < today
            ):
                summary["overdue_tasks"] += 1

        return {
            "tasks": tasks,
            "goals": goals,
            "summary": summary,
        }

    finally:
        connection.close()


def get_tasks_for_ai():
    return get_productivity_context()["tasks"]


def get_goals_for_ai():
    return get_productivity_context()["goals"]
