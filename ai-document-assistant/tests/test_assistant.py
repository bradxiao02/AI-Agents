
import pytest

from src.assistant import select_relevant_chunks, ask_document


def test_select_relevant_chunks():
    chunks = [
        "Network security protects computer networks.",
        "Python is a programming language.",
        "Digital forensics investigates digital evidence."
    ]

    result = select_relevant_chunks(
        "Explain network security",
        chunks
    )

    assert len(result) >= 1
    assert "Network security" in result[0]


def test_empty_chunks():
    result = select_relevant_chunks(
        "Explain cybersecurity",
        []
    )

    assert result == []


def test_invalid_question():
    with pytest.raises(ValueError):
        select_relevant_chunks("", ["Sample text"])


def test_invalid_max_chunks():
    with pytest.raises(ValueError):
        select_relevant_chunks(
            "security",
            ["Network security"],
            max_chunks=0
        )


def test_ask_document_empty_question():
    with pytest.raises(ValueError):
        ask_document("", "Sample document")


def test_ask_document_empty_content():
    with pytest.raises(ValueError):
        ask_document("What is this?", "")



def test_retrieval_ranks_relevant_chunks():
    chunks = [
        "Cooking involves preparing food and recipes.",
        "Network security protects computer networks from cyber threats.",
        "Football is a popular international sport."
    ]

    result = select_relevant_chunks(
        "How does network security protect computer networks?",
        chunks
    )

    assert result[0] == chunks[1]


def test_retrieval_respects_max_chunks():
    chunks = [
        "Cybersecurity protects computer systems.",
        "Network security protects networks.",
        "Information security protects data."
    ]

    result = select_relevant_chunks(
        "security protection",
        chunks,
        max_chunks=2
    )

    assert len(result) <= 2


def test_retrieval_rejects_invalid_chunks():
    with pytest.raises(TypeError):
        select_relevant_chunks("security", "not a list")


def test_retrieval_rejects_non_string_chunk():
    with pytest.raises(TypeError):
        select_relevant_chunks("security", ["Network security", 123])
