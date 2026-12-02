
"""PhishShield AI visual theme and design system."""

import streamlit as st


THEMES = {
    "dark": {
        "background": "#0D111B",
        "sidebar": "#111827",
        "surface": "#161E2D",
        "surface_alt": "#1D2738",
        "border": "#293449",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "primary": "#8B5CF6",
        "primary_hover": "#7C3AED",
        "secondary": "#22D3EE",
        "success": "#34D399",
        "warning": "#FBBF24",
        "danger": "#F87171",
        "input": "#111827",
    },
    "light": {
        "background": "#F5F6FA",
        "sidebar": "#FFFFFF",
        "surface": "#FFFFFF",
        "surface_alt": "#F1F0F8",
        "border": "#E2E5EF",
        "text": "#1E293B",
        "muted": "#64748B",
        "primary": "#7C3AED",
        "primary_hover": "#6D28D9",
        "secondary": "#0891B2",
        "success": "#059669",
        "warning": "#D97706",
        "danger": "#DC2626",
        "input": "#FFFFFF",
    },
}


def apply_theme(mode="dark"):
    """Apply the selected application theme."""

    palette = THEMES.get(mode, THEMES["dark"])

    css = f"""
    <style>

    :root {{
        --ps-bg: {palette["background"]};
        --ps-sidebar: {palette["sidebar"]};
        --ps-surface: {palette["surface"]};
        --ps-surface-alt: {palette["surface_alt"]};
        --ps-border: {palette["border"]};
        --ps-text: {palette["text"]};
        --ps-muted: {palette["muted"]};
        --ps-primary: {palette["primary"]};
        --ps-primary-hover: {palette["primary_hover"]};
        --ps-secondary: {palette["secondary"]};
        --ps-success: {palette["success"]};
        --ps-warning: {palette["warning"]};
        --ps-danger: {palette["danger"]};
        --ps-input: {palette["input"]};
    }}

    @import url(
        'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap'
    );

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background: var(--ps-bg);
        color: var(--ps-text);
    }}

    [data-testid="stSidebar"] {{
        background: var(--ps-sidebar);
        border-right: 1px solid var(--ps-border);
    }}

    [data-testid="stSidebar"] > div:first-child {{
        background: var(--ps-sidebar);
    }}

    .block-container {{
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1600px;
    }}

    h1, h2, h3, h4 {{
        color: var(--ps-text);
        font-weight: 700;
        letter-spacing: -0.5px;
    }}

    p, label, span {{
        color: inherit;
    }}

    [data-testid="stCaptionContainer"] {{
        color: var(--ps-muted);
    }}

    [data-testid="stMetric"] {{
        background: var(--ps-surface);
        border: 1px solid var(--ps-border);
        border-radius: 12px;
        padding: 18px;
    }}

    [data-testid="stMetricLabel"] {{
        color: var(--ps-muted);
    }}

    [data-testid="stMetricValue"] {{
        color: var(--ps-text);
    }}

    div.stButton > button,
    div.stDownloadButton > button {{
        background: var(--ps-primary);
        color: #FFFFFF;
        border: 1px solid var(--ps-primary);
        border-radius: 8px;
        min-height: 40px;
        font-weight: 600;
        transition: 0.2s ease;
    }}

    div.stButton > button:hover,
    div.stDownloadButton > button:hover {{
        background: var(--ps-primary-hover);
        border-color: var(--ps-primary-hover);
        color: #FFFFFF;
    }}

    div.stButton > button:focus,
    div.stDownloadButton > button:focus {{
        box-shadow: 0 0 0 2px var(--ps-secondary);
    }}

    input, textarea {{
        background: var(--ps-input) !important;
        color: var(--ps-text) !important;
        border-color: var(--ps-border) !important;
        border-radius: 8px !important;
    }}

    [data-testid="stSelectbox"] > div,
    [data-testid="stMultiSelect"] > div {{
        background: var(--ps-input);
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid var(--ps-border);
        border-radius: 10px;
    }}

    [data-testid="stExpander"] {{
        background: var(--ps-surface);
        border: 1px solid var(--ps-border);
        border-radius: 10px;
    }}

    hr {{
        border-color: var(--ps-border);
    }}

    .ps-brand {{
        font-size: 24px;
        font-weight: 800;
        letter-spacing: -1px;
        color: var(--ps-primary);
        margin-bottom: 2px;
    }}

    .ps-tagline {{
        color: var(--ps-muted);
        font-size: 10px;
        letter-spacing: 2px;
        font-weight: 600;
    }}

    .ps-page-description {{
        color: var(--ps-muted);
        font-size: 14px;
        margin-top: -8px;
    }}

    .ps-card {{
        background: var(--ps-surface);
        border: 1px solid var(--ps-border);
        border-radius: 12px;
        padding: 20px;
    }}

    .ps-card-title {{
        font-size: 13px;
        font-weight: 600;
        color: var(--ps-muted);
        margin-bottom: 8px;
    }}

    .ps-card-value {{
        font-size: 27px;
        font-weight: 800;
        color: var(--ps-text);
    }}

    .ps-section-title {{
        font-size: 17px;
        font-weight: 700;
        color: var(--ps-text);
        margin-bottom: 12px;
    }}

    .ps-muted {{
        color: var(--ps-muted);
    }}

    .ps-status-success {{
        color: var(--ps-success);
        font-weight: 600;
    }}

    .ps-status-warning {{
        color: var(--ps-warning);
        font-weight: 600;
    }}

    .ps-status-danger {{
        color: var(--ps-danger);
        font-weight: 600;
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}

    </style>
    """

    st.markdown(css, unsafe_allow_html=True)
