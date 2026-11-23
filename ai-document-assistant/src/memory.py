
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DATABASE_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "assistant.db"
)

MAX_MESSAGE_LENGTH = 200000
MAX_DOCUMENT_CONTENT_LENGTH = 20 * 1024 * 1024


# ==========================================
# DATABASE CONNECTION
# ==========================================

@contextmanager
def get_connection(db_path=None):
    """
    Open a database connection and always close it.

    Commits successful operations and rolls back failures.
    """

    path = Path(db_path) if db_path else DATABASE_PATH

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(path),
        timeout=10
    )

    try:

        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")

        yield connection

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ==========================================
# VALIDATION HELPERS
# ==========================================

def validate_session_id(session_id):

    if (
        not isinstance(session_id, str)
        or not session_id.strip()
        or len(session_id) > 200
    ):
        raise ValueError("Invalid session ID.")


def validate_document_id(document_id):

    if (
        not isinstance(document_id, int)
        or isinstance(document_id, bool)
        or document_id <= 0
    ):
        raise ValueError("Invalid document ID.")


def current_timestamp():

    return datetime.now(timezone.utc).isoformat()


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database(db_path=None):

    with get_connection(db_path) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                word_count INTEGER NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)

        # Safely upgrade existing databases.

        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()
        ]

        if "content" not in columns:

            connection.execute("""
                ALTER TABLE documents
                ADD COLUMN content TEXT NOT NULL DEFAULT ''
            """)

        # Improve conversation retrieval performance.

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_conversations_session_id
            ON conversations(session_id, id)
        """)

        # Improve document retrieval performance.

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_documents_filename
            ON documents(filename)
        """)


# ==========================================
# SAVE CONVERSATION MESSAGE
# ==========================================

def save_message(
    session_id,
    role,
    content,
    db_path=None
):

    validate_session_id(session_id)

    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role.")

    if (
        not isinstance(content, str)
        or not content.strip()
    ):
        raise ValueError("Message content cannot be empty.")

    if len(content) > MAX_MESSAGE_LENGTH:
        raise ValueError("Message exceeds the allowed size.")

    with get_connection(db_path) as connection:

        connection.execute("""
            INSERT INTO conversations
            (session_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            session_id,
            role,
            content,
            current_timestamp()
        ))


# ==========================================
# GET CONVERSATION HISTORY
# ==========================================

def get_history(
    session_id,
    limit=20,
    db_path=None
):

    validate_session_id(session_id)

    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or limit <= 0
    ):
        raise ValueError(
            "Limit must be a positive integer."
        )

    with get_connection(db_path) as connection:

        rows = connection.execute("""
            SELECT role, content
            FROM conversations
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (
            session_id,
            limit
        )).fetchall()

    return [
        {
            "role": role,
            "content": content
        }
        for role, content in reversed(rows)
    ]


# ==========================================
# CLEAR CONVERSATION HISTORY
# ==========================================

def clear_history(
    session_id,
    db_path=None
):

    validate_session_id(session_id)

    with get_connection(db_path) as connection:

        connection.execute(
            """
            DELETE FROM conversations
            WHERE session_id = ?
            """,
            (session_id,)
        )


# ==========================================
# SAVE DOCUMENT METADATA
# ==========================================

def save_document_metadata(
    document,
    db_path=None
):

    required = (
        "filename",
        "file_type",
        "word_count"
    )

    if not isinstance(document, dict):
        raise ValueError(
            "Document metadata must be a dictionary."
        )

    if any(key not in document for key in required):
        raise ValueError(
            "Document metadata is incomplete."
        )

    filename = document["filename"]
    file_type = document["file_type"]
    word_count = document["word_count"]
    content = document.get("content", "")

    if (
        not isinstance(filename, str)
        or not filename.strip()
        or len(filename) > 255
    ):
        raise ValueError("Invalid document filename.")

    if (
        not isinstance(file_type, str)
        or not file_type.strip()
        or len(file_type) > 10
    ):
        raise ValueError("Invalid document file type.")

    if (
        not isinstance(word_count, int)
        or isinstance(word_count, bool)
        or word_count < 0
    ):
        raise ValueError("Invalid document word count.")

    if not isinstance(content, str):
        raise ValueError("Invalid document content.")

    if len(content.encode("utf-8")) > MAX_DOCUMENT_CONTENT_LENGTH:
        raise ValueError(
            "Document content exceeds the storage limit."
        )

    with get_connection(db_path) as connection:

        connection.execute("""
            INSERT INTO documents
            (
                filename,
                file_type,
                word_count,
                uploaded_at,
                content
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            filename,
            file_type,
            word_count,
            current_timestamp(),
            content
        ))


# ==========================================
# GET ALL DOCUMENTS
# ==========================================

def get_documents(db_path=None):

    with get_connection(db_path) as connection:

        rows = connection.execute("""
            SELECT
                id,
                filename,
                file_type,
                word_count,
                uploaded_at
            FROM documents
            ORDER BY id DESC
        """).fetchall()

    return [
        {
            "id": row[0],
            "filename": row[1],
            "file_type": row[2],
            "word_count": row[3],
            "uploaded_at": row[4]
        }
        for row in rows
    ]


# ==========================================
# GET DOCUMENT BY ID
# ==========================================

def get_document_by_id(
    document_id,
    db_path=None
):

    validate_document_id(document_id)

    with get_connection(db_path) as connection:

        row = connection.execute("""
            SELECT
                id,
                filename,
                file_type,
                word_count,
                uploaded_at,
                content
            FROM documents
            WHERE id = ?
        """, (
            document_id,
        )).fetchone()

    if row is None:
        return None

    return {
        "id": row[0],
        "filename": row[1],
        "file_type": row[2],
        "word_count": row[3],
        "uploaded_at": row[4],
        "content": row[5]
    }
