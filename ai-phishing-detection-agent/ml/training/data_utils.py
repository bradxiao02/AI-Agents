
"""Utilities for loading and validating labelled ML datasets."""

import pandas as pd


LABEL_MAP = {
    "phishing": 1,
    "malicious": 1,
    "1": 1,
    "legitimate": 0,
    "benign": 0,
    "0": 0,
}


def load_labeled_dataset(
    file_path: str,
    content_column: str,
) -> tuple[list[str], list[int]]:
    try:
        dataframe = pd.read_csv(file_path)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        ) from exc

    required_columns = {content_column, "label"}

    if not required_columns.issubset(dataframe.columns):
        raise ValueError(
            f"Dataset must contain columns: {required_columns}"
        )

    dataframe = dataframe.dropna(
        subset=[content_column, "label"]
    )

    contents = dataframe[content_column].astype(str).str.strip()
    raw_labels = (
        dataframe["label"].astype(str).str.strip().str.lower()
    )

    valid_rows = contents.ne("")
    contents = contents[valid_rows]
    raw_labels = raw_labels[valid_rows]

    unknown_labels = set(raw_labels.unique()) - set(LABEL_MAP)

    if unknown_labels:
        raise ValueError(
            f"Unsupported labels found: {unknown_labels}"
        )

    labels = raw_labels.map(LABEL_MAP).astype(int).tolist()

    if len(set(labels)) != 2:
        raise ValueError(
            "Training requires both phishing and legitimate samples."
        )

    label_counts = pd.Series(labels).value_counts()

    if len(label_counts) != 2 or label_counts.min() < 2:
        raise ValueError(
            "Each class must contain at least two samples."
        )

    return contents.tolist(), labels
