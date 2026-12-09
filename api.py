import requests
from datetime import datetime, timezone
URL = "https://open.er-api.com/v6/latest/{base}"

HISTORY_URL = "https://api.fxratesapi.com/historical"

def get_rates(base="USD"):
    return get_rates_with_date(base)[1]


def get_rates_with_date(base="USD"):
    responce = requests.get(URL.format(base=base), timeout=10)
    responce.raise_for_status()
    data = responce.json()
    if data.get("result") != "success":
        raise ValueError("API returned an error")
    rate_date = datetime.fromtimestamp(data["time_last_update_unix"], timezone.utc).date()
    return rate_date, data["rates"]