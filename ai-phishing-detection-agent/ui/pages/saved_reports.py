
"""Saved reports management page for PhishShield AI."""

from pathlib import Path

import streamlit as st

from database.connection import SessionLocal
from database.models import Analysis, Report


def load_saved_reports(report_type="All", limit=200):
    session = SessionLocal()

    try:
        query = (
            session.query(Report, Analysis)
            .join(Analysis, Report.analysis_id == Analysis.id)
        )

        if report_type != "All":
            query = query.filter(
                Report.report_type == report_type.lower()
            )

        records = (
            query.order_by(Report.generated_at.desc())
            .limit(limit)
            .all()
        )

        results = []

        for report, analysis in records:
            results.append({
                "id": report.id,
                "uuid": report.report_uuid,
                "analysis_id": analysis.id,
                "analysis_uuid": analysis.analysis_uuid,
                "analysis_type": analysis.analysis_type,
                "classification": analysis.classification,
                "risk_score": analysis.risk_score,
                "report_type": report.report_type,
                "file_path": report.file_path,
                "generated_at": report.generated_at,
                "status": report.status,
            })

        return results

    finally:
        session.close()


def render_saved_reports():
    st.title("Saved Reports")

    st.markdown(
        '<p class="ps-page-description">'
        "Access, inspect and download generated investigation reports."
        "</p>",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([1, 1])

    with col1:
        report_type = st.selectbox(
            "Report Format",
            ["All", "PDF", "JSON"],
        )

    with col2:
        limit = st.selectbox(
            "Records",
            [25, 50, 100, 200],
            index=1,
        )

    try:
        reports = load_saved_reports(
            report_type=report_type,
            limit=limit,
        )

        if not reports:
            st.info(
                "No saved reports were found. "
                "Generate a report by completing an analysis first."
            )
            return

        pdf_count = sum(
            report["report_type"] == "pdf" for report in reports
        )
        json_count = sum(
            report["report_type"] == "json" for report in reports
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Reports", len(reports))
        col2.metric("PDF Reports", pdf_count)
        col3.metric("JSON Reports", json_count)

        st.subheader("Report Library")

        for report in reports:
            report_name = (
                f"{report['report_type'].upper()} Report "
                f"#{report['id']}"
            )

            with st.container(border=True):
                left, middle, right = st.columns([3, 2, 1])

                with left:
                    st.markdown(f"**{report_name}**")
                    st.caption(
                        f"Investigation #{report['analysis_id']} "
                        f"· {report['analysis_type'].title()}"
                    )

                with middle:
                    st.write(
                        report["classification"] or "Unknown"
                    )
                    st.caption(
                        f"Risk score: {report['risk_score'] or 0}/100"
                    )

                with right:
                    st.caption(report["status"].title())

                st.caption(
                    f"Generated: {report['generated_at']}"
                )

                file_path = Path(report["file_path"])

                if file_path.is_file():
                    try:
                        with file_path.open("rb") as file:
                            file_bytes = file.read()

                        mime_type = (
                            "application/pdf"
                            if report["report_type"] == "pdf"
                            else "application/json"
                        )

                        st.download_button(
                            label=f"Download {report['report_type'].upper()}",
                            data=file_bytes,
                            file_name=file_path.name,
                            mime=mime_type,
                            key=f"download_report_{report['id']}",
                        )

                    except OSError:
                        st.warning(
                            "The report file could not be accessed."
                        )
                else:
                    st.warning(
                        "The report record exists, but its file "
                        "could not be found."
                    )

                with st.expander("Report metadata"):
                    st.write(f"Report UUID: {report['uuid']}")
                    st.write(
                        f"Analysis UUID: {report['analysis_uuid']}"
                    )
                    st.write(f"File path: {file_path}")

    except Exception as exc:
        st.error(f"Unable to load saved reports: {exc}")
