
"""Bulk analysis page for PhishShield AI."""

import io

import pandas as pd
import streamlit as st

from application.service import AnalysisService


MAX_BATCH_SIZE = 100
MAX_CONTENT_LENGTH = 2_000_000


def _read_uploaded_file(uploaded_file):
    try:
        dataframe = pd.read_csv(uploaded_file)

        if dataframe.empty:
            raise ValueError("The uploaded CSV file is empty.")

        if len(dataframe) > MAX_BATCH_SIZE:
            raise ValueError(
                f"Maximum batch size is {MAX_BATCH_SIZE} records."
            )

        if "content" not in dataframe.columns:
            raise ValueError(
                "CSV must contain a column named 'content'."
            )

        dataframe = dataframe[["content"]].dropna()
        dataframe["content"] = dataframe["content"].astype(str).str.strip()
        dataframe = dataframe[dataframe["content"] != ""]

        if dataframe.empty:
            raise ValueError("No valid content records were found.")

        if dataframe["content"].str.len().max() > MAX_CONTENT_LENGTH:
            raise ValueError("A record exceeds the maximum content length.")

        return dataframe

    except pd.errors.ParserError as exc:
        raise ValueError("Could not parse the CSV file.") from exc


def _download_results(results):
    dataframe = pd.DataFrame(results)

    output = io.StringIO()
    dataframe.to_csv(output, index=False)

    return output.getvalue().encode("utf-8")


def _process_batch(dataframe, analysis_type):
    results = []
    service = AnalysisService()

    progress = st.progress(0)
    status = st.empty()

    total = len(dataframe)

    for index, row in enumerate(dataframe.itertuples(index=False), start=1):
        content = row.content

        status.write(f"Analyzing record {index} of {total}...")

        try:
            response = service.analyze_and_save(
                analysis_type=analysis_type,
                content=content,
                generate_reports=False,
            )

            analysis = response.get("analysis", {})

            results.append({
                "record_number": index,
                "content": content,
                "status": analysis.get("status", "unknown"),
                "risk_score": analysis.get("risk_score"),
                "classification": analysis.get(
                    "classification", "Unknown"
                ),
                "finding_count": len(analysis.get("findings", [])),
                "persistence_success": response.get("success", False),
                "error": "",
            })

        except Exception as exc:
            results.append({
                "record_number": index,
                "content": content,
                "status": "failed",
                "risk_score": None,
                "classification": "Unknown",
                "finding_count": 0,
                "persistence_success": False,
                "error": str(exc),
            })

        progress.progress(index / total)

    status.success("Batch processing completed.")

    return results


def render_bulk_analysis():
    st.title("Bulk Analysis")

    st.markdown(
        '<p class="ps-page-description">'
        "Analyze multiple suspicious URLs, emails or messages "
        "in a single batch."
        "</p>",
        unsafe_allow_html=True,
    )

    st.info(
        "Upload a CSV containing one record per row. "
        "Use a column named 'content'."
    )

    analysis_type = st.selectbox(
        "Analysis Type",
        options=["url", "email", "message"],
        format_func=lambda value: value.title(),
    )

    uploaded_file = st.file_uploader(
        "Upload CSV File",
        type=["csv"],
        help="Maximum 100 records per batch.",
    )

    if uploaded_file:
        try:
            dataframe = _read_uploaded_file(uploaded_file)

            st.subheader("Batch Preview")

            st.metric("Valid Records", len(dataframe))

            st.dataframe(
                dataframe.head(10),
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                f"{len(dataframe)} records ready for analysis."
            )

            if st.button(
                "Start Bulk Analysis",
                type="primary",
                use_container_width=True,
            ):
                with st.spinner("Processing batch..."):
                    results = _process_batch(
                        dataframe,
                        analysis_type,
                    )

                st.session_state.bulk_analysis_results = results

        except ValueError as exc:
            st.error(str(exc))

    results = st.session_state.get("bulk_analysis_results")

    if results:
        st.divider()
        st.subheader("Batch Results")

        results_df = pd.DataFrame(results)

        total = len(results_df)
        completed = int(
            (results_df["status"] == "completed").sum()
        )
        failed = int(
            (results_df["status"] == "failed").sum()
        )
        high_risk = int(
            (results_df["classification"] == "High Risk").sum()
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Records", total)
        col2.metric("Completed", completed)
        col3.metric("Failed", failed)
        col4.metric("High Risk", high_risk)

        st.dataframe(
            results_df.drop(columns=["content"]),
            use_container_width=True,
            hide_index=True,
        )

        with st.expander("Inspect submitted records"):
            st.dataframe(
                results_df,
                use_container_width=True,
                hide_index=True,
            )

        st.download_button(
            "Download CSV Results",
            data=_download_results(results),
            file_name="phishshield_bulk_results.csv",
            mime="text/csv",
            use_container_width=True,
        )
