import psycopg2

from app.db.connection import execute, fetch_all, get_connection
from app.exceptions import DatabaseError

ADD_MONEY = ("INSERT INTO wallets (user_id, currency_code, balance) VALUES (%s, %s, %s) "
             "ON CONFLICT (user_id, currency_code) "
             "DO UPDATE SET balance = wallets.balance + EXCLUDED.balance")

ADD_AUDIT = ("INSERT INTO audit_log (user_id, action, table_name) VALUES (%s, %s, %s) ")


def deposit(user_id, code, amount):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(ADD_MONEY, (user_id, code, amount))
                cur.execute(ADD_AUDIT, (user_id, "deposit", "wallets"))
    except psycopg2.Error as error:
        raise DatabaseError(f"Deposit failed: {error}")
    finally:
        conn.close()


def get_balance(user_id):
    return fetch_all(
        "SELECT currency_code, balance FROM v_user_balances "
        "WHERE user_id = %s ORDER BY currency_code",
        (user_id,),
    )


def exchange(user_id, from_code, to_code, amount, result, rate):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                # фор апдейт блокирует кошелёк до конца транзакции
                cur.execute(
                    "SELECT balance >= %s FROM wallets "
                    "WHERE user_id = %s AND currency_code = %s FOR UPDATE",
                    (amount, user_id, from_code),
                )
                row = cur.fetchone()
                if row is None or not row[0]:
                    raise ValueError("Not enough money")

                cur.execute(
                    "UPDATE wallets SET balance = balance - %s "
                    "WHERE user_id = %s AND currency_code = %s",
                    (amount, user_id, from_code),
                )
                cur.execute(ADD_MONEY, (user_id, to_code, result))
                cur.execute(
                    "INSERT INTO operations (user_id, from_currency, to_currency, amount, rate) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (user_id, from_code, to_code, amount, rate),
                )
                cur.execute(ADD_AUDIT, (user_id, "exchange", "operations"))
    except psycopg2.Error as error:
        raise DatabaseError(f"Exchange failed: {error}")
    finally:
        conn.close()





def take_money(cur, user_id, code, amount):
    cur.execute(
        "SELECT balance >= %s FROM wallets "
        "WHERE user_id = %s AND currency_code = %s FOR UPDATE",
        (amount, user_id, code),
    )
    row = cur.fetchone()
    if row is None or not row[0]:
        raise ValueError("Not enough money")
    cur.execute(
        "UPDATE wallets SET balance = balance - %s "
        "WHERE user_id = %s AND currency_code = %s",
        (amount, user_id, code),
    )


def send_money(sender_id, recipient_id, code, amount, exchange=None):
    # Перевод одной транзакцией.
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                if exchange is not None:
                    take_money(cur, sender_id, exchange["from_code"], exchange["from_amount"])
                    cur.execute(ADD_MONEY, (sender_id, code, exchange["received"]))
                    cur.execute(
                        "INSERT INTO operations (user_id, from_currency, to_currency, amount, rate) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (sender_id, exchange["from_code"], code, exchange["from_amount"], exchange["rate"]),
                    )
                    cur.execute(ADD_AUDIT, (sender_id, "exchange", "operations"))

                take_money(cur, sender_id, code, amount)
                cur.execute(ADD_MONEY, (recipient_id, code, amount))
                cur.execute(ADD_AUDIT, (sender_id, "transfer", "wallets"))
    except psycopg2.Error as error:
        raise DatabaseError(f"Transfer failed: {error}")
    finally:
        conn.close()