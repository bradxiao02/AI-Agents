
from datetime import date, datetime, timedelta

import pytest

from database.init_db import initialize_database

from src.utils.reminder_manager import (
    get_task_reminders,
    get_schedule_reminders,
    get_reminders,
    get_reminder_summary,
)


@pytest.fixture(autouse=True)
def setup_database(monkeypatch, tmp_path):
    database_path = tmp_path / "test_reminders.db"

    monkeypatch.setattr(
        "config.settings.DATABASE_PATH",
        database_path,
    )
    monkeypatch.setattr(
        "database.connection.DATABASE_PATH",
        database_path,
    )

    initialize_database()


def test_empty_reminders():
    assert get_reminders() == []


def test_overdue_task_reminder():
    from src.tasks.task_manager import create_task

    yesterday = (date.today() - timedelta(days=1)).isoformat()

    create_task(
        title="Overdue Task",
        due_date=yesterday,
    )

    reminders = get_task_reminders()

    assert len(reminders) == 1
    assert reminders[0]["type"] == "overdue"
    assert reminders[0]["title"] == "Overdue Task"


def test_due_today_reminder():
    from src.tasks.task_manager import create_task

    create_task(
        title="Today's Task",
        due_date=date.today().isoformat(),
    )

    reminders = get_task_reminders()

    assert len(reminders) == 1
    assert reminders[0]["type"] == "due_today"


def test_upcoming_deadline_reminder():
    from src.tasks.task_manager import create_task

    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    create_task(
        title="Upcoming Task",
        due_date=tomorrow,
    )

    reminders = get_task_reminders()

    assert len(reminders) == 1
    assert reminders[0]["type"] == "upcoming_deadline"


def test_completed_tasks_are_excluded():
    from src.tasks.task_manager import create_task, update_task

    task_id = create_task(
        title="Completed Task",
        due_date=date.today().isoformat(),
    )

    update_task(
        task_id,
        title="Completed Task",
        status="Completed",
    )

    assert get_task_reminders() == []


def test_cancelled_tasks_are_excluded():
    from src.tasks.task_manager import create_task, update_task

    task_id = create_task(
        title="Cancelled Task",
        due_date=date.today().isoformat(),
    )

    update_task(
        task_id,
        title="Cancelled Task",
        status="Cancelled",
    )

    assert get_task_reminders() == []


def test_task_reminders_reject_invalid_days():
    with pytest.raises(ValueError):
        get_task_reminders(days_ahead=0)


def test_schedule_reminders():
    from src.scheduling.schedule_manager import create_schedule

    start = datetime.now() + timedelta(hours=2)
    end = start + timedelta(hours=1)

    create_schedule(
        title="Upcoming Meeting",
        start_time=start.isoformat(timespec="seconds"),
        end_time=end.isoformat(timespec="seconds"),
    )

    reminders = get_schedule_reminders()

    assert len(reminders) == 1
    assert reminders[0]["type"] == "upcoming_activity"


def test_reminder_summary():
    from src.tasks.task_manager import create_task

    create_task(
        title="Overdue Task",
        due_date=(date.today() - timedelta(days=1)).isoformat(),
    )

    create_task(
        title="Today's Task",
        due_date=date.today().isoformat(),
    )

    summary = get_reminder_summary()

    assert summary["total"] == 2
    assert summary["overdue"] == 1
    assert summary["due_today"] == 1


def test_reminders_are_prioritized():
    from src.tasks.task_manager import create_task

    create_task(
        title="Upcoming Task",
        due_date=(date.today() + timedelta(days=2)).isoformat(),
    )

    create_task(
        title="Overdue Task",
        due_date=(date.today() - timedelta(days=1)).isoformat(),
    )

    reminders = get_reminders()

    assert reminders[0]["type"] == "overdue"
    assert reminders[1]["type"] == "upcoming_deadline"


def test_schedule_reminders_reject_invalid_hours():
    with pytest.raises(ValueError):
        get_schedule_reminders(hours_ahead=0)
