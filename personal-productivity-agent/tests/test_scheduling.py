
import pytest

from datetime import datetime, timedelta

from database.init_db import initialize_database
from src.scheduling.schedule_manager import (
    create_schedule,
    get_schedule,
    get_schedules,
    update_schedule,
    delete_schedule,
    detect_schedule_conflicts,
    validate_schedule,
)


@pytest.fixture(autouse=True)
def setup_database(monkeypatch, tmp_path):
    """Use a fresh isolated database for every test."""

    database_path = tmp_path / "test_scheduling.db"

    monkeypatch.setattr(
        "config.settings.DATABASE_PATH",
        database_path,
    )

    monkeypatch.setattr(
        "database.connection.DATABASE_PATH",
        database_path,
    )

    initialize_database()


def future_time(hours=1):
    return (
        datetime.now().replace(microsecond=0)
        + timedelta(hours=hours)
    ).isoformat()


def create_test_schedule(
    title="Test Activity",
    start=None,
    end=None,
):
    start = start or future_time(1)
    end = end or future_time(2)

    return create_schedule(
        title=title,
        start_time=start,
        end_time=end,
        description="Test description",
    )


def test_create_schedule():
    schedule_id = create_test_schedule()

    schedule = get_schedule(schedule_id)

    assert schedule is not None
    assert schedule["title"] == "Test Activity"
    assert schedule["status"] == "Scheduled"


def test_create_schedule_with_empty_title():
    with pytest.raises(ValueError):
        create_schedule(
            title=" ",
            start_time=future_time(1),
            end_time=future_time(2),
        )


def test_end_time_must_be_after_start_time():
    with pytest.raises(ValueError):
        create_schedule(
            title="Invalid Activity",
            start_time=future_time(2),
            end_time=future_time(1),
        )


def test_detect_schedule_conflict():
    create_test_schedule(
        start=future_time(1),
        end=future_time(3),
    )

    conflicts = detect_schedule_conflicts(
        future_time(2),
        future_time(4),
    )

    assert len(conflicts) == 1


def test_adjacent_schedules_do_not_conflict():
    create_test_schedule(
        start=future_time(1),
        end=future_time(2),
    )

    conflicts = detect_schedule_conflicts(
        future_time(2),
        future_time(3),
    )

    assert len(conflicts) == 0


def test_cancelled_schedules_do_not_conflict():
    create_schedule(
        title="Cancelled Activity",
        start_time=future_time(1),
        end_time=future_time(3),
        status="Cancelled",
    )

    conflicts = detect_schedule_conflicts(
        future_time(2),
        future_time(4),
    )

    assert len(conflicts) == 0


def test_get_schedules():
    create_test_schedule()

    schedules = get_schedules()

    assert len(schedules) == 1


def test_update_schedule():
    schedule_id = create_test_schedule()

    result = update_schedule(
        schedule_id,
        title="Updated Activity",
    )

    schedule = get_schedule(schedule_id)

    assert result is True
    assert schedule["title"] == "Updated Activity"


def test_update_schedule_status():
    schedule_id = create_test_schedule()

    update_schedule(
        schedule_id,
        status="Completed",
    )

    schedule = get_schedule(schedule_id)

    assert schedule["status"] == "Completed"


def test_update_schedule_detects_conflict():
    create_test_schedule(
        title="Existing Activity",
        start=future_time(1),
        end=future_time(3),
    )

    second_id = create_test_schedule(
        title="Second Activity",
        start=future_time(4),
        end=future_time(5),
    )

    with pytest.raises(ValueError):
        update_schedule(
            second_id,
            start_time=future_time(2),
            end_time=future_time(4),
        )


def test_delete_schedule():
    schedule_id = create_test_schedule()

    result = delete_schedule(schedule_id)

    assert result is True
    assert get_schedule(schedule_id) is None


def test_delete_nonexistent_schedule():
    assert delete_schedule(9999) is False


def test_invalid_schedule_status():
    with pytest.raises(ValueError):
        create_schedule(
            title="Invalid Status",
            start_time=future_time(1),
            end_time=future_time(2),
            status="Unknown",
        )


def test_validate_schedule():
    result = validate_schedule(
        title="Valid Activity",
        start_time=future_time(1),
        end_time=future_time(2),
    )

    assert result["title"] == "Valid Activity"
    assert result["status"] == "Scheduled"
