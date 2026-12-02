
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from database.models import Base, Analysis
from application.orchestrator import AnalysisOrchestrator
from application.persistence import AnalysisPersistenceService


class FakeRules:
    def analyze_url(self, content):
        return {
            "status": "completed",
            "findings": [],
        }


class UnavailableML:
    def __call__(self, content, analysis_type):
        return {
            "status": "unavailable",
            "prediction": None,
            "phishing_probability": None,
            "error": "Model not trained.",
        }


class FakeRisk:
    def assess(self, findings, ml_result, threat_intelligence):
        return {
            "risk_score": 0,
            "classification": "Safe",
            "score_breakdown": {
                "rules": 0,
                "machine_learning": 0,
                "threat_intelligence": 0,
            },
            "limitations": ["ML unavailable."],
        }


class FailedAI:
    def __call__(self, payload):
        return {
            "status": "failed",
            "summary": "Explanation unavailable.",
        }


class FakeThreatIntel:
    enabled = False


engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

orchestrator = AnalysisOrchestrator(
    rules=FakeRules(),
    ml_analyzer=UnavailableML(),
    risk_assessor=FakeRisk(),
    explanation_generator=FailedAI(),
    intelligence_manager=FakeThreatIntel(),
)

content = "https://example.com/login"

result = orchestrator.analyze("url", content)

assert result["status"] == "partial"
print("PASS: ML unavailable produces partial status")

assert result["engine_status"]["machine_learning"]["available"] is False
print("PASS: ML availability correctly reported")

assert result["engine_status"]["ai_explanation"]["available"] is False
print("PASS: AI failure correctly reported")

session = Session()

saved = AnalysisPersistenceService().persist(
    session=session,
    analysis_type="url",
    submitted_content=content,
    analysis_result=result,
    generate_reports=False,
)

analysis = session.get(Analysis, saved["analysis_id"])

assert analysis.status == "partial"
print("PASS: Partial status preserved in database")

assert saved["risk_score"] == 0
print("PASS: Risk score preserved")

session.close()
engine.dispose()

print("\nALL STAGE 10C TESTS PASSED.")
