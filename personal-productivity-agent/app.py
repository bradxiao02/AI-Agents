
import streamlit as st

from config.settings import APP_NAME, APP_VERSION

from database.init_db import initialize_database

from ui.components import (
    load_styles,
    render_brand,
)

from ui.dashboard import render_dashboard
from ui.tasks import render_tasks_page
from ui.components import render_page_header
from ui.ai_planner import render_ai_planner
from ui.ai_assistant import render_ai_assistant
from ui.calendar import render_calendar_page
from ui.goals import render_goals_page
from ui.analytics import render_analytics_page
from ui.reminders import render_reminders_page

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon="P",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# SESSION STATE
# ==========================================

if "theme" not in st.session_state:
    st.session_state.theme = "light"

if "navigation" not in st.session_state:
    st.session_state.navigation = "Overview"


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

try:
    initialize_database()

except Exception as error:
    st.error(f"Application initialization failed: {error}")
    st.stop()


# ==========================================
# GLOBAL STYLES
# ==========================================

load_styles(st.session_state.theme)


# ==========================================
# SETTINGS PAGE
# ==========================================

def render_settings_page():

    render_page_header(
        "Settings",
        "Personalize your productivity workspace."
    )

    st.subheader("Appearance")

    st.write(
        "Customize the visual appearance of your workspace."
    )

    current_theme = st.session_state.theme

    selected_theme = st.selectbox(
        "Application theme",
        ["Light", "Dark"],
        index=0 if current_theme == "light" else 1,
        key="settings_theme",
    )

    new_theme = selected_theme.lower()

    if new_theme != current_theme:
        st.session_state.theme = new_theme
        st.rerun()

    st.caption(
        "Your appearance preference applies across the entire application."
    )

    st.divider()

    st.subheader("Application information")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Application name**")
        st.write(APP_NAME)

    with col2:
        st.write("**Version**")
        st.write(APP_VERSION)

    st.divider()

    st.subheader("Workspace")

    st.write("Personal Productivity Agent")
    st.caption(
        "An intelligent workspace for organizing tasks, "
        "planning activities and tracking productivity."
    )


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    render_brand()

    st.markdown("")

    st.caption("WORKSPACE")

    navigation_items = [
    "Overview",
    "Reminders",
    "My Tasks",
    "My Calendar",
    "AI Planner",
    "Goals",
    "Analytics",
    "AI Assistant",
    "Settings",
]

    selected_page = st.radio(
        "Navigation",
        navigation_items,
        index=(
            navigation_items.index(st.session_state.navigation)
            if st.session_state.navigation in navigation_items
            else 0
        ),
        label_visibility="collapsed",
        key="main_navigation",
    )

    st.session_state.navigation = selected_page

    st.markdown("---")

    st.markdown(
        f"""
        <div style="
            font-size:11px;
            color:var(--text-secondary);
            padding:8px 3px;
        ">
            Personal Productivity Agent<br>
            Version {APP_VERSION}<br><br>
            Intelligent workspace
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# MAIN CONTENT
# ==========================================

if selected_page == "Overview":

    render_dashboard()

elif selected_page == "Reminders":
    render_reminders_page()

elif selected_page == "My Tasks":

    render_tasks_page()


elif selected_page == "My Calendar":

    render_calendar_page()


elif selected_page == "AI Planner":

    render_ai_planner()


elif selected_page == "Goals":

    render_goals_page()


elif selected_page == "Analytics":
    render_analytics_page()


elif selected_page == "AI Assistant":

    render_ai_assistant()


elif selected_page == "Settings":

    render_settings_page()
