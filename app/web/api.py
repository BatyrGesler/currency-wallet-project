import secrets
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from datetime import date

from pathlib import Path
from fastapi.responses import HTMLResponse

from app.exceptions import AiError, AppError, PermissionDeniedError
from app.services.auth import authenticate, register_user, change_login, change_user_password, load_audit_log, log_register
from app.services.conversion import convert
from app.services.rates import load_rate_history, load_saved_rates, load_rates_on_date, load_currency_names
from app.services.wallets_cart import (
    deposit_money, exchange_money, load_balances,
    load_carts, load_cart, load_marketplaces, create_cart, check_budget, parse_cart_text,
)
from app.services.reports import (
    load_all_operations, load_top_users, load_spending, load_rate_stats, load_my_operations, load_top_currencies,
    load_users, change_block, change_balance,
)
from app.services.transfers import plan_transfer, transfer_money





app = FastAPI()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

INDEX_HTML = Path(__file__).with_name("index.html")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index_page():
    return INDEX_HTML.read_text(encoding="utf-8")


bearer = HTTPBearer(auto_error=False)
SESSIONS = {}  #токен - пользователь {"id", "login", "role"}  живёт пока работает сервер

class Credentials(BaseModel):
    username: str
    password: str

class DepositRequest(BaseModel):
    code: str
    amount: float


class ExchangeRequest(BaseModel):
    from_code: str
    to_code: str
    amount: float

class ChangeLoginRequest(BaseModel):
    password: str
    new_login: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

class TransferRequest(BaseModel):
    login: str
    code: str
    amount: float
    use_exchange: bool = False
    from_code: str | None = None

class CartItemIn(BaseModel):
    marketplace_id: int
    name: str
    amount: float
    currency: str
    quantity: int = 1

class CartRequest(BaseModel):
    target: str
    items: list[CartItemIn]


class CartTextRequest(BaseModel):
    text: str


class BlockRequest(BaseModel):
    blocked: bool


class BalanceRequest(BaseModel):
    code: str
    amount: float



def check_amount(amount):
    amount = round(amount, 2)
    if not 0 < amount < 1e12:
        raise HTTPException(status_code=400, detail="Amount must be a positive number")
    return amount


def check_codes(rates, *codes):
    for code in codes:
        if code not in rates:
            raise HTTPException(status_code=404, detail=f"Unknown currency: {code}")


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    #Находит пользователя по токену без токена или с чужим даёт 401
    user = SESSIONS.get(credentials.credentials) if credentials else None
    if user is None:
        raise HTTPException(status_code=401, detail="Log in first")
    return user


@app.exception_handler(AppError)
def handle_app_error(request, error):
    return JSONResponse(status_code=503, content={"detail": str(error)})

@app.exception_handler(PermissionDeniedError)
def handle_denied(request, error):
    return JSONResponse(status_code=403, content={"detail": str(error)})


@app.post("/register", status_code=201)
def register(data: Credentials):
    try:
        created = register_user(data.username.strip().lower(), data.password)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    if not created:
        raise HTTPException(status_code=409, detail="This login is already taken")
    log_register(data.username.strip().lower())
    return {"detail": "Registered, now log in"}


@app.post("/login")
def login(data: Credentials):
    user = authenticate(data.username.strip().lower(), data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Wrong login or password")
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = user
    return {"token": token, "user": user}


@app.get("/me")
def me(user: dict = Depends(current_user)):
    return user

@app.post("/me/login")
def change_my_login(data: ChangeLoginRequest, user: dict = Depends(current_user)):
    new_login = data.new_login.strip().lower()
    try:
        renamed = change_login(user, data.password, new_login)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if not renamed: raise HTTPException(status_code=409, detail="This login is already taken")

    for session in SESSIONS.values():
        if session["id"] == user["id"]: session["login"] = new_login

    return {"login": new_login}


@app.post("/me/password")
def change_my_password(data: ChangePasswordRequest, user: dict = Depends(current_user)):
    try:
        change_user_password(user, data.old_password, data.new_password)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return {"detail": "Password changed"}

# -------------------- осн функции -----------------------------
@app.get("/rates")
def get_rates():
    rate_date, rates = load_saved_rates()
    names = load_currency_names()
    return {
        "rate_date": rate_date,
        "base": "USD",
        "rates": [{"code": code, "name": names.get(code, ""), "rate": rate} for code, rate in rates.items()],
    }



@app.get("/convert")
def convert_amount(amount: float, from_code: str, to_code: str, on_date: str | None = None):
    if not 0 < amount < 1e12:
        raise HTTPException(status_code=400, detail="Amount must be a positive number")

    if on_date is None:
        rate_date, rates = load_saved_rates()
    else:
        try:
            wanted = date.fromisoformat(on_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Date must look like 2026-12-01")
        if wanted > date.today():
            raise HTTPException(status_code=400, detail="Date is in the future")
        found = load_rates_on_date(wanted)
        if found is None:
            raise HTTPException(status_code=404, detail=f"No rates on or before {on_date}")
        rate_date, rates = found

    from_code, to_code = from_code.upper(), to_code.upper()
    check_codes(rates, from_code, to_code)
    result = round(convert(amount, from_code, to_code, rates), 2)
    return {"date": rate_date, "amount": amount, "from": from_code, "to": to_code, "result": result}


@app.get("/history")
def get_history(code: str, days: int = 7):
    code = code.upper()
    rows = load_rate_history(code, days)
    if not rows:
        raise HTTPException(status_code=404, detail=f"History for {code} not found")
    return {"code": code, "base": "USD", "history": [{"date": d, "rate": r} for d, r in reversed(rows)]}

# --------------------- кошлеьки --------------------
@app.get("/wallets")
def get_wallets(user: dict = Depends(current_user)):
    return [{"currency": code, "balance": float(balance)} for code, balance in load_balances(user)]


@app.post("/wallets/deposit")
def deposit_to_wallet(data: DepositRequest, user: dict = Depends(current_user)):
    amount = check_amount(data.amount)
    code = data.code.upper()
    _, rates = load_saved_rates()
    check_codes(rates, code)
    deposit_money(user, code, amount)
    return {"detail": "Done"}


@app.post("/wallets/exchange")
def exchange_wallets(data: ExchangeRequest, user: dict = Depends(current_user)):
    amount = check_amount(data.amount)
    from_code, to_code = data.from_code.upper(), data.to_code.upper()
    if from_code == to_code:
        raise HTTPException(status_code=400, detail="Currencies must differ")
    _, rates = load_saved_rates()
    check_codes(rates, from_code, to_code)
    try:
        result = exchange_money(user, from_code, to_code, amount, rates)
    except ValueError as error:  # «Not enough money»
        raise HTTPException(status_code=400, detail=str(error))
    return {"from": from_code, "to": to_code, "amount": amount, "result": result}





# ---------------------- переводы ----------------

@app.get("/transfer/plan")
def transfer_plan(code: str, amount: float, user: dict = Depends(current_user)):
    code = code.upper()
    _, rates = load_saved_rates()
    check_codes(rates, code)
    amount = check_amount(amount)
    return plan_transfer(user, code, amount, rates)


@app.post("/transfer")
def make_transfer(data: TransferRequest, user: dict = Depends(current_user)):
    code = data.code.upper()
    from_code = data.from_code.upper() if data.from_code else None
    _, rates = load_saved_rates()
    check_codes(rates, code)
    if from_code:
        check_codes(rates, from_code)
    amount = check_amount(data.amount)
    try:
        exchange = transfer_money(user, data.login, code, amount, rates, data.use_exchange, from_code)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    if exchange is None:
        return {"detail": "Done", "exchanged": None}
    return {
        "detail": "Done",
        "exchanged": {"from": exchange["from_code"], "amount": exchange["from_amount"], "received": exchange["received"]},
    }

# ----------------------- корзина --------------------------------------




@app.get("/marketplaces")
def get_marketplaces_view(user: dict = Depends(current_user)):
    return [{"id": mid, "name": name, "currency": currency} for mid, name, currency in load_marketplaces(user)]

@app.post("/cart/parse")
def parse_cart(data: CartTextRequest, user: dict = Depends(current_user)):
    # Разбирает текст через нейросеть, ничего не сохраняет
    marketplaces = load_marketplaces(user)
    _, rates = load_saved_rates()
    try:
        items, skipped = parse_cart_text(data.text, rates, marketplaces)
    except AiError as error:
        raise HTTPException(status_code=503, detail=str(error))
    return {"items": items, "skipped": skipped}


@app.post("/cart", status_code=201)
def create_my_cart(data: CartRequest, user: dict = Depends(current_user)):
    _, rates = load_saved_rates()
    target = data.target.upper()
    check_codes(rates, target)

    known = {market_id: name for market_id, name, _ in load_marketplaces(user)}
    if not data.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    items = []
    for item in data.items:
        if item.marketplace_id not in known:
            raise HTTPException(status_code=400, detail=f"Unknown marketplace: {item.marketplace_id}")
        name = item.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Item name must not be empty")
        if not 1 <= item.quantity <= 10000:
            raise HTTPException(status_code=400, detail="Quantity must be from 1 to 10000")
        currency = item.currency.upper()
        check_codes(rates, currency)
        items.append({
            "marketplace_id": item.marketplace_id,
            "marketplace": known[item.marketplace_id],
            "name": name,
            "amount": check_amount(item.amount),
            "quantity": item.quantity,
            "currency": currency,
        })

    ready, cart_total = create_cart(user, items, target, rates)
    money, left = check_budget(user, cart_total, target, rates)
    return {
        "target": target,
        "total": cart_total,
        "items": ready,
        "wallets_total": money,
        "left": left,
    }

@app.get("/carts")
def get_my_carts(user: dict = Depends(current_user)):
    return [
        {"id": cart_id, "target": target, "total": float(cart_total)}
        for cart_id, target, cart_total in load_carts(user)
    ]
@app.get("/carts/{cart_id}")
def get_my_cart(cart_id: int, user: dict = Depends(current_user)):
    result = load_cart(user, cart_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Cart not found")
    header, items = result
    found_id, target, cart_total = header
    return {
        "id": found_id,
        "target": target,
        "total": float(cart_total),
        "items": [
            {"name": name, "marketplace": market, "currency": currency,
             "amount": float(amount), "quantity": quantity, "converted": float(converted)}
            for name, market, currency, amount, quantity, converted in items
        ],
    }



# ---------- свои операции ----------

@app.get("/operations")
def get_my_operations(user: dict = Depends(current_user)):
    return [
        {"from": from_code, "to": to_code, "amount": float(amount), "rate": float(rate)}
        for from_code, to_code, amount, rate in load_my_operations(user)
    ]


# ---------- админ и аналитик ----------

@app.get("/admin/operations")
def get_all_operations_view(user: dict = Depends(current_user)):
    return [
        {"login": login, "from": from_code, "to": to_code, "amount": float(amount), "rate": float(rate)}
        for login, from_code, to_code, amount, rate in load_all_operations(user)
    ]


@app.get("/admin/audit")
def get_audit_view(limit: int = 50, user: dict = Depends(current_user)):
    limit = min(max(limit, 1), 100000)
    return [
        {"time": str(created)[:19], "login": login or "-", "action": action, "table": table, "details": details or ""}
        for created, login, action, table, details in load_audit_log(user, limit)
    ]


@app.get("/admin/top-users")
def get_top_users_view(user: dict = Depends(current_user)):
    return [{"login": login, "count": int(count)} for login, count in load_top_users(user)]


@app.get("/admin/spending")
def get_spending_view(user: dict = Depends(current_user)):
    return [
        {"marketplace": name, "currency": currency, "spent": float(spent)}
        for name, currency, spent in load_spending(user)
    ]


@app.get("/stats/rate")
def get_rate_stats_view(code: str, user: dict = Depends(current_user)):
    stats = load_rate_stats(user, code.upper())
    if stats is None:
        raise HTTPException(status_code=404, detail="Not enough data for this currency")
    return stats



@app.get("/admin/top-currencies")
def get_top_currencies_view(user: dict = Depends(current_user)):
    return [{"code": code, "count": int(count)} for code, count in load_top_currencies(user)]






# ---------- админ: пользователи, блокировка, балансы ----------

@app.get("/admin/users")
def get_users_view(user: dict = Depends(current_user)):
    return load_users(user)


@app.post("/admin/users/{target_id}/block")
def block_user(target_id: int, data: BlockRequest, user: dict = Depends(current_user)):
    try:
        change_block(user, target_id, data.blocked)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    if data.blocked:  # сразу сбрасываем активные сессии заблокированного
        for token in [t for t, s in SESSIONS.items() if s["id"] == target_id]:
            del SESSIONS[token]
    return {"detail": "Blocked" if data.blocked else "Unblocked"}


@app.post("/admin/users/{target_id}/balance")
def set_user_balance(target_id: int, data: BalanceRequest, user: dict = Depends(current_user)):
    code = data.code.upper()
    _, rates = load_saved_rates()
    check_codes(rates, code)
    if not 0 <= data.amount < 1e12:
        raise HTTPException(status_code=400, detail="Amount must be between 0 and 1e12")
    change_balance(user, target_id, code, round(data.amount, 2))
    return {"detail": "Balance set"}



