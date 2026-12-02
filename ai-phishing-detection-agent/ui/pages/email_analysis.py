
"""PhishShield AI - Email investigation workspace."""

import pandas as pd
import streamlit as st

from application.service import AnalysisService


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def _safe_dict(value):
    return value if isinstance(value, dict) else {}


def _safe_list(value):
    return value if isinstance(value, list) else []


def _risk_color(classification):
    classification = str(classification).lower()

    if classification == "safe":
        return "#10B981"

    if classification == "suspicious":
        return "#F59E0B"

    if classification == "high risk":
        return "#EF4444"

    return "#94A3B8"


def _format_confidence(value):
    if value is None:
        return "Not available"

    try:
        numeric = float(value)
        if 0 <= numeric <= 1:
            return f"{numeric * 100:.1f}%"
        return f"{numeric:.1f}"
    except (TypeError, ValueError):
        return str(value)


# --------------------------------------------------
# RESULT DISPLAY
# --------------------------------------------------

def render_email_result(response):

    response = _safe_dict(response)
    analysis = _safe_dict(response.get("analysis"))
    persistence = _safe_dict(response.get("persistence"))

    if not analysis:
        st.error("The analysis service returned no analysis details.")
        return

    st.divider()
    st.subheader("Investigation Results")

    classification = analysis.get("classification", "Unknown")
    risk_score = analysis.get("risk_score", 0)
    status = analysis.get("status", "Unknown")

    try:
        risk_score = max(0, min(100, int(risk_score)))
    except (TypeError, ValueError):
        risk_score = 0

    color = _risk_color(classification)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Risk score", f"{risk_score}/100")

    with col2:
        st.markdown(
            f"""
            <div class="ps-card">
                <div class="ps-card-title">CLASSIFICATION</div>
                <div style="
                    font-size:24px;
                    font-weight:800;
                    color:{color};
                ">
                    {classification}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.metric("Detection findings", len(
            _safe_list(analysis.get("findings"))
        ))

    st.progress(risk_score / 100)

    st.caption(f"Analysis status: {status}")

    # --------------------------------------------------
    # FINDINGS
    # --------------------------------------------------

    st.markdown("### Security findings")

    findings = _safe_list(analysis.get("findings"))

    if findings:

        rows = []

        for finding in findings:
            finding = _safe_dict(finding)

            rows.append({
                "Detection engine": finding.get("engine", "Unknown"),
                "Indicator": finding.get("indicator", "Unknown"),
                "Severity": finding.get("severity", "Unknown"),
                "Confidence": _format_confidence(
                    finding.get("confidence")
                ),
                "Description": finding.get("description", ""),
            })

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
        )

        with st.expander("Inspect individual evidence"):

            for index, finding in enumerate(findings, start=1):

                finding = _safe_dict(finding)

                title = (
                    f"{index}. "
                    f"{finding.get('indicator', 'Security finding')} "
                    f"— {finding.get('severity', 'Unknown')}"
                )

                with st.expander(title):

                    st.write(
                        finding.get(
                            "description",
                            "No description supplied.",
                        )
                    )

                    st.caption(
                        f"Engine: {finding.get('engine', 'Unknown')}"
                    )

                    st.caption(
                        f"Confidence: "
                        f"{_format_confidence(finding.get('confidence'))}"
                    )

                    evidence = finding.get("evidence")

                    if evidence:
                        st.markdown("**Evidence**")
                        st.json(evidence)

    else:
        st.info("No rule-based security findings were recorded.")

    # --------------------------------------------------
    # MACHINE LEARNING
    # --------------------------------------------------

    st.markdown("### Machine learning assessment")

    ml_result = _safe_dict(analysis.get("ml_result"))

    if ml_result:

        prediction = ml_result.get("prediction", "Unavailable")
        probability = ml_result.get("phishing_probability")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Prediction**")
            st.write(prediction)

        with col2:
            st.write("**Phishing probability**")

            if probability is not None:
                st.write(_format_confidence(probability))
            else:
                st.write("Unavailable")

        st.caption(
            f"Model: {ml_result.get('model', 'Unknown')} | "
            f"Version: {ml_result.get('model_version', 'Unknown')}"
        )

    else:
        st.info(
            "Machine learning prediction is unavailable. "
            "Rule-based analysis may still provide findings."
        )

    # --------------------------------------------------
    # THREAT INTELLIGENCE
    # --------------------------------------------------

    st.markdown("### Threat intelligence")

    intelligence = _safe_list(
        analysis.get("threat_intelligence")
    )

    if intelligence:

        for result in intelligence:

            result = _safe_dict(result)

            indicator = result.get(
                "indicator",
                result.get("indicator_value", "Unknown indicator"),
            )

            provider = result.get("provider", "Unknown provider")
            reputation = result.get("reputation", "Unknown")
            lookup_status = result.get("source_status", "Unknown")

            with st.expander(f"{indicator} — {provider}"):

                st.write("**Reputation:**", reputation)
                st.write("**Lookup status:**", lookup_status)
                st.write(
                    "**Confidence:**",
                    _format_confidence(result.get("confidence")),
                )

                if result.get("evidence"):
                    st.write("**Evidence:**")
                    st.json(result["evidence"])

                if result.get("error"):
                    st.warning(result["error"])

    else:
        st.info("No external threat intelligence results were returned.")

    # --------------------------------------------------
    # AI EXPLANATION
    # --------------------------------------------------

    st.markdown("### AI investigation explanation")

    ai_result = _safe_dict(analysis.get("ai_explanation"))
    explanation = _safe_dict(ai_result.get("explanation"))

    if explanation:

        st.markdown("**Summary**")
        st.write(
            explanation.get(
                "summary",
                "No summary available.",
            )
        )

        st.markdown("**Detailed explanation**")
        st.write(
            explanation.get(
                "explanation",
                "No detailed explanation available.",
            )
        )

        observations = _safe_list(
            explanation.get("key_observations")
        )

        if observations:
            st.markdown("**Key observations**")

            for observation in observations:
                st.write(f"- {observation}")

        recommendations = _safe_list(
            explanation.get("recommendations")
        )

        if recommendations:
            st.markdown("**Recommended actions**")

            for recommendation in recommendations:
                st.write(f"- {recommendation}")

        limitations = _safe_list(
            explanation.get("limitations")
        )

        if limitations:
            st.markdown("**AI limitations**")

            for limitation in limitations:
                st.caption(limitation)

    else:
        st.info("AI explanation is unavailable.")

    # --------------------------------------------------
    # ENGINE STATUS AND LIMITATIONS
    # --------------------------------------------------

    st.markdown("### Engine status")

    engine_status = _safe_dict(
        analysis.get("engine_status")
    )

    if engine_status:
        st.json(engine_status)
    else:
        st.info("Engine status information was not returned.")

    limitations = _safe_list(
        analysis.get("limitations")
    )

    if limitations:

        with st.expander("Analysis limitations and warnings"):

            for limitation in limitations:
                st.warning(limitation)

    # --------------------------------------------------
    # PERSISTENCE
    # --------------------------------------------------

    st.markdown("### Storage and reporting")

    if persistence:

        st.success("Analysis persistence completed.")

        st.write(
            "Database reference:",
            persistence.get(
                "analysis_uuid",
                "Available in analysis history",
            ),
        )

        st.write(
            "Stored findings:",
            persistence.get("findings_saved", "Unknown"),
        )

        st.write(
            "Stored indicators:",
            persistence.get("indicators_saved", "Unknown"),
        )

        reports = _safe_list(persistence.get("reports"))

        for report in reports:
            report = _safe_dict(report)

            st.write(
                f"Report: {report.get('report_type', 'Unknown')} "
                f"— {report.get('status', 'Unknown')}"
            )

    else:
        st.warning(
            "The response did not include persistence confirmation. "
            "Check the analysis service result."
        )


# --------------------------------------------------
# EMAIL INPUT WORKSPACE
# --------------------------------------------------

def render_email_analysis():

    st.markdown(
        """
        <div class="ps-card">
            <div class="ps-section-title">
                Email Threat Investigation
            </div>
            <p class="ps-muted">
                Submit a suspicious email for multi-engine security
                analysis. PhishShield examines available headers,
                message content, URLs and attachment indicators.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    input_method = st.radio(
        "Email submission method",
        ["Upload email file", "Paste email content"],
        horizontal=True,
        key="email_input_method",
    )

    email_content = ""

    if input_method == "Upload email file":

        uploaded_file = st.file_uploader(
            "Select an email file",
            type=["eml", "txt"],
            help="Supported formats: .eml and .txt",
            key="email_file_upload",
        )

        if uploaded_file is not None:

            try:
                email_content = uploaded_file.getvalue().decode(
                    "utf-8-sig",
                    errors="replace",
                )

                st.success(
                    f"Loaded {uploaded_file.name} "
                    f"({len(email_content):,} characters)."
                )

                with st.expander("Preview uploaded email"):
                    st.code(
                        email_content[:12000],
                        language="text",
                    )

                    if len(email_content) > 12000:
                        st.caption(
                            "Preview truncated. The full content "
                            "will be submitted for analysis."
                        )

            except Exception:
                st.error("Unable to read the uploaded email file.")

    else:

        email_content = st.text_area(
            "Raw email content",
            height=320,
            placeholder=(
                "From: sender@example.com\n"
                "To: recipient@example.com\n"
                "Subject: Verify your account\n"
                "Received: ...\n\n"
                "Paste the full email content here..."
            ),
            key="email_raw_content",
        )

    st.divider()

    col1, col2 = st.columns([3, 1])

    with col1:
        st.caption(
            "Submitted content is processed by the local analysis "
            "engines. Optional external threat intelligence may "
            "send extracted indicators to configured providers."
        )

    with col2:
        st.caption(
            f"Content length: {len(email_content):,} characters"
        )

    if st.button(
        "Run Email Security Analysis",
        type="primary",
        use_container_width=True,
        disabled=not email_content.strip(),
        key="run_email_analysis",
    ):

        if len(email_content) > 2_000_000:
            st.error(
                "Email content exceeds the 2 MB analysis limit."
            )
            return

        try:

            with st.spinner(
                "Inspecting email, extracting indicators and "
                "running detection engines..."
            ):

                service = AnalysisService()

                response = service.analyze_and_save(
                    analysis_type="email",
                    content=email_content,
                    generate_reports=True,
                )

            if not isinstance(response, dict):
                st.error("Unexpected response from the analysis service.")
                return

            if not response.get("success", False):
                st.error(
                    response.get(
                        "error",
                        "Email analysis could not be completed.",
                    )
                )
                return

            st.session_state.email_analysis_result = response

            st.success(
                "Email analysis completed and submitted "
                "for persistent storage."
            )

        except Exception:
            st.error(
                "An unexpected error occurred during email analysis. "
                "Check the application logs for details."
            )

    # Keep results visible across Streamlit reruns.
    result = st.session_state.get("email_analysis_result")

    if result:
        render_email_result(result)
