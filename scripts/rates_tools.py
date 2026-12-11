import argparse  # разбор слова-команды из терминала
import json
import time  # пауза между запросами
from datetime import date, timedelta

from app.clients.rates_client import get_rates_on_date, get_rates_with_date
from app.exceptions import DatabaseError, HistoryError, RatesApiError
from app.repositories.rates import get_currency_names, save_rates
from app.services.history import HISTORY_JSON, clean_history, read_history

DAYS = 30  # за сколько последних дней грузим историю
PAUSE_SECONDS = 1.5  # пауза между запросами, чтобы не засыпать сервер
MAX_FAILS_IN_ROW = 3  # после стольких неудач подряд останавливаемся


def save_today():
    # Курсы на сегодня: из интернета в БД; повтор за тот же день добавит 0
    try:
        rate_date, rates = get_rates_with_date()
        added = save_rates(rate_date, rates)
        print(f"{rate_date}: added {added} rates")
    except DatabaseError as error:
        print(f"Database error: {error}")
    except RatesApiError as error:
        print(error)  # нет интернета или API вернул ошибку


def load_existing():
    # Уже сохранённая история; если файла нет или он повреждён, начинаем с пустой
    try:
        with open(HISTORY_JSON, encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def download_history(history, days=DAYS):
    # Докачивает только недостающие дни; возвращает (история, список проваленных дней)
    failed = []
    fails_in_row = 0
    today = date.today()

    for days_ago in range(1, days + 1):
        day = (today - timedelta(days=days_ago)).isoformat()

        if day in history:
            continue  # день уже сохранён, запрос не нужен

        try:
            history[day] = get_rates_on_date(day)
            print(f"{day}: ok ({len(history[day])})")
            fails_in_row = 0
        except RatesApiError as error:
            failed.append(day)
            fails_in_row += 1
            print(f"{day}: failed ({error})")
            if fails_in_row >= MAX_FAILS_IN_ROW:
                print("Too many failures in a row, stopping. Try again later.")
                break

        time.sleep(PAUSE_SECONDS)

    return history, failed


def load_history():
    # История за последние дни: из интернета в data/history.json
    history = load_existing()
    print(f"Already saved days: {len(history)}")

    history, failed = download_history(history)

    HISTORY_JSON.parent.mkdir(parents=True, exist_ok=True)  # создаёт папку data, если её нет
    with open(HISTORY_JSON, "w", encoding="utf-8") as file:
        json.dump(dict(sorted(history.items())), file, ensure_ascii=False, indent=2)

    print(f"\nSaved days: {len(history)}, failed days: {len(failed)}")
    if failed:
        print("Failed days:", ", ".join(failed))


def import_history():
    # История из data/history.json в БД
    try:
        known_codes = get_currency_names()  # справочник валют из БД
        history = clean_history(read_history(), known_codes)  # без лишних кодов
    except (HistoryError, DatabaseError) as error:
        print(f"Cannot prepare history: {error}")
        return

    total_added = 0
    try:
        for day in sorted(history):
            added = save_rates(day, history[day])
            total_added += added
            print(f"{day}: added {added}")
    except DatabaseError as error:
        print(f"Database error: {error}")
        return

    print(f"Total added: {total_added}")


COMMANDS = {
    "save": save_today,
    "load": load_history,
    "import": import_history,
}


def main():
    parser = argparse.ArgumentParser(description="Tools for exchange rates")
    parser.add_argument("command", choices=COMMANDS, help="what to do")
    args = parser.parse_args()
    COMMANDS[args.command]()


if __name__ == "__main__":
    main()