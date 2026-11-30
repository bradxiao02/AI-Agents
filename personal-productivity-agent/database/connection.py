
import sqlite3
from contextlib import contextmanager

from config.settings import DATABASE_PATH


def get_connection():
    """
    Establish and return a SQLite database connection.
    """

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


@contextmanager
def get_transaction():
    """
    Provide a database connection with automatic
    transaction commit and rollback.
    """

    connection = get_connection()

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def check_database_connection():
    """
    Verify that the database is accessible.
    """

    try:
        with get_connection() as connection:
            result = connection.execute(
                "SELECT 1"
            ).fetchone()

            return result[0] == 1

    except sqlite3.Error:
        return False
