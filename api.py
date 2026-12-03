import requests

URL = "https://open.er-api.com/v6/latest/{base}"

HISTORY_URL = "https://api.fxratesapi.com/historical"

def get_rates(base="USD"):
    responce = requests.get(URL.format(base=base), timeout=10)
    responce.raise_for_status()
    data = responce.json()
    if data.get("result") != "success":
        raise ValueError("API returned an error")
    return data["rates"]

def get_rates_on_date(date):
    responce = requests.get(HISTORY_URL, params = {"date": date}, timeout=10)
    responce.raise_for_status()
    data = responce.json()

    if not data.get("success"):
        raise ValueError("API returned an error")
    return data["rates"]
