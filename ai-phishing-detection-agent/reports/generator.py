
"""Secure JSON and PDF report generation for PhishShield AI."""

import json
import logging
import math
import re
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORTS_DIR = PROJECT_ROOT / "storage" / "reports"


class ReportGenerationError(Exception):
    """Raised when a report cannot be generated."""


def to_plain_data(value: Any) -> Any:
    """Convert Pydantic models and nested objects into plain data."""

    if hasattr(value, "model_dump") and callable(value.model_dump):
        return to_plain_data(value.model_dump(mode="json"))

    if isinstance(value, dict):
        return {
            str(key): to_plain_data(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [to_plain_data(item) for item in value]

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, uuid.UUID):
        return str(value)

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


def safe_filename(value: str) -> str:
    """Return a safe filename component."""

    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", str(value))
    return cleaned[:80] or "analysis"


def _clean_pdf_text(value: Any) -> str:
    """Remove XML-invalid control characters before PDF rendering."""

    text = str(value)

    return "".join(
        char
        for char in text
        if char in "\n\t" or ord(char) >= 32
    )


def _json_for_pdf(value: Any) -> str:
    """Serialize structured data safely for display inside a PDF."""

    return escape(
        json.dumps(
            value,
            indent=2,
            ensure_ascii=True,
            allow_nan=False,
            default=str,
        )
    ).replace("\n", "<br/>")


class ReportGenerator:
    """Generate JSON and PDF reports from analysis results."""

    def __init__(self, output_dir: Path | str | None = None):
        self.output_dir = Path(output_dir or DEFAULT_REPORTS_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _prepare_report_data(self, analysis_result: Any) -> dict:
        """Build a controlled report without submitted original content."""

        result = to_plain_data(analysis_result)

        if not isinstance(result, dict):
            raise ReportGenerationError(
                "Analysis result must be a dictionary or Pydantic model."
            )

        findings = result.get("findings", [])
        limitations = result.get("limitations", [])

        if not isinstance(findings, list):
            raise ReportGenerationError(
                "Analysis findings must be provided as a list."
            )

        if not isinstance(limitations, list):
            raise ReportGenerationError(
                "Analysis limitations must be provided as a list."
            )

        risk_score = result.get("risk_score")

        if risk_score is not None:
            if isinstance(risk_score, bool) or not isinstance(
                risk_score, (int, float)
            ):
                raise ReportGenerationError(
                    "Risk score must be a number between 0 and 100."
                )

            if not math.isfinite(risk_score) or not 0 <= risk_score <= 100:
                raise ReportGenerationError(
                    "Risk score must be finite and between 0 and 100."
                )

        report_id = str(uuid.uuid4())

        report_data = {
            "report_id": report_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "application": "PhishShield AI",
            "version": "1.0.0",
            "analysis": {
                "analysis_id": result.get("analysis_id"),
                "analysis_uuid": result.get("analysis_uuid"),
                "analysis_type": result.get("analysis_type"),
                "status": result.get("status"),
                "risk_score": risk_score,
                "classification": result.get("classification"),
                "created_at": result.get("created_at"),
                "completed_at": result.get("completed_at"),
            },
            "findings": findings,
            "ml_result": result.get("ml_result"),
            "threat_intelligence": result.get("threat_intelligence", {}),
            "score_breakdown": result.get("score_breakdown", {}),
            "engine_status": result.get("engine_status", {}),
            "ai_explanation": result.get("ai_explanation"),
            "limitations": limitations,
        }

        # Validate the complete report before attempting file generation.
        try:
            json.dumps(
                report_data,
                ensure_ascii=False,
                allow_nan=False,
                default=str,
            )
        except (TypeError, ValueError, OverflowError) as exc:
            raise ReportGenerationError(
                "Report data contains values that cannot be serialized."
            ) from exc

        return report_data

    def _output_paths(self, report_data: dict) -> tuple[Path, Path]:
        """Create output paths using the generated report UUID."""

        filename = f"phishshield_{safe_filename(report_data['report_id'])}"

        return (
            self.output_dir / f"{filename}.json",
            self.output_dir / f"{filename}.pdf",
        )

    def generate_json(self, analysis_result: Any) -> dict:
        """Generate a standalone JSON report."""

        report_data = self._prepare_report_data(analysis_result)
        output_path, _ = self._output_paths(report_data)
        temporary_path = output_path.with_suffix(".tmp")

        try:
            temporary_path.write_text(
                json.dumps(
                    report_data,
                    indent=4,
                    ensure_ascii=False,
                    allow_nan=False,
                ),
                encoding="utf-8",
            )

            temporary_path.replace(output_path)

        except (OSError, TypeError, ValueError, OverflowError) as exc:
            self._remove_file(temporary_path)
            self._remove_file(output_path)

            logger.exception("JSON report generation failed.")

            raise ReportGenerationError(
                "Unable to generate JSON report."
            ) from exc

        return {
            "report_id": report_data["report_id"],
            "report_type": "json",
            "file_path": str(output_path),
            "status": "generated",
            "generated_at": report_data["generated_at"],
        }

    def generate_pdf(self, analysis_result: Any) -> dict:
        """Generate a standalone PDF report."""

        report_data = self._prepare_report_data(analysis_result)
        _, output_path = self._output_paths(report_data)
        temporary_path = output_path.with_suffix(".tmp.pdf")

        try:
            self._build_pdf(report_data, temporary_path)
            temporary_path.replace(output_path)

        except Exception as exc:
            self._remove_file(temporary_path)
            self._remove_file(output_path)

            logger.exception("PDF report generation failed.")

            raise ReportGenerationError(
                "Unable to generate PDF report."
            ) from exc

        return {
            "report_id": report_data["report_id"],
            "report_type": "pdf",
            "file_path": str(output_path),
            "status": "generated",
            "generated_at": report_data["generated_at"],
        }

    def generate_all(self, analysis_result: Any) -> dict:
        """Generate JSON and PDF reports as one managed operation."""

        report_data = self._prepare_report_data(analysis_result)
        json_path, pdf_path = self._output_paths(report_data)

        try:
            json_result = self._write_json(report_data)

            if json_result["status"] != "generated":
                raise ReportGenerationError(
                    "JSON report generation failed."
                )

            pdf_result = self._write_pdf(report_data)

            if pdf_result["status"] != "generated":
                raise ReportGenerationError(
                    "PDF report generation failed."
                )

            reports = [json_result, pdf_result]

            for report in reports:
                report["report_id"] = report_data["report_id"]
                report["generated_at"] = report_data["generated_at"]

            return {
                "report_id": report_data["report_id"],
                "generated_at": report_data["generated_at"],
                "status": "generated",
                "reports": reports,
            }

        except Exception as exc:
            # Do not leave only one report behind after a failed pair.
            self._remove_file(json_path)
            self._remove_file(pdf_path)
            self._remove_file(json_path.with_suffix(".tmp"))
            self._remove_file(pdf_path.with_suffix(".tmp.pdf"))

            if isinstance(exc, ReportGenerationError):
                raise

            logger.exception("Combined report generation failed.")

            raise ReportGenerationError(
                "Unable to generate the complete report set."
            ) from exc

    def _write_json(self, report_data: dict) -> dict:
        """Write JSON to a temporary file before replacing the destination."""

        output_path, _ = self._output_paths(report_data)
        temporary_path = output_path.with_suffix(".tmp")

        try:
            temporary_path.write_text(
                json.dumps(
                    report_data,
                    indent=4,
                    ensure_ascii=False,
                    allow_nan=False,
                ),
                encoding="utf-8",
            )

            temporary_path.replace(output_path)

            return {
                "report_type": "json",
                "file_path": str(output_path),
                "status": "generated",
            }

        except (OSError, TypeError, ValueError, OverflowError):
            self._remove_file(temporary_path)
            self._remove_file(output_path)

            logger.exception("JSON report generation failed.")

            return {
                "report_type": "json",
                "file_path": None,
                "status": "failed",
            }

    def _write_pdf(self, report_data: dict) -> dict:
        """Write PDF to a temporary file before replacing the destination."""

        _, output_path = self._output_paths(report_data)
        temporary_path = output_path.with_suffix(".tmp.pdf")

        try:
            self._build_pdf(report_data, temporary_path)
            temporary_path.replace(output_path)

            return {
                "report_type": "pdf",
                "file_path": str(output_path),
                "status": "generated",
            }

        except Exception:
            self._remove_file(temporary_path)
            self._remove_file(output_path)

            logger.exception("PDF report generation failed.")

            return {
                "report_type": "pdf",
                "file_path": None,
                "status": "failed",
            }

    @staticmethod
    def _remove_file(path: Path) -> None:
        """Remove a temporary or incomplete report without masking errors."""

        try:
            path.unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove incomplete report file: %s", path)

    def _build_pdf(self, data: dict, output_path: Path) -> None:
        """Render the report using ReportLab."""

        document = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title="PhishShield AI Analysis Report",
            author="bradxiao02",
        )

        styles = getSampleStyleSheet()

        styles.add(
            ParagraphStyle(
                name="ReportTitle",
                parent=styles["Title"],
                fontSize=22,
                leading=28,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#123B39"),
                spaceAfter=8,
            )
        )

        styles.add(
            ParagraphStyle(
                name="SectionHeading",
                parent=styles["Heading2"],
                fontSize=13,
                leading=17,
                textColor=colors.HexColor("#087F6C"),
                spaceBefore=14,
                spaceAfter=8,
            )
        )

        styles.add(
            ParagraphStyle(
                name="SmallText",
                parent=styles["BodyText"],
                fontSize=8,
                leading=11,
                wordWrap="CJK",
            )
        )

        story = []

        analysis = data.get("analysis") or {}
        risk_score = analysis.get("risk_score")
        classification = analysis.get("classification") or "Unknown"

        story.append(
            Paragraph("PHISHSHIELD AI", styles["ReportTitle"])
        )

        story.append(
            Paragraph(
                "Phishing Detection and Threat Analysis Report",
                styles["Heading2"],
            )
        )

        story.append(Spacer(1, 8))

        story.append(
            Paragraph(
                f"<b>Report ID:</b> "
                f"{escape(_clean_pdf_text(data['report_id']))}",
                styles["BodyText"],
            )
        )

        story.append(
            Paragraph(
                f"<b>Generated:</b> "
                f"{escape(_clean_pdf_text(data['generated_at']))}",
                styles["BodyText"],
            )
        )

        story.append(Spacer(1, 15))

        story.append(
            Paragraph("1. Analysis Summary", styles["SectionHeading"])
        )

        summary_data = [
            ["Property", "Value"],
            ["Analysis ID", _clean_pdf_text(analysis.get("analysis_id") or "N/A")],
            ["Analysis Type", _clean_pdf_text(analysis.get("analysis_type") or "N/A")],
            ["Analysis Status", _clean_pdf_text(analysis.get("status") or "N/A")],
            ["Risk Score", _clean_pdf_text(risk_score if risk_score is not None else "N/A")],
            ["Classification", _clean_pdf_text(classification)],
            ["Created At", _clean_pdf_text(analysis.get("created_at") or "N/A")],
            ["Completed At", _clean_pdf_text(analysis.get("completed_at") or "N/A")],
            ["Analysis UUID", _clean_pdf_text(analysis.get("analysis_uuid") or "N/A")],
        ]

        summary_table = Table(
            summary_data,
            colWidths=[45 * mm, 115 * mm],
            repeatRows=1,
        )

        summary_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123B39")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#F2F7F6")],
                ),
                ("PADDING", (0, 0), (-1, -1), 7),
            ])
        )

        story.append(summary_table)

        story.append(
            Paragraph("2. Detection Findings", styles["SectionHeading"])
        )

        findings = data.get("findings") or []

        if not findings:
            story.append(
                Paragraph(
                    "No detection findings were recorded.",
                    styles["BodyText"],
                )
            )

        for index, finding in enumerate(findings, start=1):
            if not isinstance(finding, dict):
                continue

            finding_text = [
                f"<b>Finding {index}</b>",
                (
                    f"<b>Engine:</b> "
                    f"{escape(_clean_pdf_text(finding.get('engine', 'N/A')))}"
                ),
                (
                    f"<b>Indicator:</b> "
                    f"{escape(_clean_pdf_text(finding.get('indicator', 'N/A')))}"
                ),
                (
                    f"<b>Severity:</b> "
                    f"{escape(_clean_pdf_text(finding.get('severity', 'N/A')))}"
                ),
                (
                    f"<b>Confidence:</b> "
                    f"{escape(_clean_pdf_text(finding.get('confidence', 'N/A')))}"
                ),
                (
                    f"<b>Description:</b> "
                    f"{escape(_clean_pdf_text(finding.get('description', 'N/A')))}"
                ),
            ]

            if finding.get("evidence") is not None:
                evidence = _json_for_pdf(finding["evidence"])
                finding_text.append(
                    f"<b>Evidence:</b> {evidence[:4500]}"
                )

            story.append(
                KeepTogether([
                    Paragraph(
                        "<br/>".join(finding_text),
                        styles["BodyText"],
                    ),
                    Spacer(1, 9),
                ])
            )

        sections = [
            ("3. Machine Learning Assessment", "ml_result", {"status": "Not available"}),
            ("4. Threat Intelligence", "threat_intelligence", {}),
            ("5. Risk Score Breakdown", "score_breakdown", {}),
            ("6. AI Explanation", "ai_explanation", {"status": "Not available"}),
            ("7. Detection Engine Status", "engine_status", {}),
        ]

        for heading, key, default in sections:
            story.append(
                Paragraph(heading, styles["SectionHeading"])
            )

            value = data.get(key)
            if value is None:
                value = default

            story.append(
                Paragraph(
                    _json_for_pdf(value),
                    styles["SmallText"],
                )
            )

        story.append(
            Paragraph("8. Limitations", styles["SectionHeading"])
        )

        limitations = data.get("limitations") or []

        if limitations:
            for limitation in limitations:
                story.append(
                    Paragraph(
                        f"- {escape(_clean_pdf_text(limitation))}",
                        styles["BodyText"],
                    )
                )
        else:
            story.append(
                Paragraph(
                    "No limitations were recorded.",
                    styles["BodyText"],
                )
            )

        story.append(Spacer(1, 20))

        story.append(
            Paragraph(
                "<b>Disclaimer:</b> PhishShield AI provides automated "
                "security analysis. Its findings are indicators for "
                "investigation and should not be treated as absolute "
                "proof that content is malicious or safe. AI-generated "
                "explanations are advisory and do not determine the "
                "authoritative risk score.",
                styles["SmallText"],
            )
        )

        def add_footer(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.grey)

            canvas.drawString(
                18 * mm,
                10 * mm,
                "PhishShield AI | Confidential Analysis Report",
            )

            canvas.drawRightString(
                A4[0] - 18 * mm,
                10 * mm,
                f"Page {doc.page}",
            )

            canvas.restoreState()

        document.build(
            story,
            onFirstPage=add_footer,
            onLaterPages=add_footer,
        )
