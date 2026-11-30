
from database.connection import get_transaction, get_connection


def execute_query(query, parameters=()):
    """
    Execute INSERT, UPDATE or DELETE queries.
    Returns the affected row count.
    """

    with get_transaction() as connection:

        cursor = connection.execute(
            query,
            parameters
        )

        return cursor.rowcount


def fetch_one(query, parameters=()):
    """
    Retrieve a single database record.
    """

    with get_connection() as connection:

        result = connection.execute(
            query,
            parameters
        ).fetchone()

        return dict(result) if result else None


def fetch_all(query, parameters=()):
    """
    Retrieve multiple database records.
    """

    with get_connection() as connection:

        results = connection.execute(
            query,
            parameters
        ).fetchall()

        return [dict(row) for row in results]


def get_table_counts():
    """
    Return the number of records in core tables.
    """

    tables = [
        "categories",
        "tasks",
        "goals",
        "milestones",
        "schedules",
        "conversations",
        "messages",
        "settings"
    ]

    counts = {}

    with get_connection() as connection:

        for table in tables:

            result = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()

            counts[table] = result[0]

    return counts
