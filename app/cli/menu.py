import math
import getpass
from app.services.conversion import convert, get_rate, convert_list, filter_rates, avg_rate, total
from app.services.auth import register_user, authenticate
from app.services.rates import load_current_rates, load_currency_names
from app.exceptions import DatabaseError, RatesUnavailableError

def ask_accurancy(question, rates):
    while True:
        code = input(f"{question}: ").strip().upper()

        if code in rates:
            return code
        print("Error: such currency not found, see the list in item 2")


def auth_menu():
    while True:
        print("\n1. Log in")
        print("2. Register")
        print("3. Exit")
        choice = input("Enter your choice: ").strip()

        if choice == "1":
            username = input("Username: ").strip().lower()
            password = getpass.getpass("Password: ")
            try:
                user = authenticate(username, password)
            except DatabaseError as error:
                print(f"Database error: {error}")
                continue
            if user is None:
                print("Wrong login or password")
            else:
                print(f"Welcome, {user['login']} ({user['role']})")
                return user
        elif choice == "2":
            username = input("New username: ").strip().lower()
            password = getpass.getpass("New password: ")
            try:
                created = register_user(username, password)
            except ValueError as error:
                print(error)
                continue
            except DatabaseError as error:
                print(f"Database error: {error}")
                continue
            if created:
                print("Registered. Now log in.")
            else:
                print("This login is already taken")

        elif choice == "3":
            return None

        else:
            print("Invalid choice")


def main_menu(user, rates, names):
    while True:
        print("\n==== Currency converter====")
        print("1. Converting")
        print("2. List of currencies")
        print("3. Quick converting")
        print("4. Search currencies")
        print("5. Exit")

        choice = input("Enter your choice: ").strip()
        if choice == "1":
            converting_menu(rates)
        elif choice == "2":
            list_currencies_menu(rates, names)
        elif choice == "3":
            quick_converting_menu(rates)
        elif choice == "4":
            search_currencies_menu(rates, names)
        elif choice == "5":
            print("Bye!")
            break
        else:
            print("\nInvalid choice")


def converting_menu(rates):
    while True:
        text = input("Enter a summ: ").strip().replace(",", ".")
        try:
            amount = float(text)
        except ValueError:
            print("Please enter a number")
            continue
        if not math.isfinite(amount):
            print("Please enter a number")
            continue
        if amount <= 0:
            print("Please enter a positive number")
            continue
        break
    from_code = ask_accurancy("From which currency do you want to convert? (Example: USD)", rates)
    to_code = ask_accurancy("To which currency do you want to convert? (Example: KZT)", rates)

    result = convert(amount, from_code, to_code, rates)

    print(f"\n{amount} {from_code} = {round(result, 2)} {to_code}")


def list_currencies_menu(rates, names):
    """Меню списка валют"""
    sort_choice = input("Sort by: 1 - code, 2 - rate (low to high), 3 - rate (high to low): ").strip()

    threshold_text = input("Show only rates above (Enter to show all): ").strip().replace(",", ".")

    shown = rates
    if threshold_text != "":
        try:
            threshold = float(threshold_text)
        except ValueError:
            threshold = None
        if threshold is None or not math.isfinite(threshold):
            print("Please enter a number, showing all currencies")
        else:
            shown = filter_rates(rates, threshold)
    items = list(shown.items())
    if sort_choice == "2":
        items = sorted(items, key=get_rate)
    elif sort_choice == "3":
        items = sorted(items, key=get_rate, reverse=True)
    else:
        items = sorted(items)
    if not items:
        print("Nothing found")
    else:
        print("№".ljust(6) + "Код".ljust(8) + "Название".ljust(34) + "Курс к USD")
        print("-" * 60)
        for num, (code, rate) in enumerate(items, start=1):
            name = names.get(code, "-")

            print(str(num).ljust(6) + code.ljust(8) + name.ljust(34) + f"{rate:.4f}")

        print("-" * 60)
        print(f"Показано: {len(items)} из {len(rates)}")
        print(f"Средний курс: {avg_rate(shown)}")


def quick_converting_menu(rates):
    parts = input("Enter amounts, then from and to (example: 10 25,5 100 usd kzt): ").split()

    if len(parts) < 3:
        print("Error: need at least 3 values, example: 100 usd kzt")
    else:
        amount_parts = parts[:-2]
        from_code, to_code = parts[-2].upper(), parts[-1].upper()
        amounts = []

        is_valid = True

        for part in amount_parts:
            part = part.replace(",", ".")

            try:
                value = float(part)
            except ValueError:
                is_valid = False
                break

            if not math.isfinite(value) or value <= 0:
                is_valid = False
                break

            amounts.append(value)

        if not is_valid:
            print("Please enter positive numbers")
        elif from_code not in rates or to_code not in rates:
            print("Error: unknown currency code")
        else:
            results = convert_list(amounts, from_code, to_code, rates)
            print()
            for amount, result in zip(amounts, results):
                print(f"{amount} {from_code} = {result} {to_code}")

            if len(amounts) > 1:
                print(f"Итого: {round(total(amounts), 2)} {from_code} = {round(total(results), 2)} {to_code}")


def search_currencies_menu(rates, names):
    query = input("Search (code or part of name): ").strip().lower()

    if query == "":
        print("Error: enter something to search")
    else:
        found = 0

        for code, rate in rates.items():
            name = names.get(code, "")

            if query in code.lower() or query in name.lower():
                print(code.ljust(8) + name.ljust(34) + f"{rate:.4f}")
                found += 1

        if found == 0:
            print("Nothing found")
        else:
            print(f"Found: {found}")


def show_rates_info(snapshot):
    # Сообщает, откуда взяты курсы
    if snapshot.source == "database":
        print(f"No internet: using saved rates from {snapshot.rate_date}")
    elif snapshot.added is None:
        print("Database unavailable, continuing without saving")
    else:
        print(f"Rates saved to database: {snapshot.added} new")


def run():
    user = auth_menu()
    if user is None:
        print("Bye!")
        return

    try:
        snapshot = load_current_rates()
    except RatesUnavailableError as error:
        print(error)
        return

    show_rates_info(snapshot)
    main_menu(user, snapshot.rates, load_currency_names())