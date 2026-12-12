from app.exceptions import DatabaseError, PermissionDeniedError
from app.repositories.operations import get_all_operations, get_top_users
from app.repositories.rates import get_history
from app.services.auth import load_audit_log
from app.services.conversion import total
from app.services.permissions import can, VIEW_AUDIT, VIEW_STATS
from app.repositories.carts import get_spending_by_marketplace



def has_specials(user):
    return can(user, VIEW_STATS) or can(user, VIEW_AUDIT)

def statistics_menu(rates):
    from app.cli.menu import ask_accurancy
    code = ask_accurancy("Currency code", rates)
    try:
        rows = get_history(code, 30)
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    if len(rows) < 8:
        print("Not enough data")
        return

    values = [float(rate) for _, rate in rows]

    print(f"\n{code} to USD, last 7 records:")
    for day, rate in reversed(rows[:7]):
        print(f"{day}  {rate:.4f}")

    print(f"Average for 7 records: {total(values[:7]) / 7:.4f}")
    print(f"Average for {len(values)} records: {total(values) / len(values):.4f}")

    change = (values[0] - values[7]) / values[7] * 100
    print(f"Change for a week: {change:+.2f}%")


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


def top_users_menu():
    try:
        rows = get_top_users()
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    if not rows:
        print("No operations yet")
    for place, (login, count) in enumerate(rows, start=1):
        print(f"{place}. {login}: {count}")


def spending_menu():
    try:
        rows = get_spending_by_marketplace()
    except DatabaseError as error:
        print(f"Database error: {error}")
        return
    if not rows:
        print("No purchases yet")
    for name, currency, spent in rows:
        print(name.ljust(16) + f"{spent:.2f} {currency}")







#============================ menu spec-----------------------------------------------


def specials_menu(user, rates):
    #нужное право название и чо запустить
    items = [
        (VIEW_STATS, "Statistics", lambda: statistics_menu(rates)),
        (VIEW_AUDIT, "Audit log", lambda: audit_log_menu(user)),
        (VIEW_AUDIT, "All operations", operations_menu),
        (VIEW_STATS, "Top users", top_users_menu),
        (VIEW_STATS, "Spending by marketplace", spending_menu),
    ]
    #только точто разрешено роли номера
    available = [(title, action) for need, title, action in items if can(user, need)]

    while True:
        print("\n==== Special ====")
        for number, (title, _) in enumerate(available, start=1):
            print(f"{number}. {title}")
        print("0. Back")

        choice = input("Enter your choice: ").strip()
        if choice == "0":
            break
        if choice.isdigit() and 1 <= int(choice) <= len(available):
            available[int(choice) - 1][1]()
        else:
            print("\nInvalid choice")