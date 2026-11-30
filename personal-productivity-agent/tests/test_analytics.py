
from datetime import date, timedelta

import pytest

from database.init_db import initialize_database
from src.analytics.analytics_manager import (
    get_task_statistics,
    get_completion_trend,
    get_priority_distribution,
    get_status_distribution,
    get_category_statistics,
    get_goal_statistics,
    get_goal_progress,
    get_schedule_statistics,
    get_analytics_data,
)


@pytest.fixture(autouse=True)
def setup_database(monkeypatch, tmp_path):
    database_path = tmp_path / "test_analytics.db"

    monkeypatch.setattr(
        "config.settings.DATABASE_PATH",
        database_path,
    )
    monkeypatch.setattr(
        "database.connection.DATABASE_PATH",
        database_path,
    )

    initialize_database()


def test_empty_task_statistics():
    stats = get_task_statistics()

    assert stats["total_tasks"] == 0
    assert stats["completed_tasks"] == 0
    assert stats["overdue_tasks"] == 0


def test_task_statistics():
    from src.tasks.task_manager import create_task, update_task

    first = create_task(
        title="Completed Task",
        priority="High",
    )

    create_task(
        title="Pending Task",
        priority="Low",
    )

    update_task(
    first,
    title="Completed Task",
    status="Completed",
)

def test_completion_trend():
    trend = get_completion_trend(days=7)

    assert len(trend) == 7
    assert all("date" in item for item in trend)
    assert all("completed" in item for item in trend)


def test_completion_trend_rejects_invalid_days():
    with pytest.raises(ValueError):
        get_completion_trend(days=0)


def test_priority_distribution():
    from src.tasks.task_manager import create_task

    create_task("Critical Task", priority="Critical")
    create_task("High Task", priority="High")
    create_task("Low Task", priority="Low")

    distribution = get_priority_distribution()

    assert len(distribution) == 3

    counts = {
        item["priority"]: item["task_count"]
        for item in distribution
    }

    assert counts["Critical"] == 1
    assert counts["High"] == 1
    assert counts["Low"] == 1


def test_status_distribution():
    from src.tasks.task_manager import create_task

    create_task("Pending Task", status="Pending")
    create_task("Progress Task", status="In Progress")

    distribution = get_status_distribution()

    assert len(distribution) == 2


def test_category_statistics():
    from src.tasks.task_manager import create_task

    create_task("Uncategorized Task")

    statistics = get_category_statistics()

    assert len(statistics) == 1
    assert statistics[0]["category"] == "Uncategorized"
    assert statistics[0]["total_tasks"] == 1


def test_goal_statistics():
    from src.goals.goal_manager import create_goal

    create_goal("First Goal")
    create_goal("Second Goal")

    stats = get_goal_statistics()

    assert stats["total_goals"] == 2
    assert stats["active_goals"] == 2
    assert stats["average_progress"] == 0


def test_goal_progress():
    from src.goals.goal_manager import create_goal, update_goal

    goal_id = create_goal("Project Goal")
    update_goal(goal_id, progress=60)

    progress = get_goal_progress()

    assert len(progress) == 1
    assert progress[0]["progress"] == 60


def test_schedule_statistics():
    stats = get_schedule_statistics()

    assert stats["total_schedules"] == 0
    assert stats["scheduled_activities"] == 0
    assert stats["scheduled_hours"] == 0


def test_analytics_data():
    data = get_analytics_data(days=7)

    assert "task_statistics" in data
    assert "completion_trend" in data
    assert "priority_distribution" in data
    assert "status_distribution" in data
    assert "category_statistics" in data
    assert "goal_statistics" in data
    assert "goal_progress" in data
    assert "schedule_statistics" in data

    assert len(data["completion_trend"]) == 7
