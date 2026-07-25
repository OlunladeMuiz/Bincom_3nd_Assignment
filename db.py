import os
import psycopg2
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv                        

load_dotenv()


def get_connection():
    """
    Open and return a new connection to the Postgres database,
    using credentials from environment variables.
    """
    host = os.environ.get("DB_HOST")
    dbname = os.environ.get("DB_NAME")
    user = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASSWORD")
    port = os.environ.get("DB_PORT", "5432")

    if not all([host, dbname, user, password]):
        raise ConnectionError(
            "Missing DB credentials — check DB_HOST, DB_NAME, DB_USER, DB_PASSWORD env vars"
        )

    try:
        conn = psycopg2.connect(
            host=host,
            dbname=dbname,
            user=user,
            password=password,
            port=port,
        )
    except psycopg2.OperationalError as e:
        raise ConnectionError(f"Could not reach Postgres: {e}")

    return conn