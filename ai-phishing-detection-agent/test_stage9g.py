
"""Stage 9G: Findings repository tests."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base, Analysis
from database.repositories.findings import (
    add_finding,
    get_finding,
    get_findings,
    search_findings,
    count_findings,
    get_finding_statistics,
    delete_finding,
)


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()


def create_test_analysis():
    analysis = Analysis(
        analysis_uuid="stage9g-test-analysis",
        analysis_type="email",
        status="completed",
        content_hash="stage9g-test-hash",
        classification="Suspicious",
        risk_score=65,
    )
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return analysis


analysis = create_test_analysis()

# 1. Add finding
finding = add_finding(
    session,
    analysis.id,
    "rule_engine",
    "suspicious.example.com",
    "Suspicious domain detected.",
    "high",
    0.95,
    {"source": "URL analysis"},
)

assert finding.id is not None
print("PASS: Add finding")

# 2. Retrieve by ID
retrieved = get_finding(session, finding.id)

assert retrieved is not None
assert retrieved.indicator == "suspicious.example.com"
print("PASS: Retrieve finding by ID")

# 3. Retrieve all findings
add_finding(
    session,
    analysis.id,
    "ml_engine",
    "urgent payment",
    "Possible phishing language.",
    "medium",
    0.80,
)

add_finding(
    session,
    analysis.id,
    "rule_engine",
    "malicious.example.org",
    "Known suspicious indicator.",
    "critical",
    0.99,
)

findings = get_findings(session, analysis.id)

assert len(findings) == 3
print("PASS: Retrieve findings by analysis")

# 4. Severity filter
high_findings = get_findings(
    session,
    analysis.id,
    severity="high",
)

assert len(high_findings) == 1
print("PASS: Filter findings by severity")

# 5. Engine filter
rule_findings = get_findings(
    session,
    analysis.id,
    engine="rule_engine",
)

assert len(rule_findings) == 2
print("PASS: Filter findings by engine")

# 6. Search findings
results = search_findings(
    session,
    "suspicious",
)

assert len(results) == 2
print("PASS: Search findings")

# 7. Pagination
first_page = get_findings(
    session,
    analysis.id,
    limit=2,
    offset=0,
)

assert len(first_page) == 2
print("PASS: Findings pagination")

# 8. Count findings
assert count_findings(session, analysis.id) == 3
assert count_findings(
    session,
    analysis.id,
    severity="critical",
) == 1

print("PASS: Count findings")

# 9. Statistics
stats = get_finding_statistics(
    session,
    analysis.id,
)

assert stats["total"] == 3
assert stats["by_severity"]["high"] == 1
assert stats["by_severity"]["medium"] == 1
assert stats["by_severity"]["critical"] == 1
assert stats["by_engine"]["rule_engine"] == 2

print("PASS: Finding statistics")

# 10. Evidence serialization
evidence_finding = add_finding(
    session,
    analysis.id,
    "rule_engine",
    "evidence-test",
    "Evidence serialization test.",
    "low",
    evidence={"key": "value"},
)

assert '"key": "value"' in evidence_finding.evidence
print("PASS: Evidence serialization")

# 11. Invalid severity
try:
    add_finding(
        session,
        analysis.id,
        "rule_engine",
        "test",
        "Invalid severity test.",
        "unknown",
    )
    raise AssertionError("Invalid severity was accepted.")
except ValueError:
    print("PASS: Reject invalid severity")

# 12. Invalid confidence
try:
    add_finding(
        session,
        analysis.id,
        "rule_engine",
        "test",
        "Invalid confidence test.",
        "low",
        1.5,
    )
    raise AssertionError("Invalid confidence was accepted.")
except ValueError:
    print("PASS: Reject invalid confidence")

# 13. Non-finite confidence
try:
    add_finding(
        session,
        analysis.id,
        "rule_engine",
        "test",
        "Non-finite confidence test.",
        "low",
        float("nan"),
    )
    raise AssertionError("NaN confidence was accepted.")
except ValueError:
    print("PASS: Reject non-finite confidence")

# 14. Delete finding
deleted_id = evidence_finding.id

assert delete_finding(session, deleted_id) is True
assert get_finding(session, deleted_id) is None
print("PASS: Delete finding")

# 15. Missing finding deletion
assert delete_finding(session, 999999) is False
print("PASS: Handle missing finding deletion")

session.close()

print("\nALL STAGE 9G TESTS PASSED.")
