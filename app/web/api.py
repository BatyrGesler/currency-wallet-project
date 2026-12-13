from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from app.exceptions import AppError
from app.services.conversion import convert
from app.services.rates import load_saved_rates, load_rate_history


app = FastAPI()


@app.exception_handler(AppError)
def handle_app_error(request, error):
    return JSONResponse(status_code=503, content={"detail": str(error)})

@app.get("/rates")
def get_rates():
    rate_date, rates = load_saved_rates()
    return {"rate_date": rate_date, "base": "USD", "rates": rates}



@app.get("/convert")
def convert_amount(amount: float, from_code: str, to_code: str):
    if not 0 < amount < 1e12:
        raise HTTPException(status_code=400, detail="Amount must be a positive number")
    rate_date, rates = load_saved_rates()
    from_code, to_code = from_code.upper(), to_code.upper()
    for code in (from_code, to_code):
        if code not in rates:
            raise HTTPException(status_code=404, detail=f"Rate for {code} not found")
    result = round(convert(amount, from_code, to_code, rates), 2)
    return {"date": rate_date, "amount": amount, "from_code": from_code, "to_code": to_code, "result": result}


@app.get("/history")
def get_history(code: str, days: int = 7):
    code = code.upper()
    rows = load_rate_history(code, days)
    if not rows:
        raise HTTPException(status_code=404, detail=f"History for {code} not found")
    return {"code": code, "base": "USD", "history": [{"date": d, "rate": r} for d, r in reversed(rows)]}

