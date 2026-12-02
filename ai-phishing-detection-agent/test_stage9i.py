
"""Stage 9I: Threat Intelligence repository tests."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base, ThreatIntelligence
from database.repositories.threat_intelligence import (
    add_or_update_threat_intelligence,
    get_threat_intelligence,
    get_threat_intelligence_by_indicator,
    list_threat_intelligence,
    search_threat_intelligence,
    count_threat_intelligence,
    get_threat_intelligence_statistics,
    delete_threat_intelligence,
    cleanup_expired_threat_intelligence,
)


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()

# 1. Add URL intelligence
record = add_or_update_threat_intelligence(
    session,
    "url",
    "https://suspicious.example.com/login",
    "URLhaus",
    reputation="malicious",
    confidence=0.98,
    raw_response={"threat": "phishing"},
    expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
)

assert record.id is not None
assert record.provider == "URLhaus"
print("PASS: Add threat intelligence")

# 2. Retrieve by ID
retrieved = get_threat_intelligence(session, record.id)

assert retrieved is not None
assert retrieved.indicator_value == record.indicator_value
print("PASS: Retrieve intelligence by ID")

# 3. Retrieve by indicator
results = get_threat_intelligence_by_indicator(
    session,
    "url",
    "https://suspicious.example.com/login",
)

assert len(results) == 1
print("PASS: Retrieve intelligence by indicator")

# 4. Add another provider result for the same indicator
vt_record = add_or_update_threat_intelligence(
    session,
    "url",
    "https://suspicious.example.com/login",
    "VirusTotal",
    reputation="malicious",
    confidence=0.95,
    raw_response={"detections": 8},
)

assert vt_record.id != record.id
print("PASS: Store multiple provider results")

# 5. Upsert existing provider result
original_id = record.id

updated = add_or_update_threat_intelligence(
    session,
    "url",
    "https://suspicious.example.com/login",
    "URLhaus",
    reputation="suspicious",
    confidence=0.75,
    raw_response={"updated": True},
)

assert updated.id == original_id
assert updated.reputation == "suspicious"
assert updated.confidence == 0.75
print("PASS: Update existing provider result")

# 6. Filter by provider
urlhaus_results = get_threat_intelligence_by_indicator(
    session,
    "url",
    "https://suspicious.example.com/login",
    provider="URLhaus",
)

assert len(urlhaus_results) == 1
print("PASS: Filter by provider")

# 7. Filter by indicator type
add_or_update_threat_intelligence(
    session,
    "domain",
    "malicious.example.org",
    "URLhaus",
    reputation="malicious",
    confidence=0.90,
)

domain_results = list_threat_intelligence(
    session,
    indicator_type="domain",
)

assert len(domain_results) == 1
print("PASS: Filter by indicator type")

# 8. Filter by reputation
malicious_results = list_threat_intelligence(
    session,
    reputation="malicious",
)

assert len(malicious_results) == 2
print("PASS: Filter by reputation")

# 9. Search intelligence
search_results = search_threat_intelligence(
    session,
    "suspicious.example.com",
)

assert len(search_results) == 2
print("PASS: Search threat intelligence")

# 10. Pagination
page = list_threat_intelligence(
    session,
    limit=1,
    offset=0,
)

assert len(page) == 1
print("PASS: Threat intelligence pagination")

# 11. Count records
assert count_threat_intelligence(session) == 3
assert count_threat_intelligence(
    session,
    provider="URLhaus",
) == 2

print("PASS: Count threat intelligence")

# 12. Statistics
stats = get_threat_intelligence_statistics(session)

assert stats["total"] == 3
assert stats["by_provider"]["URLhaus"] == 2
assert stats["by_provider"]["VirusTotal"] == 1
assert stats["by_indicator_type"]["url"] == 2
assert stats["by_indicator_type"]["domain"] == 1

print("PASS: Threat intelligence statistics")

# 13. Exclude expired records
expired = ThreatIntelligence(
    indicator_type="domain",
    indicator_value="expired.example.com",
    provider="TestProvider",
    reputation="malicious",
    confidence=0.99,
    checked_at=datetime.now(timezone.utc) - timedelta(days=2),
    expires_at=datetime.now(timezone.utc) - timedelta(days=1),
)

session.add(expired)
session.commit()

active_records = list_threat_intelligence(
    session,
    include_expired=False,
)

assert len(active_records) == 3
print("PASS: Exclude expired records")

# 14. Retrieve expired records when requested
expired_results = get_threat_intelligence_by_indicator(
    session,
    "domain",
    "expired.example.com",
    include_expired=True,
)

assert len(expired_results) == 1
print("PASS: Retrieve expired records")

# 15. Cleanup expired records
deleted_count = cleanup_expired_threat_intelligence(session)

assert deleted_count == 1
assert get_threat_intelligence(
    session,
    expired.id,
) is None

print("PASS: Cleanup expired records")

# 16. Reject invalid indicator type
try:
    add_or_update_threat_intelligence(
        session,
        "unknown",
        "example.com",
        "TestProvider",
    )
    raise AssertionError("Invalid indicator type was accepted.")
except ValueError:
    print("PASS: Reject invalid indicator type")

# 17. Reject invalid confidence
try:
    add_or_update_threat_intelligence(
        session,
        "domain",
        "example.com",
        "TestProvider",
        confidence=1.5,
    )
    raise AssertionError("Invalid confidence was accepted.")
except ValueError:
    print("PASS: Reject invalid confidence")

# 18. Reject non-finite confidence
try:
    add_or_update_threat_intelligence(
        session,
        "domain",
        "example.com",
        "TestProvider",
        confidence=float("nan"),
    )
    raise AssertionError("NaN confidence was accepted.")
except ValueError:
    print("PASS: Reject non-finite confidence")

# 19. Delete record
assert delete_threat_intelligence(session, vt_record.id) is True
assert get_threat_intelligence(session, vt_record.id) is None

print("PASS: Delete threat intelligence record")

# 20. Handle missing record
assert delete_threat_intelligence(session, 999999) is False

print("PASS: Handle missing record")

session.close()

print("\nALL STAGE 9I TESTS PASSED.")
