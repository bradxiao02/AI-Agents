
from unittest.mock import patch

import pytest

from src.ai.productivity_engine import (
    prioritize_tasks,
    generate_daily_plan,
    generate_weekly_plan,
    break_down_task,
    generate_productivity_insights,
    ask_productivity_question,
)


SAMPLE_TASKS = [
    {
        "id": 1,
        "title": "Complete AI project",
        "priority": "High",
        "status": "Pending",
        "due_date": "2026-11-28",
        "estimated_minutes": 180,
    },
    {
        "id": 2,
        "title": "Study network security",
        "priority": "Medium",
        "status": "In Progress",
        "due_date": "2026-11-30",
        "estimated_minutes": 120,
    },
]


@patch("src.ai.productivity_engine._ask_ai")
def test_prioritize_tasks(mock_ai):
    mock_ai.return_value = "AI task priorities"

    result = prioritize_tasks(SAMPLE_TASKS)

    assert result == "AI task priorities"
    mock_ai.assert_called_once()


@patch("src.ai.productivity_engine._ask_ai")
def test_generate_daily_plan(mock_ai):
    mock_ai.return_value = "Daily plan"

    result = generate_daily_plan(SAMPLE_TASKS)

    assert result == "Daily plan"
    mock_ai.assert_called_once()


def test_daily_plan_rejects_invalid_time():
    with pytest.raises(ValueError):
        generate_daily_plan(SAMPLE_TASKS, available_minutes=0)


@patch("src.ai.productivity_engine._ask_ai")
def test_generate_weekly_plan(mock_ai):
    mock_ai.return_value = "Weekly plan"

    result = generate_weekly_plan(SAMPLE_TASKS)

    assert result == "Weekly plan"


def test_weekly_plan_without_data():
    result = generate_weekly_plan([])

    assert "no tasks or goals" in result.lower()


@patch("src.ai.productivity_engine._ask_ai")
def test_break_down_task(mock_ai):
    mock_ai.return_value = "Task breakdown"

    result = break_down_task("Build productivity application")

    assert result == "Task breakdown"


def test_breakdown_rejects_empty_title():
    with pytest.raises(ValueError):
        break_down_task("")


@patch("src.ai.productivity_engine._ask_ai")
def test_generate_insights(mock_ai):
    mock_ai.return_value = "Productivity insights"

    result = generate_productivity_insights(SAMPLE_TASKS)

    assert result == "Productivity insights"


@patch("src.ai.productivity_engine._ask_ai")
def test_ask_productivity_question(mock_ai):
    mock_ai.return_value = "You have two active tasks."

    result = ask_productivity_question(
        "How many tasks do I have?",
        tasks=SAMPLE_TASKS,
    )

    assert result == "You have two active tasks."


def test_question_rejects_empty_input():
    with pytest.raises(ValueError):
        ask_productivity_question("   ")
