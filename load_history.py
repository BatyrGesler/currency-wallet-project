import json
import os
import time
from datetime import date, timedelta
import requests
from api import get_rates_on_date

DAYS = 30
PAUSE = 1.5
MAX_FAILS_IN_ROW = 3
OUTPUT = "data/history.json"


def load_existing():
    try:
        with open(OUTPUT, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def download_history(history, days=DAYS):
    failed = []
    fails_in_row = 0
    today = date.today()

    for i in range(1, days + 1):
        day = (today - timedelta(days=i)).isoformat()

        if day in history:
            continue
        try:
            history[day] = get_rates_on_date(day)
            print(f"{day}: ok ({len(history[day])})")
            fails_in_row = 0
        except (requests.RequestException, ValueError) as error:
            failed.append(day)
            fails_in_row += 1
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
        json.dump(dict(sorted(history.items())), f, ensure_ascii=False, indent=2)

    print(f"\nSaved days: {len(history)}, failed days: {len(failed)}")
    if failed:
        print("Failed days:", ", ".join(failed))