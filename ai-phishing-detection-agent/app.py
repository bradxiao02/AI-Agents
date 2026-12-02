
"""PhishShield AI application entry point."""

import streamlit as st

from ui.styles.theme import apply_theme
from ui.components.sidebar import render_sidebar
from ui.pages.overview import render_overview
from ui.pages.email_analysis import render_email_analysis
from ui.pages.url_analysis import render_url_analysis
from ui.pages.message_analysis import render_message_analysis
from ui.pages.bulk_analysis import render_bulk_analysis
from ui.pages.analysis_history import render_analysis_history
from ui.pages.saved_reports import render_saved_reports
from ui.pages.threat_intelligence import render_threat_intelligence
from ui.pages.ioc_library import render_ioc_library
from ui.pages.model_engine import render_model_engine
from ui.pages.settings import render_settings
from ui.pages.about import render_about


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="PhishShield AI",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# SESSION INITIALIZATION
# --------------------------------------------------

if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "dark"


# --------------------------------------------------
# NAVIGATION AND THEME
# --------------------------------------------------

selected_page = render_sidebar()

if selected_page not in {
    "Overview",
    "Email Analysis",
    "URL Analysis",
    "Message Analysis",
    "Bulk Analysis",
    "Analysis History",
    "Saved Reports",
    "Threat Intelligence",
    "IOC Library",
    "Model & Engine",
    "Settings",
    "About",
}:
    selected_page = "Overview"

apply_theme(st.session_state.theme_mode)


# --------------------------------------------------
# PAGE ROUTING
# --------------------------------------------------

PAGE_DESCRIPTIONS = {
    "Overview": (
        "Security Operations Overview",
        "Monitor detection activity, risk levels and platform health.",
    ),
    "Email Analysis": (
        "Email Security Analysis",
        "Inspect email headers, content, sender details and indicators.",
    ),
    "URL Analysis": (
        "URL Security Analysis",
        "Inspect suspicious URLs and evaluate their risk.",
    ),
    "Message Analysis": (
        "Message Security Analysis",
        "Investigate suspicious messages and social engineering.",
    ),
    "Bulk Analysis": (
        "Bulk Security Analysis",
        "Process multiple suspicious items in one analysis session.",
    ),
    "Analysis History": (
        "Analysis History",
        "Search and review previously analyzed content.",
    ),
    "Saved Reports": (
        "Saved Reports",
        "Access generated PDF and JSON security reports.",
    ),
    "Threat Intelligence": (
        "Threat Intelligence",
        "Review external threat intelligence provider results.",
    ),
    "IOC Library": (
        "Indicator of Compromise Library",
        "Explore extracted URLs, domains, IP addresses and hashes.",
    ),
    "Model & Engine": (
        "Detection Engines",
        "Monitor machine learning, rules, AI and intelligence services.",
    ),
    "Settings": (
        "Application Settings",
        "Manage analysis, retention, appearance and integrations.",
    ),
    "About": (
        "About PhishShield AI",
        "Platform information, capabilities and security principles.",
    ),
}


title, description = PAGE_DESCRIPTIONS.get(
    selected_page,
    PAGE_DESCRIPTIONS["Overview"],
)

st.title(title)

st.markdown(
    f'<div class="ps-page-description">{description}</div>',
    unsafe_allow_html=True,
)

st.write("")



if selected_page == "Overview":
    render_overview()

elif selected_page == "Email Analysis":
    render_email_analysis()

elif selected_page == "URL Analysis":
    render_url_analysis()

elif selected_page == "Message Analysis":
    render_message_analysis()

elif selected_page == "Bulk Analysis":
    render_bulk_analysis()

elif selected_page == "Analysis History":
    render_analysis_history()

elif selected_page == "Saved Reports":
    render_saved_reports()

elif selected_page == "Threat Intelligence":
    render_threat_intelligence()

elif selected_page == "IOC Library":
    render_ioc_library()

elif selected_page == "Model & Engine":
    render_model_engine()

elif selected_page == "Settings":
    render_settings()

elif selected_page == "About":
    render_about()

else:
    st.info(PAGE_DESCRIPTIONS.get(selected_page, "Page under development."))