
from src.ai.context_builder import get_productivity_context


def test_productivity_context_structure():
    context = get_productivity_context()

    assert "tasks" in context
    assert "goals" in context
    assert "summary" in context


def test_productivity_context_summary():
    context = get_productivity_context()

    summary = context["summary"]

    assert summary["total_tasks"] == len(context["tasks"])
    assert summary["total_goals"] == len(context["goals"])


def test_productivity_context_task_status_counts():
    context = get_productivity_context()

    tasks = context["tasks"]
    summary = context["summary"]

    completed = sum(
        task["status"] == "Completed" for task in tasks
    )

    pending = sum(
        task["status"] == "Pending" for task in tasks
    )

    in_progress = sum(
        task["status"] == "In Progress" for task in tasks
    )

    assert summary["completed_tasks"] == completed
    assert summary["pending_tasks"] == pending
    assert summary["in_progress_tasks"] == in_progress
