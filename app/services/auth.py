import hashlib  # хэширование
import hmac  # сравнение хэшей
import secrets  # случайная соль

from app.repositories.users import find_user_by_login, create_user, get_audit_log, update_login, update_password_hash, log_action
from app.services.permissions import can, VIEW_AUDIT
from app.exceptions import PermissionDeniedError

AUDIT_PAGE_SIZE = 20
ITERATIONS = 100_000
MIN_PASSWORD_LENGTH = 4


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS
    ).hex()
    return f"{salt}${digest}"


def verify_password(password, stored_hash):
    if "$" not in stored_hash:
        return False

    salt = stored_hash.split("$", 1)[0]  # соль - всё до первого $
    return hmac.compare_digest(hash_password(password, salt), stored_hash)


def register_user(login, password):
    login = login.strip()
    if not login or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Login must not be empty, password must have at least {MIN_PASSWORD_LENGTH} characters"
        )

    if find_user_by_login(login) is not None:
        return False

    create_user(login, hash_password(password))
    return True


def authenticate(login, password):
    user = find_user_by_login(login.strip())
    if user is None:
        return None
    if not verify_password(password, user["password_hash"]):
        return None
    if user["blocked"]:
        raise PermissionDeniedError("Account is blocked")

    log_action(user["id"], "login", "users")
    return {"id": user["id"], "login": user["login"], "role": user["role"]}


def log_register(login):
    #вызывается посл регистрации пишецся в журнал кто завел аккаунт
    user = find_user_by_login(login.strip())
    if user is not None:
        log_action(user["id"], "register", "users")

def load_audit_log(user, limit=AUDIT_PAGE_SIZE):
    can(user, VIEW_AUDIT)
    return get_audit_log(limit)


def change_user_password(user, old_password, new_password):
    if len(new_password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"New password must be at least {MIN_PASSWORD_LENGTH} characters")
    row = find_user_by_login(user["login"])
    if row is None or not verify_password(old_password, row["password_hash"]):
        raise ValueError("Wrong current password")
    update_password_hash(user["id"], hash_password(new_password))


def change_login(user, password, new_login):
    if len(new_login) < 3:
        raise ValueError("Login must be at least 3 characters")
    row = find_user_by_login(user["login"])
    if row is None or not verify_password(password, row["password_hash"]):
        raise ValueError("Wrong password")
    return update_login(user["id"], new_login)