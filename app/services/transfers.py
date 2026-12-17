import math

from app.repositories.users import find_user_by_login
from app.repositories.wallets import get_balance, send_money
from app.services.conversion import convert
from app.services.permissions import cant, USE_WALLETS


def _ceil_cent(value):
    #округление вверх до копейки чтобы стопудов обмена хватило
    return math.ceil(value * 100) / 100


def _balances(user_id):
    return {currency: float(balance) for currency, balance in get_balance(user_id)}


def exchange_offer(balances, code, from_code, shortfall, rates):
    #сколько нужно отдать из from_code, чтобы получить shortfall в code
    available = round(balances.get(from_code, 0.0), 2)
    needed = _ceil_cent(convert(shortfall, code, from_code, rates))
    return {
        "from_code": from_code,
        "from_amount": needed,
        "received": _ceil_cent(convert(needed, from_code, code, rates)),
        "available": available,
        "enough": needed <= available,
    }


def plan_transfer(user, code, amount, rates):
    #хватает ли денег в валюте перевода ес нет варианты обмена из других валют
    cant(user, USE_WALLETS)
    balances = _balances(user["id"])
    have = round(balances.get(code, 0.0), 2)
    if have >= amount:
        return {"enough": True, "code": code, "have": have, "shortfall": 0, "options": []}

    shortfall = round(amount - have, 2)
    options = [
        exchange_offer(balances, code, other, shortfall, rates)
        for other, balance in balances.items()
        if other != code and balance > 0
    ]
    return {"enough": False, "code": code, "have": have, "shortfall": shortfall, "options": options}


def transfer_money(user, recipient_login, code, amount, rates, use_exchange=False, from_code=None):
    #перевод по логину получателя.
    #use_exchange=False: только если денег в валюте хватает.
    #use_exchange=True: обязательно указать from_code, из какой валюты менять недостачу.
    cant(user, USE_WALLETS)
    recipient = find_user_by_login(recipient_login.strip().lower())
    if recipient is None:
        raise ValueError("Recipient not found")
    if recipient["id"] == user["id"]:
        raise ValueError("You cannot send money to yourself")
    if recipient["role"] != "client":
        raise ValueError("Recipient has no wallet")

    balances = _balances(user["id"])
    have = round(balances.get(code, 0.0), 2)
    exchange = None

    if have < amount:
        if not use_exchange:
            raise ValueError(f"Not enough {code}: available {have}")
        if not from_code:
            raise ValueError("Choose the currency to exchange from (from_code)")
        if from_code == code:
            raise ValueError("Choose a different currency to exchange from")

        shortfall = round(amount - have, 2)
        offer = exchange_offer(balances, code, from_code, shortfall, rates)
        if not offer["enough"]:
            raise ValueError(
                f"Not enough {from_code}: need {offer['from_amount']}, available {offer['available']}"
            )
        exchange = {
            "from_code": from_code,
            "from_amount": offer["from_amount"],
            "received": offer["received"],
            "rate": convert(1, from_code, code, rates),
        }

    send_money(user["id"], recipient["id"], code, amount, exchange)
    return exchange