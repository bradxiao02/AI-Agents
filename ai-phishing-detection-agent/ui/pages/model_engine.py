
"""Model and engine monitoring page for PhishShield AI."""

from pathlib import Path

import streamlit as st

from config.settings import BASE_DIR, OLLAMA_MODEL
from ai.ollama_client import OllamaClient
from threat_intel.manager import threat_intel_manager
from detection import rule_engine


def check_ml_models():
    artifact_dir = Path(BASE_DIR) / "ml" / "artifacts"

    models = {
        "URL Classifier": artifact_dir / "url_classifier.joblib",
        "Text Classifier": artifact_dir / "text_classifier.joblib",
    }

    return {
        name: {
            "available": path.is_file(),
            "path": str(path),
        }
        for name, path in models.items()
    }


def check_ollama():
    try:
        client = OllamaClient()
        available = client.is_available()

        return {
            "available": available,
            "model": OLLAMA_MODEL,
            "message": (
                "Ollama is reachable."
                if available
                else "Ollama is not reachable."
            ),
        }

    except Exception as exc:
        return {
            "available": False,
            "model": OLLAMA_MODEL,
            "message": str(exc),
        }


def render_engine_card(name, available, description, details=None):
    with st.container(border=True):
        col1, col2 = st.columns([3, 1])

        with col1:
            st.markdown(f"**{name}**")
            st.caption(description)

            if details:
                st.caption(details)

        with col2:
            if available:
                st.success("Available")
            else:
                st.warning("Unavailable")


def render_model_engine():
    st.title("Model & Engine")

    st.markdown(
        '<p class="ps-page-description">'
        "Monitor PhishShield AI detection components, model artifacts "
        "and local AI infrastructure."
        "</p>",
        unsafe_allow_html=True,
    )

    st.subheader("Detection Engine Health")

    render_engine_card(
        "Rule-Based Detection Engine",
        rule_engine is not None,
        "Local URL, email and message security rules.",
    )

    ml_models = check_ml_models()

    for name, details in ml_models.items():
        render_engine_card(
            name,
            details["available"],
            "Machine learning phishing classification model.",
            details["path"],
        )

    st.divider()
    st.subheader("AI Infrastructure")

    ollama = check_ollama()

    render_engine_card(
        "Ollama Local AI",
        ollama["available"],
        "Local large language model service.",
        f"Configured model: {ollama['model']}",
    )

    st.caption(ollama["message"])

    st.divider()
    st.subheader("Threat Intelligence")

    intelligence_enabled = getattr(
        threat_intel_manager,
        "enabled",
        False,
    )

    render_engine_card(
        "External Threat Intelligence",
        intelligence_enabled,
        "Optional URLhaus and VirusTotal reputation lookups.",
        "External lookups require internet connectivity and configuration.",
    )

    st.divider()
    st.subheader("Model Configuration")

    with st.container(border=True):
        st.write(f"**AI Model:** {OLLAMA_MODEL}")
        st.write("**ML Framework:** scikit-learn")
        st.write("**Model Serialization:** joblib")
        st.write("**ML Artifact Directory:** ml/artifacts/")
        st.write("**Deployment:** Local-first")

    st.divider()

    st.subheader("Operational Notes")

    st.info(
        "Missing ML artifacts mean ML predictions are unavailable. "
        "The rule-based engine can still operate independently."
    )

    st.info(
        "AI explanations are optional and must never override "
        "the rule-based or ML detection evidence."
    )

    if st.button("Refresh Engine Status", use_container_width=True):
        st.rerun()
