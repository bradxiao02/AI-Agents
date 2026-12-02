
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from database.models import (
    Base,
    Analysis,
    Finding,
    Indicator,
    AnalysisEvent,
    Report,
)
from application.persistence import AnalysisPersistenceService


class FakeReportGenerator:
    """Generate temporary report files for persistence testing."""

    def generate_all(self, result):
        reports = []

        for report_type in ("json", "pdf"):
            with tempfile.NamedTemporaryFile(
                suffix=f".{report_type}",
                delete=False,
            ) as file:
                file.write(b"PhishShield AI test report")
                reports.append({
                    "report_type": report_type,
                    "file_path": file.name,
                    "status": "generated",
                })

        return {"reports": reports}


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()

service = AnalysisPersistenceService(
    report_generator=FakeReportGenerator()
)

submitted_content = (
    "Please verify your account at "
    "https://suspicious.example.org/login?verify=1 "
    "or contact security@example.com"
)

analysis_result = {
    "status": "partial",
    "risk_score": 85,
    "classification": "High Risk",
    "findings": [
        {
            "engine": "rule_engine",
            "indicator": "Suspicious URL",
            "indicator_value": "https://suspicious.example.org/login?verify=1",
            "description": "Suspicious account verification URL.",
            "severity": "high",
            "confidence": 0.95,
            "evidence": {"reason": "Suspicious URL pattern"},
        }
    ],
    "threat_intelligence": [],
}

result = service.persist(
    session=session,
    analysis_type="url",
    submitted_content=submitted_content,
    analysis_result=analysis_result,
    generate_reports=True,
)

assert result["success"] is True
print("PASS: Analysis persisted")

analysis = session.get(Analysis, result["analysis_id"])

assert analysis is not None
assert analysis.status == "partial"
assert analysis.risk_score == 85
print("PASS: Partial status and risk score persisted")

findings = session.scalars(
    select(Finding).where(Finding.analysis_id == analysis.id)
).all()

assert len(findings) >= 1
print("PASS: Findings persisted")

indicators = session.scalars(
    select(Indicator).where(Indicator.analysis_id == analysis.id)
).all()

assert len(indicators) >= 1
print("PASS: Indicators persisted")

events = session.scalars(
    select(AnalysisEvent).where(
        AnalysisEvent.analysis_id == analysis.id
    )
).all()

assert len(events) >= 3
print("PASS: Analysis events persisted")

reports = session.scalars(
    select(Report).where(Report.analysis_id == analysis.id)
).all()

assert len(reports) == 2
assert {report.report_type for report in reports} == {"json", "pdf"}
print("PASS: JSON and PDF report records persisted")

for report in result["reports"]:
    Path(report["file_path"]).unlink(missing_ok=True)

session.close()
engine.dispose()

print("\nALL STAGE 10A TESTS PASSED.")
