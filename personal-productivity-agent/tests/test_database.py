import sqlite3
import pytest

import database.connection as db_connection

from database.init_db import initialize_database
from database.connection import check_database_connection
from database.operations import (
    execute_query,
    fetch_one,
    fetch_all,
    get_table_counts
)


def test_database_initialization(tmp_path, monkeypatch):

    test_database = tmp_path / "test_productivity.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        test_database
    )

    initialize_database()

    assert check_database_connection() is True


def test_database_tables(tmp_path, monkeypatch):

    test_database = tmp_path / "test_tables.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        test_database
    )

    initialize_database()

    counts = get_table_counts()

    expected_tables = [
        "categories",
        "tasks",
        "goals",
        "milestones",
        "schedules",
        "conversations",
        "messages",
        "settings"
    ]

    for table in expected_tables:

        assert table in counts
        assert counts[table] == 0


def test_task_insertion(tmp_path, monkeypatch):

    test_database = tmp_path / "test_tasks.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        test_database
    )

    initialize_database()

    execute_query(
        """
        INSERT INTO tasks (title, priority)
        VALUES (?, ?)
        """,
        ("Complete Agent 4", "High")
    )

    task = fetch_one(
        "SELECT * FROM tasks WHERE title = ?",
        ("Complete Agent 4",)
    )

    assert task is not None
    assert task["priority"] == "High"


def test_multiple_task_retrieval(tmp_path, monkeypatch):

    test_database = tmp_path / "test_retrieval.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        test_database
    )

    initialize_database()

    execute_query(
        "INSERT INTO tasks (title) VALUES (?)",
        ("Task One",)
    )

    execute_query(
        "INSERT INTO tasks (title) VALUES (?)",
        ("Task Two",)
    )

    tasks = fetch_all(
        "SELECT * FROM tasks ORDER BY id"
    )

    assert len(tasks) == 2
    assert tasks[0]["title"] == "Task One"
    assert tasks[1]["title"] == "Task Two"


def test_invalid_priority_rejected(tmp_path, monkeypatch):

    test_database = tmp_path / "test_validation.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        test_database
    )

    initialize_database()

    with pytest.raises(sqlite3.IntegrityError):

        execute_query(
            "INSERT INTO tasks (title, priority) VALUES (?, ?)",
            ("Invalid Task", "Urgent")
        )