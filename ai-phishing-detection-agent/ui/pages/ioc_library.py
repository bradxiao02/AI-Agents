
"""IOC Library page for PhishShield AI."""

import pandas as pd
import streamlit as st

from sqlalchemy import desc

from database.connection import SessionLocal
from database.models import Indicator, Analysis


def load_indicators(
    indicator_type="All",
    suspicious_only=False,
    search_term="",
    limit=300,
):
    session = SessionLocal()

    try:
        query = (
            session.query(Indicator, Analysis)
            .join(Analysis, Indicator.analysis_id == Analysis.id)
        )

        if indicator_type != "All":
            query = query.filter(
                Indicator.indicator_type == indicator_type.lower()
            )

        if suspicious_only:
            query = query.filter(
                Indicator.is_suspicious.is_(True)
            )

        if search_term.strip():
            query = query.filter(
                Indicator.indicator_value.ilike(
                    f"%{search_term.strip()}%"
                )
            )

        records = (
            query.order_by(desc(Indicator.created_at))
            .limit(limit)
            .all()
        )

        return [
            {
                "id": indicator.id,
                "type": indicator.indicator_type,
                "value": indicator.indicator_value,
                "normalized_value": indicator.normalized_value,
                "source": indicator.source,
                "suspicious": indicator.is_suspicious,
                "created_at": indicator.created_at,
                "analysis_id": analysis.id,
                "analysis_uuid": analysis.analysis_uuid,
            }
            for indicator, analysis in records
        ]

    finally:
        session.close()


def render_ioc_library():
    st.title("IOC Library")

    st.markdown(
        '<p class="ps-page-description">'
        "Explore indicators collected during phishing investigations. "
        "Review suspicious infrastructure and trace indicators to "
        "their originating analyses."
        "</p>",
        unsafe_allow_html=True,
    )

    st.subheader("Indicator Filters")

    col1, col2 = st.columns(2)

    with col1:
        indicator_type = st.selectbox(
            "Indicator Type",
            ["All", "URL", "Domain", "IP", "Email", "Hash"],
        )

    with col2:
        suspicious_only = st.toggle(
            "Suspicious indicators only",
            value=False,
        )

    search_term = st.text_input(
        "Search indicators",
        placeholder="Enter an IP, domain, URL or email...",
    )

    try:
        indicators = load_indicators(
            indicator_type=indicator_type,
            suspicious_only=suspicious_only,
            search_term=search_term,
        )

        if not indicators:
            st.info(
                "No indicators match your filters. "
                "Indicators are populated from completed investigations."
            )
            return

        suspicious_count = sum(
            item["suspicious"] for item in indicators
        )

        unique_types = len(
            set(item["type"] for item in indicators)
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Indicators Retrieved", len(indicators))
        col2.metric("Suspicious Indicators", suspicious_count)
        col3.metric("Indicator Types", unique_types)

        st.divider()
        st.subheader("Indicator Repository")

        dataframe = pd.DataFrame([
            {
                "Type": item["type"].upper(),
                "Indicator": item["value"],
                "Source": item["source"],
                "Suspicious": (
                    "Yes" if item["suspicious"] else "No"
                ),
                "Analysis ID": item["analysis_id"],
                "Added": item["created_at"],
            }
            for item in indicators
        ])

        st.dataframe(
            dataframe,
            use_container_width=True,
            hide_index=True,
        )

        st.download_button(
            "Export IOC Library",
            data=dataframe.to_csv(index=False).encode("utf-8"),
            file_name="phishshield_ioc_library.csv",
            mime="text/csv",
            use_container_width=True,
        )

        st.divider()
        st.subheader("Indicator Details")

        options = {
            (
                f"{item['type'].upper()} | "
                f"{item['value']} | "
                f"Analysis #{item['analysis_id']}"
            ): item
            for item in indicators
        }

        selected_label = st.selectbox(
            "Select an indicator",
            list(options.keys()),
        )

        selected = options[selected_label]

        with st.container(border=True):
            st.write(f"**Type:** {selected['type'].upper()}")
            st.write(f"**Value:** `{selected['value']}`")
            st.write(
                f"**Normalized value:** "
                f"{selected['normalized_value'] or 'Unavailable'}"
            )
            st.write(f"**Source:** {selected['source']}")
            st.write(
                f"**Suspicious:** "
                f"{'Yes' if selected['suspicious'] else 'No'}"
            )
            st.write(f"**Analysis ID:** {selected['analysis_id']}")
            st.write(
                f"**Analysis UUID:** {selected['analysis_uuid']}"
            )
            st.write(f"**Added:** {selected['created_at']}")

    except Exception as exc:
        st.error(f"Unable to load IOC library: {exc}")
