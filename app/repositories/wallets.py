import psycopg2

from app.db.connection import fetch_all, get_connection
from app.exceptions import DatabaseError
from app.repositories.users import write_audit

ADD_MONEY = ("INSERT INTO wallets (user_id, currency_code, balance) VALUES (%s, %s, %s) "
             "ON CONFLICT (user_id, currency_code) "
             "DO UPDATE SET balance = wallets.balance + EXCLUDED.balance")


def deposit(user_id, code, amount):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(ADD_MONEY, (user_id, code, amount))
                write_audit(cur, user_id, "deposit", "wallets", f"{amount} {code}")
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


def _take_money(cur, user_id, code, amount):
    # Списывает деньги, если их хватает; строка кошелька блокируется до конца транзакции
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


def exchange(user_id, from_code, to_code, amount, result, rate):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                _take_money(cur, user_id, from_code, amount)
                cur.execute(ADD_MONEY, (user_id, to_code, result))
                cur.execute(
                    "INSERT INTO operations (user_id, from_currency, to_currency, amount, rate) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (user_id, from_code, to_code, amount, rate),
                )
                write_audit(cur, user_id, "exchange", "operations",
                            f"{amount} {from_code} -> {result} {to_code}")
    except psycopg2.Error as error:
        raise DatabaseError(f"Exchange failed: {error}")
    finally:
        conn.close()


def send_money(sender_id, recipient_id, code, amount, exchange=None, details=""):
    # Перевод одной транзакцией; exchange (необязательно): сначала обмен, затем перевод
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                if exchange is not None:
                    _take_money(cur, sender_id, exchange["from_code"], exchange["from_amount"])
                    cur.execute(ADD_MONEY, (sender_id, code, exchange["received"]))
                    cur.execute(
                        "INSERT INTO operations (user_id, from_currency, to_currency, amount, rate) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (sender_id, exchange["from_code"], code, exchange["from_amount"], exchange["rate"]),
                    )
                    write_audit(cur, sender_id, "exchange", "operations",
                                f"{exchange['from_amount']} {exchange['from_code']} -> "
                                f"{exchange['received']} {code}")

                _take_money(cur, sender_id, code, amount)
                cur.execute(ADD_MONEY, (recipient_id, code, amount))
                write_audit(cur, sender_id, "transfer", "wallets", details)
    except psycopg2.Error as error:
        raise DatabaseError(f"Transfer failed: {error}")
    finally:
        conn.close()


def set_balance(admin_id, user_id, code, amount):
    # Админ выставляет баланс в точное значение; действие уходит в журнал с его логином
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO wallets (user_id, currency_code, balance) VALUES (%s, %s, %s) "
                    "ON CONFLICT (user_id, currency_code) DO UPDATE SET balance = EXCLUDED.balance",
                    (user_id, code, amount),
                )
                write_audit(cur, admin_id, "set_balance", "wallets",
                            f"user {user_id}: {amount} {code}")
    except psycopg2.Error as error:
        raise DatabaseError(f"Cannot set balance: {error}")
    finally:
        conn.close()




def get_all_balances():
    return fetch_all(
        "SELECT user_id, currency_code, balance FROM v_user_balances "
        "ORDER BY user_id, currency_code"
    )