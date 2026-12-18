import json
import math
from app.services.conversion import convert, total
from app.services.permissions import cant, USE_WALLETS
from app.repositories.wallets import get_balance, exchange, deposit
from app.clients.ai_client import ask_ai
from app.exceptions import AiError
from app.repositories.carts import save_cart, get_user_carts, get_user_cart, get_cart_items, get_marketplaces


def exchange_money(user, from_code, to_code, amount, rates):
    #обмен между кошельками возвращает, сколько получено в новой валюте
    cant(user, USE_WALLETS)
    result = round(convert(amount, from_code, to_code, rates), 2)
    exchange(user["id"], from_code, to_code, amount, result, convert(1, from_code, to_code, rates))
    return result


def create_cart(user, items, target_code, rates):
    #щитает строку каждой позиции цена * количество в валюте корзины и итог
    cant(user, USE_WALLETS)
    ready = [
        dict(item, converted=round(convert(item["amount"] * item["quantity"], item["currency"], target_code, rates), 2))
        for item in items
    ]
    cart_total = round(total([item["converted"] for item in ready]), 2)
    save_cart(user["id"], target_code, cart_total, ready)
    return ready, cart_total



def load_carts(user):
    cant(user, USE_WALLETS)
    return get_user_carts(user["id"])


def load_cart(user, cart_id):
    #возращает шапка, позиции или ноне, если корзины нет или она чужая
    cant(user, USE_WALLETS)
    header = get_user_cart(cart_id, user["id"])
    if header is None:
        return None
    return header, get_cart_items(cart_id, user["id"])
def check_budget(user, cart_total, target_code, rates):
    #скок у пользователя денег во всех кошельках в валюте корзины
    #и скок останется после покупки есл отрицательное число не хватает
    balances = get_balance(user["id"])
    money = round(total([convert(float(balance), code, target_code, rates) for code, balance in balances]), 2)
    return money, round(money - cart_total, 2)


def parse_cart_text(text, rates, marketplaces):
    #просит нейронку разобрать текст в позиции и проверяет каждую
    #marketplaces: [(id, название, валюта)]
    by_name = {name.lower(): (market_id, name) for market_id, name, _ in marketplaces}
    prompt = (
        "Turn the user's shopping list into JSON. Answer only with a JSON object "
        '{"items": [{"name": string, "amount": number, "currency": string, "marketplace": string, "quantity": integer}]}. '
        "amount is the price of ONE item, a number. "
        "quantity is how many pieces are wanted, an integer, 1 if not stated. "
        "Keep item names in the language the user wrote them, but write brand and product names "
        "in their original spelling (for example, 'логитеч' becomes 'Logitech', 'айфон' becomes 'iPhone'). "
        "Write item names in the dictionary form (nominative singular, e.g. 'мышка', not 'мышку'). "
        f"currency must be one of these codes: {', '.join(sorted(rates))}. "
        f"marketplace must be one of: {', '.join(name for _, name, _ in marketplaces)}. "
        "Skip items where the price, currency or marketplace is unclear. Do not calculate anything."
    )
    answer = ask_ai(prompt, text)
    try:
        data = json.loads(answer)["items"]
        if not isinstance(data, list):
            raise TypeError
    except (json.JSONDecodeError, KeyError, TypeError):
        raise AiError("AI returned an unexpected answer")

    items, skipped = [], []
    for row in data:
        try:
            name = str(row["name"]).strip()
            amount = float(row["amount"])
            currency = str(row["currency"]).strip().upper()
            market = by_name[str(row["marketplace"]).strip().lower()]
            quantity = int(row.get("quantity") or 1)
        except (KeyError, TypeError, ValueError):
            skipped.append(str(row))
            continue
        if (not name or not math.isfinite(amount) or amount <= 0
                or currency not in rates or not 1 <= quantity <= 10000):
            skipped.append(name or str(row))
            continue
        items.append({"marketplace_id": market[0], "marketplace": market[1], "name": name,
                      "amount": round(amount, 2), "quantity": quantity, "currency": currency})
    return items, skipped




def load_balances(user):
    cant(user, USE_WALLETS)
    return get_balance(user["id"])


def deposit_money(user, code, amount):
    cant(user, USE_WALLETS)
    deposit(user["id"], code, amount)


def load_marketplaces(user):
    cant(user, USE_WALLETS)
    return get_marketplaces()

