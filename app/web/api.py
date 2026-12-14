import secrets
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from datetime import date

from app.exceptions import AppError, PermissionDeniedError
from app.services.auth import authenticate, register_user
from app.services.conversion import convert
from app.services.rates import load_rate_history, load_saved_rates, load_rates_on_date
from app.services.wallets_cart import deposit_money, exchange_money, load_balances



app = FastAPI()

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



@app.get("/rates")
def get_rates():
    rate_date, rates = load_saved_rates()
    return {"rate_date": rate_date, "base": "USD", "rates": rates}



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


