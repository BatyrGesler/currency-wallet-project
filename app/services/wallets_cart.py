from app.repositories.carts import save_cart

from app.repositories.carts import save_cart
from app.repositories.wallets import exchange
from app.services.conversion import convert, total
from app.services.permissions import cant, USE_WALLETS


def exchange_money(user, from_code, to_code, amount, rates):
    # Обмен между кошельками; возвращает, сколько получено в новой валюте
    cant(user, USE_WALLETS)
    result = round(convert(amount, from_code, to_code, rates), 2)
    exchange(user["id"], from_code, to_code, amount, result, convert(1, from_code, to_code, rates))
    return result


def create_cart(user, items, target_code, rates):
    # Считает каждую позицию в валюте корзины и итог, сохраняет корзину.
    # Возвращает (позиции с полем converted, итог)
    cant(user, USE_WALLETS)
    ready = [
        dict(item, converted=round(convert(item["amount"], item["currency"], target_code, rates), 2))
        for item in items
    ]
    cart_total = round(total([item["converted"] for item in ready]), 2)
    save_cart(user["id"], target_code, cart_total, ready)
    return ready, cart_total