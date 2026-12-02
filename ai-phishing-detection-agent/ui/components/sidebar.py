
"""PhishShield AI navigation sidebar."""

import streamlit as st


NAVIGATION = {
    "WORKSPACE": [
        "Overview",
        "Email Analysis",
        "URL Analysis",
        "Message Analysis",
        "Bulk Analysis",
    ],
    "INTELLIGENCE": [
        "Analysis History",
        "Saved Reports",
        "Threat Intelligence",
        "IOC Library",
    ],
    "SYSTEM": [
        "Model & Engine",
        "Settings",
        "About",
    ],
}


def render_sidebar():
    """Render the main navigation and return selected page."""

    with st.sidebar:

        st.markdown(
            """
            <div class="ps-brand">PhishShield</div>
            <div class="ps-tagline">AI THREAT INTELLIGENCE</div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")

        st.divider()

        for section, pages in NAVIGATION.items():

            st.caption(section)

            for page in pages:
                if "navigation_page" not in st.session_state:
                    st.session_state.navigation_page = "Overview"

                # Navigation is rendered as one grouped radio control below.
                pass

        all_pages = [
            page
            for pages in NAVIGATION.values()
            for page in pages
        ]

        selected_page = st.radio(
            "Navigation",
            all_pages,
            key="navigation_page",
            label_visibility="collapsed",
        )

        st.divider()

        st.caption("APPEARANCE")

        if "theme_mode" not in st.session_state:
            st.session_state.theme_mode = "dark"

        if "dark_mode_toggle" not in st.session_state:
            st.session_state.dark_mode_toggle = (
                st.session_state.theme_mode == "dark"
            )

        def update_theme():
            st.session_state.theme_mode = (
                "dark"
                if st.session_state.dark_mode_toggle
                else "light"
            )

        st.toggle(
            "Dark appearance",
            key="dark_mode_toggle",
            on_change=update_theme,
        )

        st.divider()
        return selected_page