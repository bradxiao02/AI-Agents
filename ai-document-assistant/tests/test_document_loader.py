
import pytest

from src.document_loader import load_document


def test_load_txt_document(tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text(
        "This is a document assistant test.",
        encoding="utf-8"
    )

    result = load_document(file)

    assert result["filename"] == "sample.txt"
    assert result["file_type"] == ".txt"
    assert result["word_count"] == 6
    assert "document assistant" in result["content"]


def test_missing_document():
    with pytest.raises(FileNotFoundError):
        load_document("missing.txt")


def test_unsupported_format(tmp_path):
    file = tmp_path / "sample.csv"
    file.write_text("name,age", encoding="utf-8")

    with pytest.raises(ValueError):
        load_document(file)


def test_empty_document(tmp_path):
    file = tmp_path / "empty.txt"
    file.write_text("", encoding="utf-8")

    with pytest.raises(ValueError):
        load_document(file)
