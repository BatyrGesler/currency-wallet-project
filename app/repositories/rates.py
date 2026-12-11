import psycopg2

from app.db.connection import fetch_all, get_connection
from app.exceptions import DatabaseError


def save_rates(rate_date, rates):
    """Сохранить курсы в БД; возвращает, сколько новых строк добавлено"""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT code FROM currencies")
                known = {row[0] for row in cur.fetchall()}

                cur.execute("SELECT count(*) FROM rates WHERE date = %s", (rate_date,))
                before = cur.fetchone()[0]

                rows = [(code, rate_date, rate) for code, rate in rates.items() if code in known]
                cur.executemany(
                    "INSERT INTO rates (currency_code, date, rate) VALUES (%s, %s, %s) "
                    "ON CONFLICT (currency_code, date) DO NOTHING",
                    rows,
                )

                cur.execute("SELECT count(*) FROM rates WHERE date = %s", (rate_date,))
                after = cur.fetchone()[0]

        return after - before
    except psycopg2.Error as error:
        raise DatabaseError(f"Cannot save rates: {error}")
    finally:
        conn.close()


def get_latest_rates():
    """Курсы за последнюю дату в БД: (дата, {код: курс}) или None, если таблица пуста"""
    rows = fetch_all(
        "SELECT date, currency_code, rate FROM rates "
        "WHERE date = (SELECT max(date) FROM rates)"
    )
    if not rows:
        return None
    # NUMERIC приходит как Decimal, а конвертация считает во float
    return rows[0][0], {code: float(rate) for _, code, rate in rows}


def get_history(code, days=7):
    """История курсов одной валюты, новые даты первыми"""
    return fetch_all(
        "SELECT date, rate FROM rates WHERE currency_code = %s ORDER BY date DESC LIMIT %s",
        (code, days),
    )


def get_currency_names():
    """Получить словарь кодов и названий валют из базы данных"""
    return dict(fetch_all("SELECT code, name FROM currencies"))