
"""Stage 9H: Reports repository tests."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base, Analysis
from database.repositories.reports import (
    add_report,
    get_report,
    get_reports,
    get_all_reports,
    search_reports,
    count_reports,
    get_report_statistics,
    update_report_status,
    delete_report,
)


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()


def create_test_analysis(uuid, content_hash):
    analysis = Analysis(
        analysis_uuid=uuid,
        analysis_type="email",
        status="completed",
        content_hash=content_hash,
        classification="Suspicious",
        risk_score=65,
    )
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return analysis


analysis1 = create_test_analysis(
    "stage9h-analysis-1",
    "stage9h-hash-1",
)

analysis2 = create_test_analysis(
    "stage9h-analysis-2",
    "stage9h-hash-2",
)

# 1. Add PDF report
pdf_report = add_report(
    session,
    analysis1.id,
    "pdf",
    "reports/analysis_001.pdf",
)

assert pdf_report.id is not None
assert pdf_report.status == "generated"
print("PASS: Add PDF report")

# 2. Add JSON report
json_report = add_report(
    session,
    analysis1.id,
    "json",
    "reports/analysis_001.json",
)

assert json_report.report_type == "json"
print("PASS: Add JSON report")

# 3. Retrieve report by ID
retrieved = get_report(session, pdf_report.id)

assert retrieved is not None
assert retrieved.file_path == "reports/analysis_001.pdf"
print("PASS: Retrieve report by ID")

# 4. Retrieve reports by analysis
reports = get_reports(session, analysis1.id)

assert len(reports) == 2
print("PASS: Retrieve reports by analysis")

# 5. Filter by report type
pdf_reports = get_reports(
    session,
    analysis1.id,
    report_type="pdf",
)

assert len(pdf_reports) == 1
print("PASS: Filter reports by type")

# 6. Filter by status
generated_reports = get_reports(
    session,
    analysis1.id,
    status="generated",
)

assert len(generated_reports) == 2
print("PASS: Filter reports by status")

# 7. Retrieve reports globally
add_report(
    session,
    analysis2.id,
    "pdf",
    "reports/analysis_002.pdf",
)

all_reports = get_all_reports(session)

assert len(all_reports) == 3
print("PASS: Retrieve all reports")

# 8. Search reports
results = search_reports(
    session,
    "analysis_001",
)

assert len(results) == 2
print("PASS: Search reports")

# 9. Pagination
page = get_reports(
    session,
    analysis1.id,
    limit=1,
    offset=0,
)

assert len(page) == 1
print("PASS: Reports pagination")

# 10. Count reports
assert count_reports(session) == 3
assert count_reports(
    session,
    analysis1.id,
) == 2

assert count_reports(
    session,
    analysis1.id,
    report_type="pdf",
) == 1

print("PASS: Count reports")

# 11. Report statistics
stats = get_report_statistics(session)

assert stats["total"] == 3
assert stats["by_type"]["pdf"] == 2
assert stats["by_type"]["json"] == 1
assert stats["by_status"]["generated"] == 3

print("PASS: Report statistics")

# 12. Update report status
updated = update_report_status(
    session,
    pdf_report.id,
    "failed",
)

assert updated.status == "failed"
print("PASS: Update report status")

# 13. Search updated status
failed_reports = get_reports(
    session,
    analysis1.id,
    status="failed",
)

assert len(failed_reports) == 1
print("PASS: Filter updated report status")

# 14. Reject unsupported report type
try:
    add_report(
        session,
        analysis1.id,
        "html",
        "reports/test.html",
    )
    raise AssertionError("Unsupported report type was accepted.")
except ValueError:
    print("PASS: Reject unsupported report type")

# 15. Reject invalid status
try:
    update_report_status(
        session,
        pdf_report.id,
        "unknown",
    )
    raise AssertionError("Invalid status was accepted.")
except ValueError:
    print("PASS: Reject invalid report status")

# 16. Delete report record
deleted_id = json_report.id

assert delete_report(session, deleted_id) is True
assert get_report(session, deleted_id) is None
print("PASS: Delete report record")

# 17. Handle missing report
assert delete_report(session, 999999) is False
print("PASS: Handle missing report")

session.close()

print("\nALL STAGE 9H TESTS PASSED.")

