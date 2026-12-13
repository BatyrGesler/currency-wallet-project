import math
import getpass
from app.cli.special_menu import has_specials, specials_menu
from app.services.conversion import convert, get_rate, convert_list, filter_rates, avg_rate, total
from app.services.auth import register_user, authenticate
from app.services.permissions import can, USE_WALLETS
from app.exceptions import DatabaseError, PermissionDeniedError, AiError
from app.repositories.operations import add_operation, get_user_operations
from app.repositories.wallets import deposit, get_balance
from app.services.wallets_cart import exchange_money, create_cart, check_budget, parse_cart_text
from app.repositories.carts import get_marketplaces


def ask_accurancy(question, rates):
    while True:
        code = input(f"{question}: ").strip().upper()

        if code in rates:
            return code
        print("Error: such currency not found, see the list in item 2")



def ask_money():
    # пcоложительное число до копеек
    try:
        amount = round(float(input("Amount: ").replace(",", ".")), 2)
    except ValueError:
        amount = 0
    if math.isfinite(amount) and amount > 0:
        return amount
    print("Please enter a positive number")
    return None


def wallets_menu(user, rates):
    while True:
        print("\n==== Wallets ====")
        print("1. My balances")
        print("2. Deposit")
        print("3. Exchange")
        print("0. Back")
        choice = input("Enter your choice: ").strip()

        try:
            if choice == "1":
                rows = get_balance(user["id"])
                if not rows:
                    print("No wallets yet")
                for code, balance in rows:
                    print(f"{code}: {balance:.2f}")
            elif choice == "2":
                code = ask_accurancy("Currency", rates)
                amount = ask_money()
                if amount:
                    deposit(user["id"], code, amount)
                    print("Done")
            elif choice == "3":
                from_code = ask_accurancy("From", rates)
                to_code = ask_accurancy("To", rates)
                amount = ask_money()
                if amount and from_code != to_code:
                    result = exchange_money(user, from_code, to_code, amount, rates)
                    print(f"{amount} {from_code} -> {result} {to_code}")
            elif choice == "0":
                break
            else:
                print("Invalid choice")
        except (ValueError, DatabaseError, PermissionDeniedError) as error:
            print(error)




def ask_items_manually(rates, marketplaces):
    by_id = {row[0]: row for row in marketplaces}
    items = []
    while True:
        print("\nMarketplaces:")
        for market_id, market_name, market_currency in marketplaces:
            print(f"{market_id}. {market_name} ({market_currency})")
        choice = input("Marketplace number (Enter to finish): ").strip()
        if choice == "":
            break
        if not choice.isdigit() or int(choice) not in by_id:
            print("Invalid marketplace")
            continue

        market_id, market_name, market_currency = by_id[int(choice)]
        name = input("Item name: ").strip()
        if not name:
            print("Name must not be empty")
            continue
        amount = ask_money()
        if amount is None:
            continue
        currency = input(f"Currency (Enter for {market_currency}): ").strip().upper() or market_currency
        if currency not in rates:
            print("Error: unknown currency code")
            continue

        items.append({"marketplace_id": market_id, "marketplace": market_name,
                      "name": name, "amount": amount, "currency": currency})
    return items


def ask_items_by_ai(rates, marketplaces):
    text = input("Describe your purchases (what, price, currency, marketplace): ").strip()
    if not text:
        print("Nothing entered")
        return []
    try:
        items, skipped = parse_cart_text(text, rates, marketplaces)
    except AiError as error:
        print(f"AI error: {error}")
        return []

    for item in items:
        print(f"{item['marketplace']}: {item['name']} {item['amount']} {item['currency']}")
    for name in skipped:
        print(f"Skipped (unclear): {name}")
    if not items or input("Calculate and save? (y/n): ").strip().lower() != "y":
        return []
    return items


def cart_menu(user, rates):
    try:
        marketplaces = get_marketplaces()
    except DatabaseError as error:
        print(f"Database error: {error}")
        return

    target = ask_accurancy("Cart currency (total will be in it)", rates)
    mode = input("1 - enter items manually, 2 - describe in text (AI): ").strip()
    mode = input("1 - enter items manually, 2 - describe in text (AI): ").strip()
    if mode == "1":
        items = ask_items_manually(rates, marketplaces)
    elif mode == "2":
        items = ask_items_by_ai(rates, marketplaces)
    else:
        print("Invalid choice")
        return

    if not items:
        print("Cart is empty")
        return

    try:
        ready, cart_total = create_cart(user, items, target, rates)
    except PermissionDeniedError as error:
        print(f"Access denied: {error}")
        return
    except DatabaseError as error:
        print(f"Database error: {error}")
        return

    print()
    for item in ready:
        print(f"{item['marketplace']}: {item['name']} {item['amount']} {item['currency']} "
              f"= {item['converted']} {target}")
    print(f"Total: {cart_total} {target}")
    try:
        money, left = check_budget(user, cart_total, target, rates)
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    print(f"Your wallets in total: {money} {target}")
    if left > 0:
        print(f"Enough money left: {left} {target}")
    else:
        print(f"Not enough: need {-left} {target} more")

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







#-------------------------------------main menu -----------------------

def main_menu(user, rates, names):
    while True:
        print(f"\n==== Currency converter ({user['role']}) ====")
        print("1. Converting")
        print("2. List of currencies")
        print("3. Quick converting")
        print("4. Search currencies")
        print("5. My operations")
        if can(user, USE_WALLETS):
            print("6. Wallets")
            print("7. Cart")
        if has_specials(user):
            print("Type 'special' for special menu")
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
        elif choice == "6" and can(user, USE_WALLETS):
            wallets_menu(user, rates)
        elif choice == "7" and can(user, USE_WALLETS):
            cart_menu(user, rates)

        elif choice == "special" and has_specials(user):
            specials_menu(user, rates)
        elif choice == "0":
            print("Bye!")
            break
        else:
            print("\nInvalid choice")