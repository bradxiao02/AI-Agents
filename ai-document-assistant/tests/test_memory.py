
import pytest

from src.memory import (
    initialize_database,
    save_message,
    get_history,
    clear_history,
    save_document_metadata,
    get_documents
)


def test_conversation_memory(tmp_path):
    db = tmp_path / "test.db"

    initialize_database(db)

    save_message("session1", "user", "Hello", db)
    save_message("session1", "assistant", "Hi there", db)

    history = get_history("session1", db_path=db)

    assert len(history) == 2
    assert history[0]["content"] == "Hello"
    assert history[1]["content"] == "Hi there"


def test_clear_history(tmp_path):
    db = tmp_path / "test.db"

    initialize_database(db)

    save_message("session1", "user", "Hello", db)
    clear_history("session1", db)

    assert get_history("session1", db_path=db) == []


def test_save_document_metadata(tmp_path):
    db = tmp_path / "test.db"

    initialize_database(db)

    document = {
        "filename": "report.pdf",
        "file_type": ".pdf",
        "word_count": 500
    }

    save_document_metadata(document, db)

    documents = get_documents(db)

    assert len(documents) == 1
    assert documents[0]["filename"] == "report.pdf"
    assert documents[0]["word_count"] == 500


def test_invalid_message_role(tmp_path):
    db = tmp_path / "test.db"

    initialize_database(db)

    with pytest.raises(ValueError):
        save_message("session1", "invalid", "Hello", db)


def test_invalid_document_metadata(tmp_path):
    db = tmp_path / "test.db"

    initialize_database(db)

    with pytest.raises(ValueError):
        save_document_metadata({}, db)


def test_invalid_history_limit(tmp_path):
    db = tmp_path / "test.db"

    initialize_database(db)

    with pytest.raises(ValueError):
        get_history("session1", limit=0, db_path=db)



from src.memory import get_document_by_id


def test_document_content_persistence(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    document = {
        "filename": "cybersecurity_report.pdf",
        "file_type": ".pdf",
        "word_count": 500,
        "content": "This report discusses network security and digital forensics."
    }

    save_document_metadata(document, db_path)

    documents = get_documents(db_path)

    assert len(documents) == 1

    saved = get_document_by_id(documents[0]["id"], db_path)

    assert saved["filename"] == "cybersecurity_report.pdf"
    assert saved["content"] == document["content"]

