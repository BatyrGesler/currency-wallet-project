import psycopg2

from app.config import get_db_settings
from app.exceptions import ConfigError, DatabaseError


def get_connection():
    try:
        settings = get_db_settings()
    except ConfigError as error:
        raise DatabaseError(str(error))

    try:
        return psycopg2.connect(**settings, connect_timeout=5)
    except psycopg2.Error as error:
        raise DatabaseError(f"Cannot connect to database: {error}")


def fetch_all(query, params=None):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.fetchall()
    except psycopg2.Error as error:
        raise DatabaseError(f"Query failed: {error}")
    finally:
        conn.close()


def execute(query, params=None):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.rowcount
    except psycopg2.Error as error:
        raise DatabaseError(f"Query failed: {error}")
    finally:
        conn.close()