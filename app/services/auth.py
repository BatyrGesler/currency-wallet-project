import hashlib  # алгоритмы хэширования, встроенный модуль
import hmac  # безопасное сравнение хэшей
import secrets  # случайная соль

from app.repositories.users import find_user_by_login, create_user

ITERATIONS = 100_000  # сколько раз повторяется хэширование: замедляет подбор пароля
MIN_PASSWORD_LENGTH = 4  # минимальная длина пароля


def hash_password(password, salt=None):
    # Возвращает строку "соль$хэш"; если соль не передана, создаёт новую
    if salt is None:
        salt = secrets.token_hex(16)  # 32 случайных символа

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS
    ).hex()
    return f"{salt}${digest}"


def verify_password(password, stored_hash):
    # Сверяет введённый пароль с сохранённой строкой "соль$хэш"
    if "$" not in stored_hash:
        return False  # заглушка вместо хэша или повреждённая запись

    salt = stored_hash.split("$", 1)[0]  # соль - всё до первого $
    # compare_digest сравнивает без утечки по времени
    return hmac.compare_digest(hash_password(password, salt), stored_hash)


def register_user(login, password):
    # Создаёт пользователя с ролью client; возвращает False, если логин занят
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
    # Возвращает {"id", "login", "role"} при верном пароле, иначе None
    user = find_user_by_login(login.strip())  # словарь из репозитория или None
    if user is None:
        return None

    # Обращаемся к полям по имени: так понятнее и не зависит от порядка столбцов
    if not verify_password(password, user["password_hash"]):
        return None

    return {"id": user["id"], "login": user["login"], "role": user["role"]}