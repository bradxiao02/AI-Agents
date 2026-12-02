
"""About page for PhishShield AI."""

import streamlit as st


def render_about():
    st.title("About PhishShield AI")

    st.markdown(
        '<p class="ps-page-description">'
        "AI-assisted phishing detection and threat analysis platform."
        "</p>",
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="ps-card">
            <h2 class="ps-brand">PHISHSHIELD AI</h2>
            <p class="ps-tagline">
                Intelligent phishing detection. Evidence-driven security.
            </p>
            <p>
                PhishShield AI combines rule-based detection,
                machine learning, threat intelligence and local
                large language models to identify and explain
                potential phishing threats.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.subheader("Core Capabilities")

    capabilities = [
        ("Email Analysis", "Inspect suspicious emails and their indicators."),
        ("URL Analysis", "Identify potentially malicious URL characteristics."),
        ("Message Analysis", "Detect social engineering and impersonation."),
        ("Bulk Analysis", "Process multiple suspicious records."),
        ("Threat Intelligence", "Consult configured external intelligence sources."),
        ("Risk Assessment", "Aggregate evidence into explainable risk scores."),
        ("AI Explanations", "Generate contextual explanations grounded in findings."),
        ("Investigation Reports", "Generate PDF and JSON reports."),
    ]

    for title, description in capabilities:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(description)

    st.divider()

    st.subheader("Technology Stack")

    technologies = {
        "Frontend": "Streamlit",
        "Backend": "Python 3.12",
        "Database": "SQLite and SQLAlchemy",
        "Machine Learning": "scikit-learn",
        "AI": "Ollama and Qwen 2.5",
        "Data Processing": "Pandas",
        "Validation": "Pydantic",
        "Reporting": "ReportLab and JSON",
    }

    for technology, implementation in technologies.items():
        st.write(f"**{technology}:** {implementation}")

    st.divider()

    st.caption(
        "PhishShield AI v1.0.0 | Developed by bradxiao02"
    )

    st.caption(
        "Detection results are decision-support indicators, not "
        "absolute proof of malicious activity. Always verify findings."
    )
