import json
import os
import csv


HISTORY_FILE = "data/history.json"


class HistoryError(Exception):
    pass


def read_history(path=HISTORY_FILE):
    #если файла вощще нету
    if not os.path.exists(path):
        raise HistoryError("History file not found")

    #если файл пустой - размер 0 байт
    if os.path.getsize(path) == 0:
        raise HistoryError("History file is empty")

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        # если Mr Джейсон неправильно записан или не поврежден
        raise HistoryError("History file is corrupted (invalid JSON)")

    # проверяет что в Mr Джейсоне словарь а не чето левое
    if not isinstance(data, dict):
        raise HistoryError("History file has wrong structure")

    # дикт пустой
    if not data:
        raise HistoryError("History file contains no data")

    return data


def compare_codes(history, known_codes):

    first_day = next(iter(history.values()))
    history_codes = set(first_day)

    known = set(known_codes)

    extra = history_codes - known
    missing = known - history_codes
    common = history_codes & known

    return sorted(extra), sorted(missing), sorted(common)


def clean_history(history, known_codes):
    known = set(known_codes)
    return {
        day: {code: rate for code, rate in rates.items() if code in known}
        for day, rates in history.items()
    }

def export_csv(history, path="data/history.csv"):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "currency_code", "rate"])

        for day in sorted(history):
            for code in sorted(history[day]):
                writer.writerow([day, code, history[day][code]])


def import_csv(path="data/history.csv"):

    if not os.path.exists(path):
        raise HistoryError("CSV file not found")
    history = {}
    try:
        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                history.setdefault(row["date"], {})[row["currency_code"]] = float(row["rate"])
    except (ValueError, KeyError):
        raise HistoryError("CSV file has wrong structure")
    if not history:
        raise HistoryError("CSV file contains no data")

    return history

