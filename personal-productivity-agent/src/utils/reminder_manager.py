
from datetime import date, datetime, timedelta

from database.connection import get_connection


def _fetch_all(query, parameters=()):
    connection = get_connection()

    try:
        cursor = connection.execute(query, parameters)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


def get_task_reminders(days_ahead=3):
    """
    Retrieve overdue tasks, tasks due today,
    and tasks approaching their deadlines.
    """

    if (
        not isinstance(days_ahead, int)
        or isinstance(days_ahead, bool)
        or days_ahead < 1
    ):
        raise ValueError("days_ahead must be a positive integer.")

    today = date.today()
    deadline = today + timedelta(days=days_ahead)

    rows = _fetch_all("""
        SELECT
            id,
            title,
            description,
            priority,
            status,
            due_date
        FROM tasks
        WHERE due_date IS NOT NULL
        AND status NOT IN ('Completed', 'Cancelled')
        AND due_date <= ?
        ORDER BY due_date ASC
    """, (deadline.isoformat(),))

    reminders = []

    for task in rows:
        due_date = date.fromisoformat(task["due_date"])
        days_remaining = (due_date - today).days

        if days_remaining < 0:
            reminder_type = "overdue"
            message = f"Overdue by {abs(days_remaining)} day(s)"

        elif days_remaining == 0:
            reminder_type = "due_today"
            message = "This task is due today"

        else:
            reminder_type = "upcoming_deadline"
            message = f"Due in {days_remaining} day(s)"

        reminders.append({
            **task,
            "type": reminder_type,
            "message": message,
            "days_remaining": days_remaining,
        })

    return reminders


def get_schedule_reminders(hours_ahead=24):
    """
    Retrieve scheduled activities happening now
    or starting within the specified number of hours.
    """

    if (
        not isinstance(hours_ahead, int)
        or isinstance(hours_ahead, bool)
        or hours_ahead < 1
    ):
        raise ValueError("hours_ahead must be a positive integer.")

    now = datetime.now()
    end_time = now + timedelta(hours=hours_ahead)

    rows = _fetch_all("""
        SELECT
            id,
            task_id,
            title,
            description,
            start_time,
            end_time,
            status
        FROM schedules
        WHERE status = 'Scheduled'
        AND datetime(end_time) >= datetime(?)
        AND datetime(start_time) <= datetime(?)
        ORDER BY datetime(start_time) ASC
    """, (
        now.isoformat(timespec="seconds"),
        end_time.isoformat(timespec="seconds"),
    ))

    reminders = []

    for activity in rows:
        start = datetime.fromisoformat(activity["start_time"])
        end = datetime.fromisoformat(activity["end_time"])

        if start <= now <= end:
            reminder_type = "happening_now"
            message = "This activity is happening now"
        else:
            reminder_type = "upcoming_activity"
            message = f"Starts at {start.strftime('%H:%M')}"

        reminders.append({
            **activity,
            "type": reminder_type,
            "message": message,
        })

    return reminders


def get_reminders(days_ahead=3, hours_ahead=24):
    """
    Retrieve all task and schedule reminders.
    """

    task_reminders = get_task_reminders(days_ahead)
    schedule_reminders = get_schedule_reminders(hours_ahead)

    priority_order = {
        "overdue": 0,
        "due_today": 1,
        "happening_now": 2,
        "upcoming_deadline": 3,
        "upcoming_activity": 4,
    }

    reminders = task_reminders + schedule_reminders

    reminders.sort(
        key=lambda item: (
            priority_order.get(item["type"], 5),
            item.get("due_date") or item.get("start_time", ""),
        )
    )

    return reminders


def get_reminder_summary(days_ahead=3, hours_ahead=24):
    """
    Return reminder counts grouped by reminder type.
    """

    reminders = get_reminders(
        days_ahead=days_ahead,
        hours_ahead=hours_ahead,
    )

    summary = {
        "total": len(reminders),
        "overdue": 0,
        "due_today": 0,
        "upcoming_deadlines": 0,
        "happening_now": 0,
        "upcoming_activities": 0,
    }

    mapping = {
        "overdue": "overdue",
        "due_today": "due_today",
        "upcoming_deadline": "upcoming_deadlines",
        "happening_now": "happening_now",
        "upcoming_activity": "upcoming_activities",
    }

    for reminder in reminders:
        key = mapping.get(reminder["type"])

        if key:
            summary[key] += 1

    return summary
