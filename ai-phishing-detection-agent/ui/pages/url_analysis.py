
"""URL analysis page for PhishShield AI."""

import streamlit as st

from application.service import AnalysisService


def _risk_color(classification):
    colors = {
        "Safe": "success",
        "Suspicious": "warning",
        "High Risk": "error",
    }
    return colors.get(classification, "info")


def _render_url_result(response):
    analysis = response.get("analysis", {})
    persistence = response.get("persistence", {})

    st.divider()
    st.subheader("Analysis Results")

    risk_score = analysis.get("risk_score", 0)
    classification = analysis.get("classification", "Unknown")

    col1, col2, col3 = st.columns(3)

    col1.metric("Risk Score", f"{risk_score}/100")
    col2.metric("Classification", classification)
    col3.metric("Findings", len(analysis.get("findings", [])))

    st.progress(min(max(risk_score, 0), 100) / 100)

    st.caption(
        "Risk classification is based on available detection evidence. "
        "It is not a guarantee that a URL is safe or malicious."
    )

    findings = analysis.get("findings", [])

    st.subheader("Security Findings")

    if findings:
        for index, finding in enumerate(findings, start=1):
            severity = finding.get("severity", "unknown").upper()
            title = finding.get("indicator", "Security indicator")

            with st.expander(
                f"{index}. {title} — {severity}",
                expanded=index == 1,
            ):
                st.write(finding.get("description", "No description available."))

                if finding.get("confidence") is not None:
                    st.caption(
                        f"Confidence: {finding['confidence']}"
                    )

                evidence = finding.get("evidence")
                if evidence:
                    st.markdown("**Evidence**")
                    st.json(evidence)
    else:
        st.info("No rule-based findings were returned.")

    st.subheader("Machine Learning Analysis")

    ml_result = analysis.get("ml_result")

    if ml_result and ml_result.get("phishing_probability") is not None:
        probability = ml_result["phishing_probability"]

        st.metric(
            "Phishing Probability",
            f"{probability * 100:.1f}%",
        )

        st.write(
            f"Prediction: **{ml_result.get('prediction', 'Unknown')}**"
        )
        st.caption(
            f"Model: {ml_result.get('model', 'Unknown')} | "
            f"Version: {ml_result.get('model_version', 'Unknown')}"
        )
    else:
        st.info(
            "The URL classification model is currently unavailable. "
            "Rule-based analysis can still provide findings."
        )

    st.subheader("Threat Intelligence")

    intelligence = analysis.get("threat_intelligence", [])

    if intelligence:
        for item in intelligence:
            provider = item.get("provider", "Unknown provider")
            reputation = item.get("reputation", "unknown")
            status = item.get("source_status", "unknown")

            with st.expander(f"{provider} — {reputation.upper()}"):
                st.write(f"Lookup status: {status}")
                st.write(
                    f"Indicator: {item.get('indicator_value', 'Not available')}"
                )

                if item.get("evidence"):
                    st.json(item["evidence"])
    else:
        st.info(
            "No external threat intelligence results are available. "
            "The service may be disabled or no lookup may have been required."
        )

    st.subheader("AI Security Explanation")

    ai_result = analysis.get("ai_explanation")

    if ai_result:
        explanation = ai_result.get("explanation", {})

        if isinstance(explanation, dict):
            st.markdown(
                f"**Summary:** {explanation.get('summary', 'Unavailable')}"
            )
            st.write(explanation.get("explanation", ""))

            observations = explanation.get("key_observations", [])
            if observations:
                st.markdown("**Key observations**")
                for item in observations:
                    st.markdown(f"- {item}")

            recommendations = explanation.get("recommendations", [])
            if recommendations:
                st.markdown("**Recommendations**")
                for item in recommendations:
                    st.markdown(f"- {item}")

        else:
            st.info("AI explanation is not available in the expected format.")
    else:
        st.info("AI explanation is unavailable.")

    limitations = analysis.get("limitations", [])

    if limitations:
        with st.expander("Analysis limitations"):
            for limitation in limitations:
                st.write(f"- {limitation}")

    with st.expander("Engine status"):
        st.json(analysis.get("engine_status", {}))

    st.subheader("Persistence")

    if persistence.get("success"):
        st.success("Analysis and associated records saved successfully.")

        st.caption(
            f"Database analysis ID: {persistence.get('analysis_id', 'Unknown')}"
        )

        reports = persistence.get("reports", [])

        if reports:
            st.markdown("**Generated reports**")
            for report in reports:
                if isinstance(report, dict):
                    st.write(
                        f"{report.get('report_type', 'Report').upper()}: "
                        f"{report.get('file_path', 'Path unavailable')}"
                    )
                else:
                    st.write(str(report))
    else:
        st.warning("Analysis completed, but persistence was not confirmed.")


def render_url_analysis():
    st.title("URL Analysis")
    st.markdown(
        '<p class="ps-page-description">'
        "Inspect suspicious URLs using structural detection, "
        "machine learning and optional threat intelligence."
        "</p>",
        unsafe_allow_html=True,
    )

    st.warning(
        "Do not open the suspicious URL. PhishShield analyzes the URL "
        "as text and does not need to visit it."
    )

    url = st.text_input(
        "Suspicious URL",
        placeholder="https://example.com/login",
        help="Paste the complete URL you want to analyze.",
    )

    st.caption(
        "Core analysis runs locally. If external threat intelligence is "
        "enabled, the URL may be shared with configured providers."
    )

    analyze = st.button(
        "Analyze URL",
        type="primary",
        use_container_width=True,
        disabled=not url.strip(),
    )

    if analyze:
        with st.spinner("Analyzing URL..."):
            try:
                response = AnalysisService().analyze_and_save(
                    analysis_type="url",
                    content=url.strip(),
                    generate_reports=True,
                )

                if not response.get("success"):
                    st.error(
                        response.get("message", "URL analysis failed.")
                    )
                else:
                    st.session_state.url_analysis_result = response

            except Exception as exc:
                st.error(f"URL analysis failed: {exc}")

    previous_result = st.session_state.get("url_analysis_result")

    if previous_result:
        _render_url_result(previous_result)
