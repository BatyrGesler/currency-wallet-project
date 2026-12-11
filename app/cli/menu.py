import math
import getpass
from app.services.conversion import convert, get_rate, convert_list, filter_rates, avg_rate, total
from app.services.rates import load_current_rates, load_currency_names
from app.services.auth import register_user, authenticate, load_audit_log
from app.services.permissions import can, VIEW_AUDIT
from app.exceptions import DatabaseError, RatesUnavailableError, PermissionDeniedError
from app.repositories.operations import add_operation, get_all_operations, get_user_operations
from app.repositories.rates import get_history
from app.services.permissions import VIEW_STATS

def ask_accurancy(question, rates):
    while True:
        code = input(f"{question}: ").strip().upper()

        if code in rates:
            return code
        print("Error: such currency not found, see the list in item 2")

def statistics_menu(rates):
    code = ask_accurancy("Currency code", rates)
    try:
        rows = get_history(code, 30)  # (дата, курс), новые первыми
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    if len(rows) < 8:
        print("Not enough data")
        return

    values = [rate for _, rate in rows]

    print(f"\n{code} to USD, last 7 records:")
    for day, rate in reversed(rows[:7]):
        print(f"{day}  {rate:.4f}")

    print(f"Average for 7 records: {total(values[:7]) / 7:.4f}")
    print(f"Average for {len(values)} records: {total(values) / len(values):.4f}")

    change = (values[0] - values[7]) / values[7] * 100
    print(f"Change for a week: {change:+.2f}%")


def my_operations_menu(user):
    try:
        rows = get_user_operations(user["id"])
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    if not rows:
        print("No operations yet")
    for from_code, to_code, amount, rate in rows:
        print(f"{amount} {from_code} -> {to_code}, rate {rate}")

def save_operation(user, from_code, to_code, amount, rates):
    try:
        add_operation(user["id"], from_code, to_code, amount, convert(1, from_code, to_code, rates))
    except DatabaseError as error:
        print(f"Operation not saved: {error}")

def operations_menu():
    try:
        rows = get_all_operations()
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    if not rows:
        print("No operations yet")
    for login, from_code, to_code, amount, rate in rows:
        print(f"{login}: {amount} {from_code} -> {to_code}, rate {rate}")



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


def admin_menu(user):
    while True:
        print("\n==== Admin ====")
        print("1. Audit log")
        print("2. All operations")
        print("0. Back")

        choice = input("Enter your choice: ").strip()
        if choice == "1":
            audit_log_menu(user)
        elif choice == "2":
            operations_menu()
        elif choice == "0":
            break
        else:
            print("\nInvalid choice")


def main_menu(user, rates, names):
    while True:
        print(f"\n==== Currency converter ({user['role']}) ====")
        print("1. Converting")
        print("2. List of currencies")
        print("3. Quick converting")
        print("4. Search currencies")
        print("5. My operations")

        if can(user, VIEW_STATS):
            print("6. Statistics")

        if can(user, VIEW_AUDIT):
            print("Type 'admin' for admin menu")
        print("0. Exit")

        choice = input("Enter your choice: ").strip().lower()
        if choice == "1":
            converting_menu(user, rates)
        elif choice == "2":
            list_currencies_menu(rates, names)
        elif choice == "3":
            quick_converting_menu(rates)
        elif choice == "4":
            search_currencies_menu(rates, names)
        elif choice == "5":
            my_operations_menu(user)


        elif choice == "6" and can(user, VIEW_STATS):
            statistics_menu(rates)


        elif choice == "admin" and can(user, VIEW_AUDIT):
            admin_menu(user)
        elif choice == "0":
            print("Bye!")
            break
        else:
            print("\nInvalid choice")


def converting_menu(user, rates):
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
    save_operation(user, from_code, to_code, amount, rates)


def list_currencies_menu(rates, names):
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

def audit_log_menu(user):
    try:
        rows = load_audit_log(user)
    except PermissionDeniedError as error:
        print(f"Access denied: {error}")
        return
    except DatabaseError as error:
        print(f"Database error: {error}")
        return

    if not rows:
        print("Audit log is empty")
        return

    print("Time".ljust(22) + "User".ljust(16) + "Action".ljust(24) + "Table")
    print("-" * 70)
    for created_at, login, action, table_name in rows:
        print(str(created_at)[:19].ljust(22) + (login or "-").ljust(16) + action.ljust(24) + table_name)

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

