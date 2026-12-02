
"""Analysis history page for PhishShield AI."""

import pandas as pd
import streamlit as st

from sqlalchemy import desc

from database.connection import SessionLocal
from database.models import Analysis, Finding


def load_analyses(analysis_type=None, classification=None, limit=200):
    session = SessionLocal()

    try:
        query = session.query(Analysis)

        if analysis_type != "All":
            query = query.filter(
                Analysis.analysis_type == analysis_type.lower()
            )

        if classification != "All":
            query = query.filter(
                Analysis.classification == classification
            )

        analyses = (
            query.order_by(desc(Analysis.created_at))
            .limit(limit)
            .all()
        )

        return [
            {
                "id": item.id,
                "uuid": item.analysis_uuid,
                "type": item.analysis_type,
                "status": item.status,
                "risk_score": item.risk_score,
                "classification": item.classification,
                "created_at": item.created_at,
                "completed_at": item.completed_at,
                "content": item.submitted_content,
            }
            for item in analyses
        ]

    finally:
        session.close()


def load_analysis_details(analysis_id):
    session = SessionLocal()

    try:
        analysis = (
            session.query(Analysis)
            .filter(Analysis.id == analysis_id)
            .first()
        )

        if not analysis:
            return None

        findings = (
            session.query(Finding)
            .filter(Finding.analysis_id == analysis_id)
            .order_by(Finding.created_at.desc())
            .all()
        )

        return {
            "analysis": {
                "id": analysis.id,
                "uuid": analysis.analysis_uuid,
                "type": analysis.analysis_type,
                "status": analysis.status,
                "risk_score": analysis.risk_score,
                "classification": analysis.classification,
                "created_at": analysis.created_at,
                "completed_at": analysis.completed_at,
                "content": analysis.submitted_content,
                "content_purged_at": analysis.content_purged_at,
            },
            "findings": [
                {
                    "engine": finding.engine,
                    "indicator": finding.indicator,
                    "description": finding.description,
                    "severity": finding.severity,
                    "confidence": finding.confidence,
                    "evidence": finding.evidence,
                    "created_at": finding.created_at,
                }
                for finding in findings
            ],
        }

    finally:
        session.close()


def render_analysis_details(analysis_id):
    details = load_analysis_details(analysis_id)

    if not details:
        st.error("The selected analysis could not be found.")
        return

    analysis = details["analysis"]
    findings = details["findings"]

    st.divider()
    st.subheader("Investigation Details")

    col1, col2, col3 = st.columns(3)

    col1.metric("Risk Score", f"{analysis['risk_score'] or 0}/100")
    col2.metric("Classification", analysis["classification"] or "Unknown")
    col3.metric("Findings", len(findings))

    st.write(f"**Analysis UUID:** `{analysis['uuid']}`")
    st.write(f"**Type:** {analysis['type'].title()}")
    st.write(f"**Status:** {analysis['status']}")

    st.write(f"**Created:** {analysis['created_at']}")

    if analysis["completed_at"]:
        st.write(f"**Completed:** {analysis['completed_at']}")

    st.markdown("**Submitted Content**")

    if analysis["content"]:
        st.code(analysis["content"], language="text")
    else:
        st.warning(
            "Original submitted content has been purged under "
            "the configured retention policy."
        )

    st.markdown("**Security Findings**")

    if findings:
        for index, finding in enumerate(findings, start=1):
            with st.expander(
                f"{index}. {finding['indicator']} "
                f"— {finding['severity'].upper()}"
            ):
                st.write(finding["description"])
                st.write(f"Detection engine: {finding['engine']}")

                if finding["confidence"] is not None:
                    st.write(f"Confidence: {finding['confidence']}")

                if finding["evidence"]:
                    st.json(finding["evidence"])
    else:
        st.info("No findings were stored for this analysis.")


def render_analysis_history():
    st.title("Analysis History")

    st.markdown(
        '<p class="ps-page-description">'
        "Review previous investigations, inspect stored evidence "
        "and track historical phishing analysis."
        "</p>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        analysis_type = st.selectbox(
            "Analysis Type",
            ["All", "Email", "URL", "Message"],
        )

    with col2:
        classification = st.selectbox(
            "Classification",
            ["All", "Safe", "Suspicious", "High Risk"],
        )

    with col3:
        limit = st.selectbox(
            "Records",
            [25, 50, 100, 200],
            index=1,
        )

    try:
        analyses = load_analyses(
            analysis_type=analysis_type,
            classification=classification,
            limit=limit,
        )

        if not analyses:
            st.info("No analyses match the selected filters.")
            return

        dataframe = pd.DataFrame([
            {
                "ID": item["id"],
                "Type": item["type"].title(),
                "Status": item["status"].title(),
                "Risk Score": item["risk_score"],
                "Classification": item["classification"],
                "Created": item["created_at"],
            }
            for item in analyses
        ])

        st.subheader("Investigation Records")

        st.metric("Records Retrieved", len(analyses))

        st.dataframe(
            dataframe,
            use_container_width=True,
            hide_index=True,
        )

        options = {
            f"#{item['id']} | {item['type'].upper()} | "
            f"{item['classification']} | "
            f"{item['created_at']}": item["id"]
            for item in analyses
        }

        selected = st.selectbox(
            "Select an investigation",
            options=list(options.keys()),
        )

        if st.button(
            "View Investigation",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.selected_history_analysis = options[selected]

        selected_id = st.session_state.get(
            "selected_history_analysis"
        )

        if selected_id is not None:
            render_analysis_details(selected_id)

    except Exception as exc:
        st.error(f"Unable to load analysis history: {exc}")
