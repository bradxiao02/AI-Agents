
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database.models import Base, Analysis, Indicator
from database.repositories.indicators import (
    add_indicator,
    get_indicators,
    get_all_indicators,
    get_unique_iocs,
)

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

try:
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        analysis1 = Analysis(
            analysis_type="message",
            submitted_content="First test",
            content_hash="a" * 64,
        )

        analysis2 = Analysis(
            analysis_type="email",
            submitted_content="Second test",
            content_hash="b" * 64,
        )

        session.add_all([analysis1, analysis2])
        session.commit()

        first = add_indicator(
            session,
            analysis1.id,
            "domain",
            "example.com",
            "submitted_content",
            "example.com",
        )

        duplicate = add_indicator(
            session,
            analysis1.id,
            "domain",
            "example.com",
            "findings",
            "example.com",
            True,
        )

        assert first.id == duplicate.id
        assert duplicate.is_suspicious
        print("PASS: Duplicate IOC handling")

        add_indicator(
            session,
            analysis2.id,
            "domain",
            "example.com",
            "submitted_content",
            "example.com",
        )

        add_indicator(
            session,
            analysis1.id,
            "url",
            "https://example.com/login",
            "submitted_content",
            "https://example.com/login",
            True,
        )

        analysis1_iocs = get_indicators(session, analysis1.id)
        assert len(analysis1_iocs) == 2
        print("PASS: Retrieve IOCs by analysis")

        domain_iocs = get_indicators(
            session,
            analysis1.id,
            indicator_type="domain",
        )
        assert len(domain_iocs) == 1
        print("PASS: Filter by indicator type")

        suspicious_iocs = get_indicators(
            session,
            analysis1.id,
            is_suspicious=True,
        )
        assert len(suspicious_iocs) == 2
        print("PASS: Filter suspicious indicators")

        all_iocs = get_all_indicators(session)
        assert len(all_iocs) == 3
        print("PASS: Retrieve IOCs across analyses")

        unique_iocs = get_unique_iocs(session)
        assert len(unique_iocs) == 2
        print("PASS: Global IOC deduplication view")

        example_records = [
            item for item in all_iocs
            if item.normalized_value == "example.com"
        ]
        assert len(example_records) == 2
        assert len({item.analysis_id for item in example_records}) == 2
        print("PASS: IOC history preserved across analyses")

        suspicious_domains = get_unique_iocs(
            session,
            indicator_type="domain",
            is_suspicious=True,
        )
        assert len(suspicious_domains) == 1
        print("PASS: Filtered unique IOC library")

    print("\nALL STAGE 9D TESTS PASSED.")

finally:
    engine.dispose()
