import hashlib
import hmac  # сравнение хэшей
import secrets  # случайная соль

from db import fetch_all, execute

ITERATIONS = 100_000

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)  # 32 случайных символа
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS
    ).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    if "$" not in stored:
        return False  # заглушка вместо хэша или повреждённая запись
    salt = stored.split("$", 1)[0]
    return hmac.compare_digest(hash_password(password, salt), stored)


def register_user(login, password):
    login = login.strip()
    if not login or len(password) < 4:
        raise ValueError("Login must not be empty, password must have at least 4 characters")
    if fetch_all("SELECT 1 FROM users WHERE login = %s", (login,)):
        return False
    execute(
        "INSERT INTO users (login, password_hash, role_id) "
        "VALUES (%s, %s, (SELECT id FROM roles WHERE name = 'client'))",
        (login, hash_password(password)),
    )
    return True


def authenticate(login, password):
    rows = fetch_all(
        "SELECT u.id, u.login, u.password_hash, r.name "
        "FROM users u JOIN roles r ON r.id = u.role_id WHERE u.login = %s",
        (login.strip(),),
    )
    if not rows:
        return None
    user_id, user_login, stored, role = rows[0]
    if not verify_password(password, stored):
        return None
    return {"id": user_id, "login": user_login, "role": role}