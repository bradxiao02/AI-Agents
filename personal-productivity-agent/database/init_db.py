
from database.connection import get_connection
from database.schema import initialize_schema


def initialize_database():

    connection = get_connection()

    try:

        initialize_schema(connection)

        print("Database initialized successfully.")

    finally:

        connection.close()


if __name__ == "__main__":
    initialize_database()
