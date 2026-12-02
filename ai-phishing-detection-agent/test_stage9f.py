
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database.models import Base, Analysis, Finding, Indicator, Report
from database.repositories.analyses import (
    create_analysis,
    get_analysis,
    get_analysis_by_uuid,
    get_analysis_details,
    list_analyses,
    search_analyses,
    count_analyses,
    get_analysis_statistics,
    update_analysis_status,
)


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

Base.metadata.create_all(engine)


try:
    with Session(engine) as session:

        # Create test analyses.
        first = create_analysis(
            session, "email", "First suspicious email"
        )

        second = create_analysis(
            session, "url", "https://example.com/login"
        )

        third = create_analysis(
            session, "message", "Congratulations, claim your prize"
        )

        # Update analysis metadata.
        first.risk_score = 85
        first.classification = "High Risk"

        second.risk_score = 15
        second.classification = "Safe"

        third.risk_score = 45
        third.classification = "Suspicious"

        session.commit()

        # Status filtering.
        update_analysis_status(
            session, first.id, "completed"
        )

        update_analysis_status(
            session, second.id, "completed"
        )

        update_analysis_status(
            session, third.id, "failed"
        )

        assert get_analysis(session, first.id) is not None
        print("PASS: Retrieve analysis by ID")

        assert (
            get_analysis_by_uuid(session, first.analysis_uuid).id
            == first.id
        )
        print("PASS: Retrieve analysis by UUID")

        # Search.
        results = search_analyses(session, "suspicious")
        assert len(results) == 1
        assert results[0].classification == "Suspicious"
        print("PASS: Search analyses")
        # Type filtering.
        email_results = list_analyses(
            session, analysis_type="email"
        )
        assert len(email_results) == 1
        print("PASS: Filter by analysis type")

        # Status filtering.
        completed = list_analyses(
            session, status="completed"
        )
        assert len(completed) == 2
        print("PASS: Filter by status")

        # Classification filtering.
        high_risk = list_analyses(
            session, classification="High Risk"
        )
        assert len(high_risk) == 1
        print("PASS: Filter by classification")

        # Risk range filtering.
        risky = list_analyses(
            session,
            min_risk_score=40,
            max_risk_score=90,
        )
        assert len(risky) == 2
        print("PASS: Filter by risk score")

        # Pagination.
        page = list_analyses(session, limit=2, offset=0)
        assert len(page) == 2
        print("PASS: Analysis pagination")

        # Sorting.
        sorted_results = list_analyses(
            session, sort_by="risk_score", descending=True
        )
        assert sorted_results[0].risk_score == 85
        print("PASS: Analysis sorting")

        # Counts.
        assert count_analyses(session) == 3
        assert count_analyses(session, status="completed") == 2
        print("PASS: Analysis counts")

        # Complete detail retrieval.
        detail = get_analysis_details(session, first.id)

        assert detail is not None
        assert detail.events
        print("PASS: Analysis detail retrieval")

        # Statistics.
        stats = get_analysis_statistics(session)

        assert stats["total"] == 3
        assert stats["by_status"]["completed"] == 2
        assert stats["by_type"]["email"] == 1
        assert stats["average_risk_score"] == 48.33
        print("PASS: Analysis statistics")

        # Validation.
        try:
            list_analyses(session, sort_by="invalid")
            raise AssertionError("Invalid sort field accepted.")
        except ValueError:
            pass

        try:
            list_analyses(session, min_risk_score=110)
            raise AssertionError("Invalid risk score accepted.")
        except ValueError:
            pass

        print("PASS: Input validation")

    print("\nALL STAGE 9F TESTS PASSED.")

finally:
    engine.dispose()
