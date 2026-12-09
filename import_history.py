from currencies import NAMES
from db import save_rates, DatabaseError
from history import read_history, clean_history, HistoryError


def main():
    try:
        history = clean_history(read_history(), NAMES)
    except HistoryError as error:
        print(f"History error: {error}")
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


if __name__ == "__main__":
    main()