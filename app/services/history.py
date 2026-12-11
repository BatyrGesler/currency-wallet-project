import csv  # запись и чтение CSV, встроенный модуль
import json  # чтение JSON, встроенный модуль
from pathlib import Path  # удобная работа с путями

from app.config import PROJECT_ROOT
from app.exceptions import HistoryError

HISTORY_JSON = PROJECT_ROOT / "data" / "history.json"  # основной файл истории
HISTORY_CSV = PROJECT_ROOT / "data" / "history.csv"  # плоская таблица для просмотра
CSV_HEADER = ["date", "currency_code", "rate"]  # названия колонок CSV


def read_history(path=HISTORY_JSON):
    # Читает историю {"дата": {код: курс}} и проверяет, что с файлом всё в порядке
    path = Path(path)  # принимаем и строку, и Path

    if not path.exists():
        raise HistoryError("History file not found")

    if path.stat().st_size == 0:  # файл есть, но в нём 0 байт
        raise HistoryError("History file is empty")

    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError:
        # Файл есть, но это не корректный JSON (обрезан, испорчен вручную и т.д.)
        raise HistoryError("History file is corrupted (invalid JSON)")

    if not isinstance(data, dict):  # JSON корректный, но внутри должен быть словарь
        raise HistoryError("History file has wrong structure")

    if not data:  # словарь есть, но пустой
        raise HistoryError("History file contains no data")

    return data


def compare_codes(history, known_codes):
    # Сравнивает коды валют истории с нашим справочником
    # Возвращает три списка: лишние в истории, нет в истории, общие
    first_day = next(iter(history.values()))  # список валют на каждый день одинаковый
    history_codes = set(first_day)
    known = set(known_codes)

    extra = history_codes - known  # есть в истории, но нет у нас
    missing = known - history_codes  # есть у нас, но нет в истории
    common = history_codes & known  # есть и там, и там

    return sorted(extra), sorted(missing), sorted(common)


def clean_history(history, known_codes):
    # Оставляет в истории только валюты из нашего справочника
    known = set(known_codes)
    return {
        day: {code: rate for code, rate in rates.items() if code in known}
        for day, rates in history.items()
    }


def export_csv(history, path=HISTORY_CSV):
    # Разворачивает историю в плоскую таблицу: одна строка на пару "день и валюта"
    with open(path, "w", encoding="utf-8", newline="") as file:  # newline="" нужен модулю csv
        writer = csv.writer(file)
        writer.writerow(CSV_HEADER)

        for day in sorted(history):  # дни по порядку
            for code in sorted(history[day]):  # внутри дня валюты по алфавиту
                writer.writerow([day, code, history[day][code]])


def import_csv(path=HISTORY_CSV):
    # Читает CSV обратно в структуру {"дата": {код: курс}}, как у read_history
    path = Path(path)

    if not path.exists():
        raise HistoryError("CSV file not found")

    history = {}
    try:
        with open(path, encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):  # каждая строка станет словарём по заголовкам
                history.setdefault(row["date"], {})[row["currency_code"]] = float(row["rate"])
    except (ValueError, KeyError):  # курс не число или в шапке нет нужной колонки
        raise HistoryError("CSV file has wrong structure")

    if not history:
        raise HistoryError("CSV file contains no data")

    return history