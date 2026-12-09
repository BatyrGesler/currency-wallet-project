import json

import psycopg2

CONFIG_FILE = "config.json"


class DatabaseError(Exception):
    pass




def get_connection():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            settings = json.load(f)["db"]
    except FileNotFoundError:
        raise DatabaseError("config.json not found")
    except (json.JSONDecodeError, KeyError):
        raise DatabaseError("config.json is damaged or has no 'db' section")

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


def save_rates(rate_date, rates):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT code FROM currencies")
                known = {row[0] for row in cur.fetchall()}

                cur.execute("SELECT count(*) FROM rates WHERE date = %s", (rate_date,))
                before =cur.fetchone()[0]

                rows = [(code, rate_date, rate) for code, rate in rates.items() if code in known]
                cur.executemany("INSERT INTO rates (currency_code, date, rate) VALUES (%s, %s, %s)"
                                "ON CONFLICT (currency_code, date) DO NOTHING", rows,)

                cur.execute("SELECT count(*) FROM rates WHERE date = %s", (rate_date,))
                after = cur.fetchone()[0]

        return after - before
    except psycopg2.Error as e:
        raise DatabaseError(f"Cannot save rate: {e}")
    finally:
        conn.close()


def get_history(code, days=7):
    return fetch_all(
        "SELECT date, rate FROM rates WHERE currency_code = %s ORDER BY date DESC LIMIT %s",
        (code, days),
    )


def get_currency_names():
    return dict(fetch_all("SELECT code, name FROM currencies"))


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