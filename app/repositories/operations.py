from app.db.connection import execute, fetch_all

def add_operation(user_id, from_code, to_code, amount, rate):
    execute(
        "INSERT INTO operations (user_id, from_currency, to_currency, amount, rate) "
        "VALUES (%s, %s, %s, %s, %s)",
        (user_id, from_code, to_code, amount, rate),
    )

def get_all_operations():
    return fetch_all(
        "SELECT u.login, o.from_currency, o.to_currency, o.amount, o.rate "
        "FROM operations o JOIN users u ON u.id = o.user_id "
        "ORDER BY o.id DESC LIMIT 20"
    )

def get_user_operations(user_id):
    return fetch_all(
        "SELECT from_currency, to_currency, amount, rate FROM operations "
        "WHERE user_id = %s ORDER BY id DESC LIMIT 20",
        (user_id,),
    )

def get_top_users(limit=5):
    return fetch_all(
        "SELECT u.login, count(*) AS total "
        "FROM operations o JOIN users u ON u.id = o.user_id "
        "GROUP BY u.login ORDER BY total DESC, u.login LIMIT %s",
        (limit,),
    )



def get_top_currencies(limit=5):
    return fetch_all(
        "SELECT from_currency, count(*) AS total FROM operations "
        "GROUP BY from_currency ORDER BY total DESC, from_currency LIMIT %s",
        (limit,),
    )