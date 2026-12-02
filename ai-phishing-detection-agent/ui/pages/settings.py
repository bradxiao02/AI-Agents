
"""Application settings page for PhishShield AI."""

import streamlit as st

from database.connection import SessionLocal
from database.repositories.settings import (
    get_setting,
    set_setting,
)
from config.settings import DEFAULT_CONTENT_RETENTION_DAYS


def render_settings():
    st.title("Settings")

    st.markdown(
        '<p class="ps-page-description">'
        "Configure application preferences, data retention "
        "and analysis behaviour."
        "</p>",
        unsafe_allow_html=True,
    )

    # Appearance
    st.subheader("Appearance")

    current_theme = st.session_state.get("theme_mode", "dark")

    st.write(
        f"Current application theme: **{current_theme.title()}**"
    )
    st.caption(
        "Use the sidebar toggle to change the application theme."
    )

    st.divider()

    # Data retention
    st.subheader("Data Retention")

    session = SessionLocal()

    try:
        current_retention = get_setting(
            session,
            "content_retention_days",
            DEFAULT_CONTENT_RETENTION_DAYS,
        )

        try:
            current_retention = int(current_retention)
        except (TypeError, ValueError):
            current_retention = DEFAULT_CONTENT_RETENTION_DAYS

        retention_days = st.number_input(
            "Original Content Retention (Days)",
            min_value=1,
            max_value=365,
            value=max(1, min(365, current_retention)),
            help=(
                "Original submitted content is retained for this "
                "period. Analysis metadata and derived evidence "
                "are preserved."
            ),
        )

        st.caption(
            "Changing this setting affects newly created analyses. "
            "Existing expiry dates are not automatically recalculated."
        )

        if st.button(
            "Save Retention Settings",
            type="primary",
        ):
            set_setting(
                session,
                "content_retention_days",
                str(int(retention_days)),
            )
            st.success("Retention settings saved.")

    except Exception as exc:
        session.rollback()
        st.error(f"Unable to load or save settings: {exc}")

    finally:
        session.close()

    st.divider()

    # Security and privacy
    st.subheader("Security and Privacy")

    st.info(
        "PhishShield AI is designed for local-first analysis. "
        "External threat intelligence is optional."
    )

    st.warning(
        "Do not place API keys, passwords or other secrets in "
        "application settings or source code. Use environment variables."
    )

    st.divider()

    # Application information
    st.subheader("Application Information")

    st.write("**Application:** PhishShield AI")
    st.write("**Version:** 1.0.0")
    st.write("**Deployment:** Local-first")
    st.write("**Database:** SQLite")
    st.write("**Author:** bradxiao02")
