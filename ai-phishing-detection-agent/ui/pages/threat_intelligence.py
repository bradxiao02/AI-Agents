
"""Threat intelligence workspace for PhishShield AI."""

import streamlit as st

from threat_intel.manager import threat_intel_manager


def _lookup_indicator(indicator):
    """Perform an optional external threat intelligence lookup."""

    try:
        results = threat_intel_manager.lookup(indicator)

        if hasattr(results, "model_dump"):
            return results.model_dump(mode="json")

        if isinstance(results, dict):
            return results

        return {
            "status": "completed",
            "results": results if isinstance(results, list) else [],
        }

    except Exception as exc:
        return {
            "status": "failed",
            "results": [],
            "errors": [str(exc)],
        }


def _render_lookup_results(result):
    st.subheader("Lookup Results")

    status = result.get("status", "unknown")
    st.write(f"Lookup status: **{status.upper()}**")

    results = result.get("results", [])

    if isinstance(results, dict):
        results = [results]

    if not results:
        st.info(
            "No provider results were returned. "
            "The indicator may be unknown, providers may be unavailable, "
            "or external intelligence may be disabled."
        )
        return

    for item in results:
        if not isinstance(item, dict):
            continue

        provider = item.get("provider", "Unknown provider")
        reputation = item.get("reputation", "unknown")
        confidence = item.get("confidence")
        source_status = item.get("source_status", "unknown")

        with st.expander(
            f"{provider} — {reputation.upper()}",
            expanded=True,
        ):
            st.write(f"Source status: {source_status}")

            st.write(
                f"Indicator: {item.get('indicator_value', 'Unknown')}"
            )

            if confidence is not None:
                st.metric(
                    "Provider Confidence",
                    f"{confidence * 100:.1f}%",
                )

            if item.get("from_cache"):
                st.caption("Result retrieved from local cache.")

            if item.get("evidence"):
                st.markdown("**Provider Evidence**")
                st.json(item["evidence"])

            if item.get("error"):
                st.warning(item["error"])

    errors = result.get("errors", [])

    if errors:
        st.markdown("**Provider Errors**")
        for error in errors:
            st.warning(error)


def render_threat_intelligence():
    st.title("Threat Intelligence")

    st.markdown(
        '<p class="ps-page-description">'
        "Investigate suspicious indicators using external threat "
        "intelligence providers and cached reputation data."
        "</p>",
        unsafe_allow_html=True,
    )

    enabled = getattr(threat_intel_manager, "enabled", False)

    if enabled:
        st.success("External threat intelligence is enabled.")
    else:
        st.warning(
            "External threat intelligence is disabled. "
            "Local rule-based and ML analysis can still operate."
        )

    st.subheader("Indicator Investigation")

    indicator = st.text_input(
        "Indicator",
        placeholder="https://example.com/login",
        help="Enter a URL, domain or IP address.",
    )

    st.caption(
        "External providers may receive the submitted indicator. "
        "Do not submit confidential internal URLs or sensitive indicators."
    )

    if st.button(
        "Investigate Indicator",
        type="primary",
        use_container_width=True,
        disabled=not indicator.strip(),
    ):
        with st.spinner("Checking threat intelligence providers..."):
            result = _lookup_indicator(indicator.strip())

        st.session_state.threat_intel_lookup_result = result

    previous_result = st.session_state.get(
        "threat_intel_lookup_result"
    )

    if previous_result:
        _render_lookup_results(previous_result)

    st.divider()
    st.subheader("Configured Providers")

    providers = getattr(threat_intel_manager, "providers", [])

    if isinstance(providers, dict):
        providers = list(providers.values())

    if providers:
        for provider in providers:
            name = getattr(
                provider,
                "name",
                provider.__class__.__name__,
            )

            provider_enabled = getattr(
                provider,
                "enabled",
                True,
            )

            col1, col2 = st.columns([3, 1])

            with col1:
                st.write(name)

            with col2:
                if provider_enabled:
                    st.caption("Available")
                else:
                    st.caption("Disabled")
    else:
        st.info(
            "Provider configuration is not exposed by the manager."
        )

    st.divider()

    with st.expander("Threat Intelligence Privacy"):
        st.write(
            "External reputation checks can disclose queried indicators "
            "to third-party providers. Review provider policies before "
            "enabling external lookups."
        )

        st.write(
            "Cached results are stored locally according to the "
            "configured threat intelligence cache policy."
        )
