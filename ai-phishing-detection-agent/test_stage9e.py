
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database.models import Base, Analysis
from database.repositories.indicators import (
    add_indicator,
    search_indicators,
    get_ioc_history,
    get_unique_iocs,
    count_indicators,
    count_unique_iocs,
)


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

Base.metadata.create_all(engine)


def create_analysis(session, content_hash):
    analysis = Analysis(
        analysis_type="message",
        content_hash=content_hash,
    )
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return analysis


try:
    with Session(engine) as session:
        first = create_analysis(session, "a" * 64)
        second = create_analysis(session, "b" * 64)
        third = create_analysis(session, "c" * 64)

        # Search and history fixtures.
        add_indicator(
            session, first.id, "domain",
            "Example.com", "message",
            "example.com", False,
        )

        add_indicator(
            session, second.id, "domain",
            "example.com", "email",
            "example.com", True,
        )

        add_indicator(
            session, third.id, "url",
            "https://example.org/login", "message",
            "https://example.org/login", True,
        )

        add_indicator(
            session, first.id, "ip",
            "8.8.8.8", "message",
            "8.8.8.8", False,
        )

        # Search.
        results = search_indicators(session, "example")
        assert len(results) == 3
        print("PASS: IOC search")

        # Type filtering.
        domains = search_indicators(
            session, "example", indicator_type="domain"
        )
        assert len(domains) == 2
        print("PASS: IOC type filtering")

        # Suspicious filtering.
        suspicious = search_indicators(
            session, "example", is_suspicious=True
        )
        assert len(suspicious) == 2
        print("PASS: Suspicious IOC filtering")

        # Occurrence history.
        history = get_ioc_history(
            session, "domain", "example.com"
        )
        assert len(history) == 2
        assert {item.analysis_id for item in history} == {
            first.id, second.id
        }
        print("PASS: IOC occurrence history")

        # Deduplicated IOC library.
        unique = get_unique_iocs(session)
        assert len(unique) == 3

        domain = next(
            item for item in unique
            if item.indicator_type == "domain"
        )
        assert domain.is_suspicious is True
        print("PASS: Global IOC deduplication")

        # Pagination.
        page = get_unique_iocs(session, limit=2, offset=0)
        assert len(page) == 2
        print("PASS: IOC pagination")

        # Counts.
        assert count_indicators(session) == 4
        assert count_unique_iocs(session) == 3
        print("PASS: IOC statistics")

        # Sorting validation.
        try:
            search_indicators(
                session, "example", sort_by="invalid_field"
            )
            raise AssertionError("Invalid sort field was accepted.")
        except ValueError:
            print("PASS: Sorting validation")

    print("\nALL STAGE 9E TESTS PASSED.")

finally:
    engine.dispose()
