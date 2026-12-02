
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
from application.persistence import (
    AnalysisPersistenceService,
    PersistenceError,
)


class BrokenReportGenerator:
    def __init__(self):
        self.paths = []

    def generate_all(self, result):
        for _ in range(2):
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".tmp",
            ) as file:
                file.write(b"Temporary report")
                self.paths.append(file.name)

        return {
            "reports": [
                {
                    "report_type": "json",
                    "file_path": self.paths[0],
                    "status": "generated",
                },
                {
                    "report_type": "invalid_type",
                    "file_path": self.paths[1],
                    "status": "generated",
                },
            ]
        }


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

generator = BrokenReportGenerator()
service = AnalysisPersistenceService(generator)

result = {
    "status": "completed",
    "risk_score": 80,
    "classification": "High Risk",
    "findings": [
        {
            "engine": "rule_engine",
            "indicator": "Suspicious URL",
            "indicator_value": "https://bad.example.org/login",
            "description": "Test finding",
            "severity": "high",
            "confidence": 0.9,
        }
    ],
    "threat_intelligence": [],
}

try:
    service.persist(
        session=session,
        analysis_type="url",
        submitted_content="https://bad.example.org/login",
        analysis_result=result,
        generate_reports=True,
    )
    raise AssertionError("Expected PersistenceError.")

except PersistenceError:
    print("PASS: Invalid report output rejected")

analyses = session.scalars(select(Analysis)).all()

assert len(analyses) == 1
analysis = analyses[0]

assert analysis.status == "failed"
print("PASS: Failed analysis status recorded")

assert session.scalars(
    select(Finding).where(Finding.analysis_id == analysis.id)
).all() == []
print("PASS: Findings transaction rolled back")

assert session.scalars(
    select(Indicator).where(Indicator.analysis_id == analysis.id)
).all() == []
print("PASS: Indicators transaction rolled back")

assert session.scalars(
    select(Report).where(Report.analysis_id == analysis.id)
).all() == []
print("PASS: Invalid report records rolled back")

events = session.scalars(
    select(AnalysisEvent).where(
        AnalysisEvent.analysis_id == analysis.id
    )
).all()

assert any(event.event_type == "persistence_failed" for event in events)
print("PASS: Persistence failure event recorded")

assert all(not Path(path).exists() for path in generator.paths)
print("PASS: Generated temporary files cleaned up")

session.close()
engine.dispose()

print("\nALL STAGE 10D TESTS PASSED.")
