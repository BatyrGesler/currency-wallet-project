import json  # чтение и запись JSON-файла
import os  # работа с папками
import time  # пауза между запросами
from datetime import date, timedelta  # дата сегодня и сдвиг на несколько дней

import requests  # нужен, чтобы ловить сетевые ошибки
from api import get_rates_on_date  # получение курсов на одну дату

DAYS = 30  # за сколько последних дней грузим историю
PAUSE = 1.5  # пауза между запросами, секунды
MAX_FAILS_IN_ROW = 3  # после стольких неудач подряд останавливаемся
OUTPUT = "data/history.json"  # куда сохраняем


def load_existing():
    # Читает уже сохранённый файл; если его нет или он повреждён, возвращает пустой словарь
    try:
        with open(OUTPUT, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def download_history(history, days=DAYS):
    # history - уже имеющиеся данные {"дата": {код: курс}}; докачиваем только недостающие дни
    failed = []       # дни, которые не загрузились
    fails_in_row = 0  # счётчик неудач подряд
    today = date.today()

    for i in range(1, days + 1):
        day = (today - timedelta(days=i)).isoformat()

        if day in history:
            continue  # этот день уже есть в файле, запрос не нужен

        try:
            history[day] = get_rates_on_date(day)
            print(f"{day}: ok ({len(history[day])})")
            fails_in_row = 0  # успех обнуляет серию неудач
        except (requests.RequestException, ValueError) as error:
            failed.append(day)
            fails_in_row += 1
            # Печатаем сам текст ошибки, а не номер
            print(f"{day}: failed ({error})")
            if fails_in_row >= MAX_FAILS_IN_ROW:
                print("Too many failures in a row, stopping. Try again later.")
                break

        time.sleep(PAUSE)

    return history, failed


if __name__ == "__main__":
    history = load_existing()
    print(f"Already saved days: {len(history)}")

    history, failed = download_history(history)

    os.makedirs("data", exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        # sorted(...) сортирует дни по порядку, dict() собирает обратно в словарь
        json.dump(dict(sorted(history.items())), f, ensure_ascii=False, indent=2)

    print(f"\nSaved days: {len(history)}, failed days: {len(failed)}")
    if failed:
        print("Failed days:", ", ".join(failed))