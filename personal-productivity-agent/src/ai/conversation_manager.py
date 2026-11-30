
from database.connection import get_connection


def create_conversation(title="New Conversation"):
    """Create and return a new conversation ID."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO conversations (title)
            VALUES (?)
            """,
            (title.strip() or "New Conversation",),
        )

        conversation_id = cursor.lastrowid
        connection.commit()

        return conversation_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_conversations():
    """Retrieve conversations, newest first."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                c.id,
                c.title,
                c.created_at,
                c.updated_at,
                COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m
                ON c.id = m.conversation_id
            GROUP BY c.id
            ORDER BY c.updated_at DESC, c.id DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_messages(conversation_id):
    """Retrieve messages belonging to a conversation."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, conversation_id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def add_message(conversation_id, role, content):
    """Save a user, assistant or system message."""

    if role not in ("user", "assistant", "system"):
        raise ValueError("Invalid message role.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content.strip()),
        )

        message_id = cursor.lastrowid

        cursor.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,),
        )

        connection.commit()

        return message_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_conversation_title(conversation_id, title):
    """Update a conversation title."""

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Conversation title cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE conversations
            SET title = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (title.strip()[:100], conversation_id),
        )

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_conversation(conversation_id):
    """Delete a conversation and its messages."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,),
        )

        deleted = cursor.rowcount > 0

        connection.commit()

        return deleted

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
