
"""Database persistence service for PhishShield AI."""

import ipaddress
import json
import logging
import math

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from database.models import (
    Analysis,
    AnalysisEvent,
    Finding,
    Indicator,
    Report,
)

from database.repositories.analyses import create_analysis
from application.indicator_extractor import extract_indicators
from reports import ReportGenerator


logger = logging.getLogger(__name__)


class PersistenceError(Exception):
    """Raised when analysis persistence fails."""


def to_dict(value):
    """Convert supported analysis results into dictionaries."""

    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")

    if not isinstance(value, dict):
        raise ValueError(
            "Analysis result must be a dictionary or Pydantic model."
        )

    return value


def serialize_evidence(value) -> str | None:
    """Serialize evidence safely for database storage."""

    if value is None:
        return None

    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            default=str,
        )
    except (TypeError, ValueError):
        return json.dumps(
            {"serialization_error": "Evidence could not be serialized."}
        )


def detect_indicator_type(value: str) -> str | None:
    """Identify supported IOC types without network requests."""

    if not isinstance(value, str):
        return None

    value = value.strip()

    if not value or len(value) > 4096:
        return None

    try:
        ipaddress.ip_address(value)
        return "ip"
    except ValueError:
        pass

    if value.lower().startswith(("http://", "https://")):
        try:
            parsed = urlsplit(value)

            if parsed.hostname:
                return "url"

        except ValueError:
            return None

        return None

    if "@" in value:
        return "email"

    try:
        parsed = urlsplit("//" + value)
        hostname = parsed.hostname

        if hostname and "." in hostname:
            return "domain"

    except ValueError:
        pass

    return None


class AnalysisPersistenceService:
    """Persist analysis results, findings, indicators and reports."""

    def __init__(self, report_generator=None):

        self.report_generator = (
            report_generator
            if report_generator is not None
            else ReportGenerator()
        )

    def persist(
        self,
        session: Session,
        analysis_type: str,
        submitted_content: str,
        analysis_result,
        generate_reports: bool = True,
    ) -> dict:
        """Persist an analysis and optionally generate reports."""

        result = to_dict(analysis_result)

        if analysis_type not in {"email", "url", "message"}:
            raise ValueError("Unsupported analysis type.")

        if (
            not isinstance(submitted_content, str)
            or not submitted_content.strip()
        ):
            raise ValueError("Submitted content cannot be empty.")

        if not isinstance(generate_reports, bool):
            raise ValueError("generate_reports must be a boolean.")

        result_status = result.get("status", "completed")

        if result_status not in {"completed", "partial", "failed"}:
            raise ValueError("Invalid analysis result status.")

        findings = result.get("findings", [])

        if not isinstance(findings, list):
            raise ValueError("Analysis findings must be a list.")

        analysis = None
        generated_reports = []

        try:
            # 1. Create the parent analysis record.
            analysis = create_analysis(
                session=session,
                analysis_type=analysis_type,
                submitted_content=submitted_content,
            )

            # 2. Persist the assessment.
            risk_score = result.get("risk_score")

            if risk_score is not None:

                if isinstance(risk_score, bool):
                    raise ValueError("Invalid risk score.")

                risk_score = float(risk_score)

                if (
                    not math.isfinite(risk_score)
                    or not 0 <= risk_score <= 100
                ):
                    raise ValueError(
                        "Risk score must be between 0 and 100."
                    )

                analysis.risk_score = int(round(risk_score))

            elif result_status != "failed":
                raise ValueError(
                    "A completed or partial analysis requires a risk score."
                )

            analysis.classification = str(
                result.get("classification") or "Unknown"
            )[:30]

            analysis.status = result_status

            analysis.completed_at = datetime.now(timezone.utc)

            # 3. Persist detection findings.
            findings_saved = 0

            for item in findings:

                if not isinstance(item, dict):
                    continue

                severity = str(
                    item.get("severity", "low")
                ).lower()

                if severity == "info":
                    severity = "low"

                if severity not in {
                    "low",
                    "medium",
                    "high",
                    "critical",
                }:
                    severity = "low"

                confidence = item.get("confidence")

                if confidence is not None:

                    try:
                        if isinstance(confidence, bool):
                            raise ValueError()

                        confidence = float(confidence)

                        if (
                            not math.isfinite(confidence)
                            or not 0 <= confidence <= 1
                        ):
                            confidence = None

                    except (TypeError, ValueError):
                        confidence = None

                session.add(
                    Finding(
                        analysis_id=analysis.id,
                        engine=str(
                            item.get("engine", "unknown")
                        )[:30],
                        indicator=str(
                            item.get("indicator", "unknown")
                        )[:100],
                        description=str(
                            item.get("description", "")
                        )[:10000],
                        severity=severity,
                        confidence=confidence,
                        evidence=serialize_evidence(
                            item.get("evidence")
                        ),
                    )
                )

                findings_saved += 1

            # 4. Collect indicators from submitted content,
            # detection findings and threat intelligence.
            indicator_candidates = []

            # 4A. Extract indicators from submitted content.
            extracted_indicators = extract_indicators(
                submitted_content,
                analysis_type,
            )

            for item in extracted_indicators:

                if not isinstance(item, dict):
                    continue

                value = item.get("indicator_value")
                normalized = item.get("normalized_value")
                indicator_type = item.get("indicator_type")

                if not isinstance(value, str) or not value.strip():
                    continue

                if (
                    not isinstance(normalized, str)
                    or not normalized.strip()
                ):
                    continue

                indicator_candidates.append({
                    "value": value,
                    "normalized": normalized,
                    "indicator_type": indicator_type,
                    "source": str(
                        item.get("source", "content_extraction")
                    ),
                    "suspicious": bool(
                        item.get("is_suspicious", False)
                    ),
                })

            # 4B. Collect indicators identified by findings.
            for item in findings:

                if not isinstance(item, dict):
                    continue

                value = item.get("indicator_value")

                if isinstance(value, str) and value.strip():

                    indicator_candidates.append({
                        "value": value,
                        "source": str(
                            item.get("engine", "detection")
                        ),
                        "suspicious": True,
                        "normalized": item.get("normalized_value"),
                    })

            # 4C. Collect threat intelligence indicators.
            intelligence = result.get("threat_intelligence") or []

            if isinstance(intelligence, dict):
                intel_results = intelligence.get("results", [])

            elif isinstance(intelligence, list):
                intel_results = intelligence

            else:
                intel_results = []

            if not isinstance(intel_results, list):
                intel_results = []

            for item in intel_results:

                if not isinstance(item, dict):
                    continue

                value = item.get("indicator_value")

                if not isinstance(value, str) or not value.strip():
                    continue

                reputation = str(
                    item.get("reputation", "unknown")
                ).lower()

                indicator_candidates.append({
                    "value": value,
                    "source": str(
                        item.get("provider", "threat_intelligence")
                    ),
                    "suspicious": reputation in {
                        "malicious",
                        "phishing",
                        "suspicious",
                    },
                    "normalized": value,
                })

            # 5. Save unique indicators.
            saved_indicators = set()
            indicators_saved = 0

            allowed_indicator_types = {
                "url",
                "domain",
                "ip",
                "email",
                "hash",
            }

            for candidate in indicator_candidates:

                value = candidate["value"].strip()

                indicator_type = candidate.get("indicator_type")

                if indicator_type not in allowed_indicator_types:
                    indicator_type = detect_indicator_type(value)

                if indicator_type not in allowed_indicator_types:
                    continue

                normalized = str(
                    candidate.get("normalized") or value
                ).strip()

                if not normalized:
                    normalized = value

                unique_key = (
                    indicator_type,
                    normalized.lower(),
                )

                if unique_key in saved_indicators:
                    continue

                saved_indicators.add(unique_key)

                session.add(
                    Indicator(
                        analysis_id=analysis.id,
                        indicator_type=indicator_type,
                        indicator_value=value,
                        normalized_value=normalized,
                        source=str(candidate["source"])[:50],
                        is_suspicious=bool(candidate["suspicious"]),
                    )
                )

                indicators_saved += 1

            # 6. Record persistence events.
            session.add_all([
                AnalysisEvent(
                    analysis_id=analysis.id,
                    event_type="analysis_completed",
                    event_description=(
                        f"Analysis finished with result status "
                        f"{result_status}, risk score "
                        f"{analysis.risk_score}, classification "
                        f"{analysis.classification}."
                    ),
                    component="analysis_persistence",
                ),
                AnalysisEvent(
                    analysis_id=analysis.id,
                    event_type="findings_saved",
                    event_description=(
                        f"{findings_saved} detection findings saved."
                    ),
                    component="analysis_persistence",
                ),
                AnalysisEvent(
                    analysis_id=analysis.id,
                    event_type="indicators_saved",
                    event_description=(
                        f"{indicators_saved} unique indicators saved."
                    ),
                    component="analysis_persistence",
                ),
            ])

            session.flush()

            # 7. Generate reports.
            if generate_reports:

                report_result = {
                    **result,
                    "orchestrator_analysis_id": result.get("analysis_id"),
                    "analysis_id": analysis.id,
                    "analysis_uuid": analysis.analysis_uuid,
                    "created_at": (
                        analysis.created_at.isoformat()
                        if analysis.created_at else None
                    ),
                    "completed_at": (
                        analysis.completed_at.isoformat()
                        if analysis.completed_at else None
                    ),
                }

                report_output = self.report_generator.generate_all(
                    report_result
                )

                if not isinstance(report_output, dict):
                    raise ValueError(
                        "Invalid report generator response."
                    )

                generated_reports = report_output.get("reports", [])

                if not isinstance(generated_reports, list):
                    raise ValueError(
                        "Invalid generated reports collection."
                    )

                # 8. Register successfully generated reports.
                for report_data in generated_reports:

                    if not isinstance(report_data, dict):
                        continue

                    if report_data.get("status") != "generated":
                        continue

                    report_type = report_data.get("report_type")
                    file_path = report_data.get("file_path")

                    if report_type not in {"pdf", "json"}:
                        raise ValueError("Unsupported report type.")

                    if not isinstance(file_path, str) or not file_path:
                        raise ValueError("Invalid report file path.")

                    session.add(
                        Report(
                            analysis_id=analysis.id,
                            report_type=report_type,
                            file_path=file_path,
                            status="generated",
                        )
                    )

                session.add(
                    AnalysisEvent(
                        analysis_id=analysis.id,
                        event_type="reports_generated",
                        event_description=(
                            "Report generation completed."
                        ),
                        component="report_generator",
                    )
                )

            # 9. Commit database changes.
            session.commit()
            session.refresh(analysis)

            return {
                "success": True,
                "analysis_id": analysis.id,
                "analysis_uuid": analysis.analysis_uuid,
                "status": analysis.status,
                "result_status": result_status,
                "risk_score": analysis.risk_score,
                "classification": analysis.classification,
                "findings_saved": findings_saved,
                "indicators_saved": indicators_saved,
                "reports": generated_reports,
            }

        except Exception as exc:

            session.rollback()

            logger.exception("Analysis persistence failed.")

            # Remove files generated during the failed operation.
            for report_data in generated_reports:

                if not isinstance(report_data, dict):
                    continue

                file_path = report_data.get("file_path")

                if file_path:
                    try:
                        Path(file_path).unlink(missing_ok=True)
                    except (OSError, TypeError, ValueError):
                        logger.warning(
                            "Could not remove an orphaned report file."
                        )

            # create_analysis commits the parent record separately.
            if analysis is not None:

                try:
                    failed_analysis = session.get(
                        Analysis,
                        analysis.id,
                    )

                    if failed_analysis is not None:

                        failed_analysis.status = "failed"
                        failed_analysis.completed_at = (
                            datetime.now(timezone.utc)
                        )

                        session.add(
                            AnalysisEvent(
                                analysis_id=analysis.id,
                                event_type="persistence_failed",
                                event_description=(
                                    "Analysis persistence failed."
                                ),
                                component="analysis_persistence",
                            )
                        )

                        session.commit()

                except Exception:
                    session.rollback()

                    logger.exception(
                        "Could not record persistence failure."
                    )

            raise PersistenceError(
                "Unable to save the analysis and related records."
            ) from exc


analysis_persistence = AnalysisPersistenceService()
