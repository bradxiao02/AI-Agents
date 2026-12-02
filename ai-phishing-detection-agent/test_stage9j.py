
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base, Analysis
from database.repositories.events import (
    add_event,
    get_event,
    get_events,
    search_events,
    count_events,
    get_event_statistics,
    delete_event,
)


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()


def create_analysis():
    analysis = Analysis(
        analysis_uuid="test-event-analysis",
        analysis_type="url",
        status="completed",
        classification="Suspicious",
        risk_score=45,
        content_hash="event-test-hash",
    )
    session.add(analysis)
    session.commit()
    return analysis


analysis = create_analysis()
analysis_id = analysis.id

# 1. Add events
event1 = add_event(
    session, analysis_id, "analysis_started",
    "URL analysis started", "orchestrator"
)
event2 = add_event(
    session, analysis_id, "rule_completed",
    "Suspicious URL rule detected", "rule_engine"
)
event3 = add_event(
    session, analysis_id, "analysis_completed",
    "Analysis completed successfully", "orchestrator"
)

assert event1.id is not None
assert event2.id is not None
assert event3.id is not None
print("PASS: Events created")

# 2. Retrieve event by ID
retrieved = get_event(session, event1.id)
assert retrieved is not None
assert retrieved.event_type == "analysis_started"
print("PASS: Retrieve event by ID")

# 3. Retrieve events by analysis
events = get_events(session, analysis_id)
assert len(events) == 3
print("PASS: Retrieve events by analysis")

# 4. Filter by event type
events = get_events(
    session, analysis_id, event_type="rule_completed"
)
assert len(events) == 1
print("PASS: Filter by event type")

# 5. Filter by component
events = get_events(
    session, analysis_id, component="orchestrator"
)
assert len(events) == 2
print("PASS: Filter by component")

# 6. Search event descriptions
events = get_events(
    session, analysis_id, search="Suspicious URL"
)
assert len(events) == 1
print("PASS: Search event descriptions")

# 7. Pagination
events = get_events(session, analysis_id, limit=2)
assert len(events) == 2

events = get_events(session, analysis_id, limit=2, offset=2)
assert len(events) == 1
print("PASS: Event pagination")

# 8. Sorting
events = get_events(
    session, analysis_id, sort_by="id", descending=True
)
assert events[0].id == event3.id
print("PASS: Event sorting")

# 9. Global search
events = search_events(session, "Analysis")
assert len(events) == 2
print("PASS: Global event search")

# 10. Search restricted to analysis
events = search_events(
    session, "Analysis", analysis_id=analysis_id
)
assert len(events) == 2
print("PASS: Search within analysis")

# 11. Count events
assert count_events(session) == 3
assert count_events(session, analysis_id=analysis_id) == 3
assert count_events(
    session, analysis_id=analysis_id,
    event_type="rule_completed"
) == 1
print("PASS: Event counts")

# 12. Component count
assert count_events(
    session, component="orchestrator"
) == 2
print("PASS: Component counts")

# 13. Statistics
stats = get_event_statistics(session, analysis_id)

assert stats["total"] == 3
assert stats["by_event_type"]["analysis_started"] == 1
assert stats["by_component"]["orchestrator"] == 2
print("PASS: Event statistics")

# 14. Invalid analysis ID
try:
    get_events(session, -1)
    raise AssertionError("Invalid analysis ID accepted")
except ValueError:
    pass
print("PASS: Invalid analysis ID rejected")

# 15. Invalid pagination
try:
    get_events(session, analysis_id, limit=-1)
    raise AssertionError("Invalid limit accepted")
except ValueError:
    pass
print("PASS: Invalid pagination rejected")

# 16. Invalid sort field
try:
    get_events(session, analysis_id, sort_by="event_description")
    raise AssertionError("Invalid sort field accepted")
except ValueError:
    pass
print("PASS: Invalid sort field rejected")

# 17. Invalid event creation
try:
    add_event(
        session, analysis_id, "", "Description", "component"
    )
    raise AssertionError("Invalid event type accepted")
except ValueError:
    pass
print("PASS: Invalid event data rejected")

# 18. Delete event
assert delete_event(session, event1.id) is True
assert get_event(session, event1.id) is None
print("PASS: Delete event")

# 19. Delete missing event
assert delete_event(session, 99999) is False
print("PASS: Missing event deletion handled")

# 20. Verify remaining records
assert count_events(session, analysis_id=analysis_id) == 2
print("PASS: Remaining event records verified")

session.close()

print("\nALL STAGE 9J TESTS PASSED.")
