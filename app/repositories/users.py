from psycopg2 import errors as pg_errors

from app.db.connection import fetch_all, get_connection, execute

def find_user_by_login(login):
    rows = fetch_all(
        "SELECT u.id, u.login, u.password_hash, r.name, u.blocked "
        "FROM users u JOIN roles r ON r.id = u.role_id WHERE u.login = %s",
        (login.strip(),),
    )
    if not rows:
        return None
    user_id, user_login, password_hash, role, blocked = rows[0]
    return {
        "id": user_id,
        "login": user_login,
        "password_hash": password_hash,
        "role": role,
        "blocked": blocked,
    }



def create_user(login, password_hash):
    execute(
        "INSERT INTO users (login, password_hash, role_id) "
        "VALUES (%s, %s, (SELECT id FROM roles WHERE name = 'client'))",
        (login, password_hash),
    )



def get_audit_log(limit):
    return fetch_all(
        "SELECT a.created_at, u.login, a.action, a.table_name, a.details "
        "FROM audit_log a LEFT JOIN users u ON u.id = a.user_id "
        "ORDER BY a.created_at DESC LIMIT %s",
        (limit,),
    )


def update_login(user_id, new_login):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE users SET login = %s WHERE id = %s", (new_login, user_id))
        return True
    except pg_errors.UniqueViolation:
        return False
    finally:
        conn.close()


def update_password_hash(user_id, password_hash):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE users SET password_hash = %s WHERE id = %s", (password_hash, user_id))
    finally:
        conn.close()




def write_audit(cur, user_id, action, table_name, details=None):
    cur.execute(
        "INSERT INTO audit_log (user_id, action, table_name, details) VALUES (%s, %s, %s, %s)",
        (user_id, action, table_name, details),
    )



def log_action(user_id, action, table_name, details=None):
    #запись в журнал отдельной транзакцией вход регистрация действия админа
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                write_audit(cur, user_id, action, table_name, details)
    finally:
        conn.close()


def get_all_users():
    return fetch_all(
        "SELECT u.id, u.login, r.name, u.blocked FROM users u "
        "JOIN roles r ON r.id = u.role_id ORDER BY u.id"
    )


def set_blocked(user_id, blocked):
    execute("UPDATE users SET blocked = %s WHERE id = %s", (blocked, user_id))