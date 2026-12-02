
"""PhishShield AI - Security Operations Overview."""

from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import func

from config.settings import BASE_DIR
from database.connection import SessionLocal
from database.models import Analysis, Finding


# --------------------------------------------------
# DATABASE QUERIES
# --------------------------------------------------

def load_dashboard_data():
    """Load dashboard metrics from the persistent database."""

    session = SessionLocal()

    try:
        total_analyses = (
            session.query(func.count(Analysis.id)).scalar() or 0
        )

        completed_analyses = (
            session.query(func.count(Analysis.id))
            .filter(Analysis.status == "completed")
            .scalar() or 0
        )

        failed_analyses = (
            session.query(func.count(Analysis.id))
            .filter(Analysis.status == "failed")
            .scalar() or 0
        )

        high_risk = (
            session.query(func.count(Analysis.id))
            .filter(func.lower(Analysis.classification) == "high risk")
            .scalar() or 0
        )

        suspicious = (
            session.query(func.count(Analysis.id))
            .filter(func.lower(Analysis.classification) == "suspicious")
            .scalar() or 0
        )

        safe = (
            session.query(func.count(Analysis.id))
            .filter(func.lower(Analysis.classification) == "safe")
            .scalar() or 0
        )

        total_findings = (
            session.query(func.count(Finding.id)).scalar() or 0
        )

        severity_rows = (
            session.query(
                Finding.severity,
                func.count(Finding.id),
            )
            .group_by(Finding.severity)
            .all()
        )

        severity_distribution = {
            str(severity).lower(): count
            for severity, count in severity_rows
        }

        classification_rows = (
            session.query(
                Analysis.classification,
                func.count(Analysis.id),
            )
            .group_by(Analysis.classification)
            .all()
        )

        classification_distribution = {
            str(classification or "Unknown"): count
            for classification, count in classification_rows
        }

        type_rows = (
            session.query(
                Analysis.analysis_type,
                func.count(Analysis.id),
            )
            .group_by(Analysis.analysis_type)
            .all()
        )

        analysis_type_distribution = {
            str(analysis_type): count
            for analysis_type, count in type_rows
        }

        recent_analyses = (
            session.query(Analysis)
            .order_by(Analysis.created_at.desc())
            .limit(10)
            .all()
        )

        # Last 14 days of activity.
        start_date = datetime.utcnow() - timedelta(days=13)

        activity_rows = (
            session.query(Analysis.created_at)
            .filter(Analysis.created_at >= start_date)
            .all()
        )

        activity_counts = Counter(
            created_at.date().isoformat()
            for (created_at,) in activity_rows
            if created_at is not None
        )

        activity_data = pd.DataFrame([
            {
                "Date": (start_date.date() + timedelta(days=offset)).isoformat(),
                "Analyses": activity_counts.get(
                    (start_date.date() + timedelta(days=offset)).isoformat(),
                    0,
                ),
            }
            for offset in range(14)
        ])

        return {
            "total_analyses": total_analyses,
            "completed_analyses": completed_analyses,
            "failed_analyses": failed_analyses,
            "high_risk": high_risk,
            "suspicious": suspicious,
            "safe": safe,
            "total_findings": total_findings,
            "severity_distribution": severity_distribution,
            "classification_distribution": classification_distribution,
            "analysis_type_distribution": analysis_type_distribution,
            "recent_analyses": recent_analyses,
            "activity_data": activity_data,
        }

    finally:
        session.close()


# --------------------------------------------------
# ENGINE HEALTH
# --------------------------------------------------

def get_engine_health():
    """Check local engine availability without assuming success."""

    health = []

    # Rule engine
    try:
        from detection import rule_engine

        health.append({
            "Engine": "Rule Detection",
            "Status": "Loaded" if rule_engine else "Unavailable",
            "Details": "Local detection module",
        })
    except Exception:
        health.append({
            "Engine": "Rule Detection",
            "Status": "Unavailable",
            "Details": "Could not import detection module",
        })

    # ML artifacts
    artifact_dir = Path(BASE_DIR) / "ml" / "artifacts"

    required_models = [
        artifact_dir / "url_classifier.joblib",
        artifact_dir / "text_classifier.joblib",
    ]

    available_models = sum(path.exists() for path in required_models)

    health.append({
        "Engine": "Machine Learning",
        "Status": (
            "Ready" if available_models == 2
            else "Partially available" if available_models == 1
            else "Models unavailable"
        ),
        "Details": f"{available_models}/2 model artifacts found",
    })

    # Ollama
    try:
        from ai.ollama_client import OllamaClient

        ollama = OllamaClient()
        ollama_available = ollama.is_available()

        health.append({
            "Engine": "AI Explanation",
            "Status": "Online" if ollama_available else "Offline",
            "Details": (
                f"Local model: {ollama.model}"
                if ollama_available
                else "Local Ollama service not reachable"
            ),
        })

    except Exception:
        health.append({
            "Engine": "AI Explanation",
            "Status": "Unavailable",
            "Details": "Could not check Ollama",
        })

    # Threat intelligence
    try:
        from threat_intel import threat_intel_manager

        enabled = getattr(threat_intel_manager, "enabled", None)

        if enabled is True:
            status = "Enabled"
            details = "External lookups configured"
        elif enabled is False:
            status = "Disabled"
            details = "Optional external lookups are disabled"
        else:
            status = "Configuration unknown"
            details = "Check threat intelligence settings"

        health.append({
            "Engine": "Threat Intelligence",
            "Status": status,
            "Details": details,
        })

    except Exception:
        health.append({
            "Engine": "Threat Intelligence",
            "Status": "Unavailable",
            "Details": "Could not inspect provider configuration",
        })

    return health


# --------------------------------------------------
# METRIC CARDS
# --------------------------------------------------

def render_metrics(data):

    columns = st.columns(4)

    metrics = [
        ("Total analyses", data["total_analyses"]),
        ("High risk", data["high_risk"]),
        ("Suspicious", data["suspicious"]),
        ("Total findings", data["total_findings"]),
    ]

    for column, (label, value) in zip(columns, metrics):
        with column:
            st.metric(label, f"{value:,}")


# --------------------------------------------------
# RISK DISTRIBUTION
# --------------------------------------------------

def render_risk_distribution(data):

    st.markdown("### Risk classification")

    distribution = data["classification_distribution"]

    if not distribution:
        st.info("Risk distribution will appear after the first analysis.")
        return

    chart_data = pd.DataFrame(
        list(distribution.items()),
        columns=["Classification", "Analyses"],
    ).set_index("Classification")

    st.bar_chart(
        chart_data,
        horizontal=True,
        use_container_width=True,
    )


# --------------------------------------------------
# ACTIVITY CHART
# --------------------------------------------------

def render_activity_chart(data):

    st.markdown("### Analysis activity")

    activity = data["activity_data"]

    if activity["Analyses"].sum() == 0:
        st.info("No analysis activity recorded in the last 14 days.")
        return

    chart_data = activity.set_index("Date")

    st.line_chart(
        chart_data,
        y="Analyses",
        use_container_width=True,
    )


# --------------------------------------------------
# ANALYSIS BREAKDOWN
# --------------------------------------------------

def render_analysis_breakdown(data):

    left, right = st.columns(2)

    with left:
        st.markdown("### Analysis types")

        types = data["analysis_type_distribution"]

        if types:
            frame = pd.DataFrame(
                list(types.items()),
                columns=["Type", "Count"],
            ).set_index("Type")

            st.bar_chart(frame, use_container_width=True)
        else:
            st.info("No analysis types recorded.")

    with right:
        st.markdown("### Finding severity")

        severities = data["severity_distribution"]

        if severities:
            frame = pd.DataFrame(
                list(severities.items()),
                columns=["Severity", "Count"],
            ).set_index("Severity")

            st.bar_chart(frame, use_container_width=True)
        else:
            st.info("No findings recorded.")


# --------------------------------------------------
# RECENT ACTIVITY
# --------------------------------------------------

def render_recent_activity(data):

    st.markdown("### Recent analysis activity")

    records = data["recent_analyses"]

    if not records:
        st.info("No analysis records are available yet.")
        return

    rows = []

    for record in records:
        rows.append({
            "Reference": str(record.analysis_uuid)[:12],
            "Type": str(record.analysis_type).upper(),
            "Classification": record.classification or "Unknown",
            "Risk score": record.risk_score or 0,
            "Status": record.status,
            "Date": (
                record.created_at.strftime("%Y-%m-%d %H:%M")
                if record.created_at
                else "Unknown"
            ),
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
    )


# --------------------------------------------------
# ENGINE STATUS
# --------------------------------------------------

def render_engine_status():

    st.markdown("### Detection engine health")

    if st.button("Refresh engine status", key="refresh_engine_status"):
        st.session_state.pop("phishshield_engine_health", None)

    if "phishshield_engine_health" not in st.session_state:
        with st.spinner("Checking local engines..."):
            st.session_state.phishshield_engine_health = get_engine_health()

    health = st.session_state.phishshield_engine_health

    for engine in health:

        with st.container(border=True):

            left, right = st.columns([2, 1])

            with left:
                st.write(f"**{engine['Engine']}**")
                st.caption(engine["Details"])

            with right:
                st.write(f"**{engine['Status']}**")


# --------------------------------------------------
# MAIN DASHBOARD
# --------------------------------------------------

def render_overview():

    st.markdown(
        """
        <div class="ps-card">
            <div class="ps-section-title">
                Welcome to PhishShield AI
            </div>
            <p class="ps-muted">
                Your security operations and phishing threat
                intelligence workspace.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    if st.button("Refresh dashboard data", key="refresh_dashboard"):
        st.rerun()

    try:
        with st.spinner("Loading security intelligence..."):
            data = load_dashboard_data()

    except Exception:
        st.error(
            "Could not load dashboard information from the database. "
            "Check the database configuration and initialization."
        )
        st.exception(Exception("Dashboard database query failed."))
        return

    render_metrics(data)

    st.write("")

    left, right = st.columns(2)

    with left:
        render_risk_distribution(data)

    with right:
        render_activity_chart(data)

    st.divider()

    render_analysis_breakdown(data)

    st.divider()

    render_recent_activity(data)

    st.divider()

    render_engine_status()

    st.caption(
        "Dashboard metrics are retrieved from the PhishShield AI "
        "SQLite database. Engine status is checked separately."
    )

