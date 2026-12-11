from datetime import datetime, timezone  # дата обновления курсов из ответа API

import requests  # HTTP-запросы

from app.exceptions import RatesApiError

LATEST_URL = "https://open.er-api.com/v6/latest/{base}"  # курсы на сегодня
HISTORICAL_URL = "https://api.fxratesapi.com/historical"  # курсы на конкретную дату
REQUEST_TIMEOUT = 10  # сколько секунд ждать ответ сервера


def get_json(url, params=None):
    # Единая точка запроса: любые сетевые сбои превращаем в нашу RatesApiError
    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()  # ошибка, если сервер ответил 404, 500 и т.п.
        return response.json()
    except (requests.RequestException, ValueError) as error:
        raise RatesApiError(f"Cannot get rates: {error}")


def get_rates_with_date(base="USD"):
    # Возвращает пару (дата обновления курсов, словарь {код: курс})
    data = get_json(LATEST_URL.format(base=base))

    if data.get("result") != "success":
        raise RatesApiError("API returned an error")

    try:
        # time_last_update_unix - секунды; переводим в дату по UTC
        rate_date = datetime.fromtimestamp(data["time_last_update_unix"], timezone.utc).date()
        return rate_date, data["rates"]
    except KeyError:
        raise RatesApiError("API response has unexpected structure")


def get_rates_on_date(date):
    # Курсы на одну дату; date - строка вида "2026-11-01"
    data = get_json(HISTORICAL_URL, params={"date": date})

    if not data.get("success"):  # у этого API успех обозначается полем success
        raise RatesApiError("API returned an error")

    try:
        return data["rates"]
    except KeyError:
        raise RatesApiError("API response has unexpected structure")