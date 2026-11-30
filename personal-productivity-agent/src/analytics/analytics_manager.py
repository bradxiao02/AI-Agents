
from datetime import date, timedelta

from database.connection import get_connection


def _fetch_all(query, parameters=()):
    connection = get_connection()
    try:
        cursor = connection.execute(query, parameters)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


def _fetch_one(query, parameters=()):
    connection = get_connection()
    try:
        cursor = connection.execute(query, parameters)
        row = cursor.fetchone()
        return dict(row) if row else {}
    finally:
        connection.close()


def get_task_statistics():
    return _fetch_one("""
        SELECT
            COUNT(*) AS total_tasks,

            COALESCE(SUM(CASE
                WHEN status = 'Completed' THEN 1 ELSE 0
            END), 0) AS completed_tasks,

            COALESCE(SUM(CASE
                WHEN status = 'Pending' THEN 1 ELSE 0
            END), 0) AS pending_tasks,

            COALESCE(SUM(CASE
                WHEN status = 'In Progress' THEN 1 ELSE 0
            END), 0) AS in_progress_tasks,

            COALESCE(SUM(CASE
                WHEN status = 'Cancelled' THEN 1 ELSE 0
            END), 0) AS cancelled_tasks,

            COALESCE(SUM(CASE
                WHEN due_date < date('now')
                AND status NOT IN ('Completed', 'Cancelled')
                THEN 1 ELSE 0
            END), 0) AS overdue_tasks

        FROM tasks
    """)


def get_completion_trend(days=30):
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ValueError("Days must be a positive integer.")

    start_date = date.today() - timedelta(days=days - 1)

    rows = _fetch_all("""
        SELECT
            date(completed_at) AS completion_date,
            COUNT(*) AS completed_count
        FROM tasks
        WHERE status = 'Completed'
        AND completed_at IS NOT NULL
        AND date(completed_at) >= ?
        AND date(completed_at) <= date('now')
        GROUP BY date(completed_at)
        ORDER BY completion_date
    """, (start_date.isoformat(),))

    completion_map = {
        row["completion_date"]: row["completed_count"]
        for row in rows
    }

    return [
        {
            "date": (start_date + timedelta(days=offset)).isoformat(),
            "completed": completion_map.get(
                (start_date + timedelta(days=offset)).isoformat(), 0
            ),
        }
        for offset in range(days)
    ]


def get_priority_distribution():
    return _fetch_all("""
        SELECT
            priority,
            COUNT(*) AS task_count
        FROM tasks
        GROUP BY priority
        ORDER BY
            CASE priority
                WHEN 'Critical' THEN 1
                WHEN 'High' THEN 2
                WHEN 'Medium' THEN 3
                WHEN 'Low' THEN 4
                ELSE 5
            END
    """)


def get_status_distribution():
    return _fetch_all("""
        SELECT
            status,
            COUNT(*) AS task_count
        FROM tasks
        GROUP BY status
        ORDER BY status
    """)


def get_category_statistics():
    return _fetch_all("""
        SELECT
            COALESCE(c.name, 'Uncategorized') AS category,
            COUNT(t.id) AS total_tasks,

            COALESCE(SUM(CASE
                WHEN t.status = 'Completed' THEN 1 ELSE 0
            END), 0) AS completed_tasks,

            COALESCE(SUM(CASE
                WHEN t.status NOT IN ('Completed', 'Cancelled')
                AND t.due_date < date('now')
                THEN 1 ELSE 0
            END), 0) AS overdue_tasks

        FROM tasks t
        LEFT JOIN categories c ON t.category_id = c.id
        GROUP BY c.id, c.name
        ORDER BY total_tasks DESC
    """)


def get_goal_statistics():
    return _fetch_one("""
        SELECT
            COUNT(*) AS total_goals,

            COALESCE(SUM(CASE
                WHEN status = 'Active' THEN 1 ELSE 0
            END), 0) AS active_goals,

            COALESCE(SUM(CASE
                WHEN status = 'Completed' THEN 1 ELSE 0
            END), 0) AS completed_goals,

            COALESCE(SUM(CASE
                WHEN status = 'Paused' THEN 1 ELSE 0
            END), 0) AS paused_goals,

            COALESCE(SUM(CASE
                WHEN status = 'Cancelled' THEN 1 ELSE 0
            END), 0) AS cancelled_goals,

            COALESCE(ROUND(AVG(progress), 1), 0)
                AS average_progress

        FROM goals
    """)


def get_goal_progress():
    return _fetch_all("""
        SELECT
            id,
            title,
            status,
            progress,
            target_date
        FROM goals
        ORDER BY progress DESC, target_date ASC
    """)


def get_schedule_statistics():
    return _fetch_one("""
        SELECT
            COUNT(*) AS total_schedules,

            COALESCE(SUM(CASE
                WHEN status = 'Scheduled' THEN 1 ELSE 0
            END), 0) AS scheduled_activities,

            COALESCE(SUM(CASE
                WHEN status = 'Completed' THEN 1 ELSE 0
            END), 0) AS completed_activities,

            COALESCE(SUM(CASE
                WHEN status = 'Cancelled' THEN 1 ELSE 0
            END), 0) AS cancelled_activities,

            COALESCE(ROUND(SUM(
                CASE
                    WHEN status != 'Cancelled'
                    THEN (
                        julianday(end_time) -
                        julianday(start_time)
                    ) * 24
                    ELSE 0
                END
            ), 2), 0) AS scheduled_hours

        FROM schedules
    """)


def get_analytics_data(days=30):
    return {
        "task_statistics": get_task_statistics(),
        "completion_trend": get_completion_trend(days),
        "priority_distribution": get_priority_distribution(),
        "status_distribution": get_status_distribution(),
        "category_statistics": get_category_statistics(),
        "goal_statistics": get_goal_statistics(),
        "goal_progress": get_goal_progress(),
        "schedule_statistics": get_schedule_statistics(),
    }
