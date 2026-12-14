from dataclasses import dataclass

from app.clients.rates_client import get_rates_with_date
from app.currency_names import NAMES
from app.exceptions import DatabaseError, RatesApiError, RatesUnavailableError
from app.repositories.rates import get_latest_rates, save_rates, get_currency_names, get_history, get_rates_for_date


@dataclass
class RatesSnapshot:
    rate_date: object  # дата курсов
    rates: dict  # {код: курс к USD}
    source: str  # "api" или "database"
    added: int | None  # сколько новых курсов записано; None, если БД недоступна


def load_current_rates():
    #хвтает свежие курсы из API и сохраняет их в БД.
    #есл интернета нет, использует последние сохранённые в БД.
    try:
        rate_date, rates = get_rates_with_date()
    except RatesApiError:
        try:
            saved = get_latest_rates()
        except DatabaseError:
            saved = None

        if saved is None:
            raise RatesUnavailableError("No internet and no saved rates in the database")
        return RatesSnapshot(saved[0], saved[1], "database", None)

    try:
        added = save_rates(rate_date, rates)
    except DatabaseError:
        added = None  # работаем дальше, просто без записи в БД

    return RatesSnapshot(rate_date, rates, "api", added)



def load_currency_names():
    try:
        return get_currency_names()
    except DatabaseError:
        return NAMES


def load_saved_rates():
    saved = get_latest_rates()
    if saved is None:
        raise RatesUnavailableError("No saved rates in the database")
    return saved


def load_rate_history(code, days):
    return [(day, float(rate)) for day, rate in get_history(code, days)]

def load_rates_on_date(rate_date):
    #за последнюю дату не позже указанной либо None
    return get_rates_for_date(rate_date)