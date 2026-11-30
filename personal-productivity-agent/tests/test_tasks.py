
import sqlite3
from datetime import date, timedelta

import pytest

import database.connection as db_connection

from database.init_db import initialize_database

from src.tasks.task_manager import (
    create_task,
    get_tasks,
    get_task,
    update_task,
    update_task_status,
    delete_task,
)


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    """Create an isolated database for each test."""

    test_db_path = tmp_path / "test_productivity.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        test_db_path,
    )

    initialize_database()

    return test_db_path


# ==========================================
# TASK CREATION TESTS
# ==========================================

def test_create_task(test_database):

    task_id = create_task(
        title="Complete cybersecurity assignment",
        description="Research network security.",
        priority="High",
        status="Pending",
    )

    task = get_task(task_id)

    assert task is not None
    assert task["title"] == "Complete cybersecurity assignment"
    assert task["priority"] == "High"
    assert task["status"] == "Pending"


def test_create_completed_task(test_database):

    task_id = create_task(
        title="Completed activity",
        status="Completed",
    )

    task = get_task(task_id)

    assert task["status"] == "Completed"
    assert task["completed_at"] is not None


def test_create_task_with_dates(test_database):

    start = date.today()
    due = start + timedelta(days=5)

    task_id = create_task(
        title="Project deadline",
        start_date=start,
        due_date=due,
        estimated_minutes=120,
    )

    task = get_task(task_id)

    assert task["start_date"] == start.isoformat()
    assert task["due_date"] == due.isoformat()
    assert task["estimated_minutes"] == 120


# ==========================================
# TASK RETRIEVAL TESTS
# ==========================================

def test_get_all_tasks(test_database):

    create_task(title="Task One")
    create_task(title="Task Two")
    create_task(title="Task Three")

    tasks = get_tasks()

    assert len(tasks) == 3


def test_search_tasks(test_database):

    create_task(
        title="Network Security",
        description="Configure a firewall.",
    )

    create_task(
        title="Database Design",
        description="Create database tables.",
    )

    results = get_tasks(search="Network")

    assert len(results) == 1
    assert results[0]["title"] == "Network Security"


def test_filter_tasks_by_priority(test_database):

    create_task(
        title="Urgent task",
        priority="Critical",
    )

    create_task(
        title="Normal task",
        priority="Low",
    )

    results = get_tasks(priority="Critical")

    assert len(results) == 1
    assert results[0]["priority"] == "Critical"


def test_filter_tasks_by_status(test_database):

    create_task(
        title="Pending task",
        status="Pending",
    )

    create_task(
        title="Completed task",
        status="Completed",
    )

    results = get_tasks(status="Completed")

    assert len(results) == 1
    assert results[0]["title"] == "Completed task"


# ==========================================
# TASK UPDATE TESTS
# ==========================================

def test_update_task(test_database):

    task_id = create_task(
        title="Original task",
        priority="Low",
    )

    update_task(
        task_id=task_id,
        title="Updated task",
        priority="High",
        status="In Progress",
    )

    task = get_task(task_id)

    assert task["title"] == "Updated task"
    assert task["priority"] == "High"
    assert task["status"] == "In Progress"


def test_update_task_status(test_database):

    task_id = create_task(
        title="Status test",
        status="Pending",
    )

    update_task_status(task_id, "Completed")

    task = get_task(task_id)

    assert task["status"] == "Completed"
    assert task["completed_at"] is not None


def test_reopen_completed_task(test_database):

    task_id = create_task(
        title="Reopen test",
        status="Completed",
    )

    update_task_status(task_id, "In Progress")

    task = get_task(task_id)

    assert task["status"] == "In Progress"
    assert task["completed_at"] is None


# ==========================================
# TASK DELETION TESTS
# ==========================================

def test_delete_task(test_database):

    task_id = create_task(
        title="Task to delete",
    )

    delete_task(task_id)

    assert get_task(task_id) is None


def test_delete_nonexistent_task(test_database):

    with pytest.raises(ValueError):
        delete_task(9999)


# ==========================================
# VALIDATION TESTS
# ==========================================

def test_reject_empty_task_title(test_database):

    with pytest.raises(ValueError):
        create_task(title="   ")


def test_reject_invalid_priority(test_database):

    with pytest.raises(ValueError):
        create_task(
            title="Invalid priority task",
            priority="Urgent",
        )


def test_reject_invalid_status(test_database):

    with pytest.raises(ValueError):
        create_task(
            title="Invalid status task",
            status="Started",
        )


def test_reject_due_date_before_start_date(test_database):

    with pytest.raises(ValueError):
        create_task(
            title="Invalid date task",
            start_date=date.today() + timedelta(days=5),
            due_date=date.today(),
        )


def test_reject_negative_estimated_time(test_database):

    with pytest.raises(ValueError):
        create_task(
            title="Invalid duration task",
            estimated_minutes=-30,
        )
