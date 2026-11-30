
from datetime import date, timedelta

import pytest

from database.init_db import initialize_database
from src.goals.goal_manager import (
    create_goal,
    get_goal,
    get_goals,
    update_goal,
    delete_goal,
    create_milestone,
    get_milestones,
    update_milestone,
    delete_milestone,
    recalculate_goal_progress,
)


@pytest.fixture(autouse=True)
def setup_database(monkeypatch, tmp_path):
    database_path = tmp_path / "test_goals.db"

    monkeypatch.setattr(
        "config.settings.DATABASE_PATH",
        database_path,
    )
    monkeypatch.setattr(
        "database.connection.DATABASE_PATH",
        database_path,
    )

    initialize_database()


def future_date(days=10):
    return (date.today() + timedelta(days=days)).isoformat()


def test_create_goal():
    goal_id = create_goal(
        title="Learn Python",
        description="Master Python programming",
        target_date=future_date(),
    )

    goal = get_goal(goal_id)

    assert goal is not None
    assert goal["title"] == "Learn Python"
    assert goal["status"] == "Active"
    assert goal["progress"] == 0


def test_create_goal_without_description():
    goal_id = create_goal(
        title="Learn Networking",
        target_date=future_date(),
    )

    assert get_goal(goal_id)["title"] == "Learn Networking"


def test_create_goal_rejects_empty_title():
    with pytest.raises(ValueError):
        create_goal(title="   ")


def test_create_goal_rejects_invalid_progress():
    with pytest.raises(ValueError):
        create_goal(
            title="Invalid Goal",
            progress=150,
        )


def test_get_goals():
    create_goal("Goal One")
    create_goal("Goal Two")

    goals = get_goals()

    assert len(goals) == 2


def test_filter_goals_by_status():
    create_goal("Active Goal")

    completed_id = create_goal("Completed Goal")
    update_goal(completed_id, status="Completed")

    active_goals = get_goals(status="Active")

    assert len(active_goals) == 1
    assert active_goals[0]["title"] == "Active Goal"


def test_update_goal():
    goal_id = create_goal("Original Goal")

    update_goal(
        goal_id,
        title="Updated Goal",
        progress=40,
    )

    goal = get_goal(goal_id)

    assert goal["title"] == "Updated Goal"
    assert goal["progress"] == 40


def test_completed_goal_has_100_percent_progress():
    goal_id = create_goal("Completed Goal")

    update_goal(goal_id, status="Completed")

    assert get_goal(goal_id)["progress"] == 100


def test_delete_goal():
    goal_id = create_goal("Goal to Delete")

    assert delete_goal(goal_id) is True
    assert get_goal(goal_id) is None


def test_create_milestone():
    goal_id = create_goal("Career Goal")

    milestone_id = create_milestone(
        goal_id=goal_id,
        title="Complete Certification",
    )

    milestone = next(
        item for item in get_milestones(goal_id)
        if item["id"] == milestone_id
    )

    assert milestone["title"] == "Complete Certification"
    assert milestone["is_completed"] == 0


def test_milestone_completion_updates_progress():
    goal_id = create_goal("Learning Goal")

    milestone_id = create_milestone(
        goal_id=goal_id,
        title="Finish Course",
    )

    update_milestone(
        milestone_id,
        is_completed=True,
    )

    assert get_goal(goal_id)["progress"] == 100


def test_multiple_milestones_calculate_progress():
    goal_id = create_goal("Project Goal")

    first = create_milestone(goal_id, "Planning")
    create_milestone(goal_id, "Development")

    update_milestone(first, is_completed=True)

    assert get_goal(goal_id)["progress"] == 50


def test_deleting_milestone_recalculates_progress():
    goal_id = create_goal("Project Goal")

    first = create_milestone(goal_id, "Planning")
    create_milestone(goal_id, "Development")

    update_milestone(first, is_completed=True)
    delete_milestone(first)

    assert get_goal(goal_id)["progress"] == 0


def test_manual_progress_without_milestones_is_preserved():
    goal_id = create_goal("Personal Goal")

    update_goal(goal_id, progress=65)
    recalculate_goal_progress(goal_id)

    assert get_goal(goal_id)["progress"] == 65


def test_delete_goal_removes_milestones():
    goal_id = create_goal("Goal with Milestones")

    create_milestone(goal_id, "First Milestone")

    delete_goal(goal_id)

    assert get_milestones(goal_id) == []
