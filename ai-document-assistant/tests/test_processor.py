
import pytest

from src.processor import (
    clean_text,
    split_into_chunks,
    get_document_statistics
)


def test_clean_text():
    text = "Hello     World\n\n\nTest"

    result = clean_text(text)

    assert result == "Hello World\n\nTest"


def test_split_into_chunks():
    text = "A " * 1000

    chunks = split_into_chunks(
        text,
        chunk_size=100,
        overlap=20
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)


def test_empty_text():
    assert split_into_chunks("") == []


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        split_into_chunks("Hello", chunk_size=0)


def test_invalid_overlap():
    with pytest.raises(ValueError):
        split_into_chunks("Hello", chunk_size=100, overlap=100)


def test_document_statistics():
    text = "Hello world.\n\nThis is a test."

    stats = get_document_statistics(text)

    assert stats["word_count"] == 6
    assert stats["character_count"] == len(text)
    assert stats["paragraph_count"] == 2
