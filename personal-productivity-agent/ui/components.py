
import streamlit as st
from pathlib import Path

from config.settings import ASSETS_DIR


STYLES_PATH = Path(__file__).parent / "styles.css"


def load_styles(theme="light"):
    """Load application CSS and apply the selected theme."""

    if STYLES_PATH.exists():
        css = STYLES_PATH.read_text(encoding="utf-8")
    else:
        css = ""

    st.html(
        f"""
        <style>
        {css}
        </style>

        <div
            id="theme-controller"
            data-theme="{theme}">
        </div>
        """
    )


def render_brand():
    """Render application branding."""

    logo_path = ASSETS_DIR / "logo.png"

    if logo_path.is_file():
        import base64

        with open(logo_path, "rb") as logo_file:
            logo_data = base64.b64encode(
                logo_file.read()
            ).decode("utf-8")

        logo_html = f"""
        <img
            src="data:image/png;base64,{logo_data}"
            class="brand-logo"
            alt="Productivity Agent Logo">
        """
    else:
        logo_html = """
        <div class="brand-icon">P</div>
        """

    st.html(
        f"""
        <div class="brand-container">
            {logo_html}
            <div class="brand-text">
                <div class="brand-name">PULSE</div>
                <div class="brand-subtitle">
                    PERSONAL PRODUCTIVITY
                </div>
            </div>
        </div>
        """
    )


def render_page_header(title, subtitle=""):
    """Render a consistent page heading."""

    import html

    safe_title = html.escape(str(title))
    safe_subtitle = html.escape(str(subtitle))

    st.html(
        f"""
        <div class="page-header">
            <h1>{safe_title}</h1>
            <p>{safe_subtitle}</p>
        </div>
        """
    )


def render_metric_card(label, value, icon="", description=""):
    """Render a dashboard metric card."""

    import html

    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_icon = html.escape(str(icon))
    safe_description = html.escape(str(description))

    st.html(
        f"""
        <div class="metric-card">
            <div class="metric-top">
                <span class="metric-label">
                    {safe_label}
                </span>
                <span class="metric-icon">
                    {safe_icon}
                </span>
            </div>

            <div class="metric-value">
                {safe_value}
            </div>

            <div class="metric-description">
                {safe_description}
            </div>
        </div>
        """
    )


def render_section_title(title, action=None):
    """Render a section heading."""

    import html

    safe_title = html.escape(str(title))

    action_html = ""

    if action:
        action_html = f"""
        <span class="section-action">
            {html.escape(str(action))}
        </span>
        """

    st.html(
        f"""
        <div class="section-heading">
            <h3>{safe_title}</h3>
            {action_html}
        </div>
        """
    )


def render_empty_state(title, description):
    """Render a consistent empty-state component."""

    import html

    safe_title = html.escape(str(title))
    safe_description = html.escape(str(description))

    st.html(
        f"""
        <div class="empty-state">
            <div class="empty-state-icon">○</div>
            <h3>{safe_title}</h3>
            <p>{safe_description}</p>
        </div>
        """
    )
