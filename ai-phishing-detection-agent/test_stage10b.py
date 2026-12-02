
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from database.models import Base, Analysis, Finding, Indicator, AnalysisEvent
from application.orchestrator import AnalysisOrchestrator
from application.persistence import AnalysisPersistenceService


class FakeRules:
    def analyze_url(self, content):
        return {
            "status": "completed",
            "findings": [
                {
                    "engine": "rule_engine",
                    "indicator": "Suspicious URL",
                    "indicator_value": content,
                    "description": "Suspicious URL pattern detected.",
                    "severity": "high",
                    "confidence": 0.95,
                    "evidence": {"reason": "Test detection"},
                }
            ],
        }


class FakeML:
    def __call__(self, content, analysis_type):
        return {
            "status": "completed",
            "prediction": "phishing",
            "phishing_probability": 0.85,
        }


class FakeRisk:
    def assess(self, findings, ml_result, threat_intelligence):
        return {
            "risk_score": 85,
            "classification": "High Risk",
            "score_breakdown": {
                "rules": 35,
                "machine_learning": 34,
                "threat_intelligence": 0,
            },
            "limitations": [],
        }


class FakeAI:
    def __call__(self, payload):
        return {
            "status": "completed",
            "summary": "The URL contains suspicious characteristics.",
            "explanation": "Test explanation based on supplied evidence.",
        }


class FakeThreatIntel:
    enabled = False


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

orchestrator = AnalysisOrchestrator(
    rules=FakeRules(),
    ml_analyzer=FakeML(),
    risk_assessor=FakeRisk(),
    explanation_generator=FakeAI(),
    intelligence_manager=FakeThreatIntel(),
)

content = "https://suspicious.example.org/login?verify=1"

# Run the actual orchestrator.
analysis_result = orchestrator.analyze("url", content)

assert analysis_result["status"] == "completed"
assert analysis_result["risk_score"] == 85
assert analysis_result["classification"] == "High Risk"
assert len(analysis_result["findings"]) >= 1
print("PASS: Orchestrator completed analysis")

# Persist the orchestrator's actual result.
session = Session()

persistence = AnalysisPersistenceService()

saved = persistence.persist(
    session=session,
    analysis_type="url",
    submitted_content=content,
    analysis_result=analysis_result,
    generate_reports=False,
)

assert saved["success"] is True
print("PASS: Orchestrator result persisted")

analysis = session.get(Analysis, saved["analysis_id"])

assert analysis.status == "completed"
assert analysis.risk_score == 85
print("PASS: Correct analysis status and risk score")

findings = session.scalars(
    select(Finding).where(Finding.analysis_id == analysis.id)
).all()

assert len(findings) >= 1
print("PASS: Orchestrator findings saved")

indicators = session.scalars(
    select(Indicator).where(Indicator.analysis_id == analysis.id)
).all()

assert len(indicators) >= 1
print("PASS: Extracted indicators saved")

events = session.scalars(
    select(AnalysisEvent).where(
        AnalysisEvent.analysis_id == analysis.id
    )
).all()

assert len(events) >= 3
print("PASS: Persistence events saved")

session.close()
engine.dispose()

print("\nALL STAGE 10B TESTS PASSED.")

