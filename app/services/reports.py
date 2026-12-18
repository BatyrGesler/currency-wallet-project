from app.repositories.carts import get_spending_by_marketplace
from app.repositories.operations import get_all_operations, get_top_users, get_user_operations, get_top_currencies
from app.repositories.rates import get_history
from app.repositories.users import get_all_users, set_blocked, log_action
from app.repositories.wallets import get_all_balances, set_balance
from app.services.conversion import total
from app.services.permissions import cant, VIEW_AUDIT, VIEW_STATS, MANAGE_USERS
from app.repositories.carts import get_spending_by_marketplace
from app.repositories.rates import get_history
from app.services.conversion import total
from app.services.permissions import cant, VIEW_AUDIT, VIEW_STATS
from app.repositories.operations import get_all_operations, get_top_users, get_user_operations, get_top_currencies

def load_all_operations(user):
    cant(user, VIEW_AUDIT)
    return get_all_operations()


def load_top_users(user):
    cant(user, VIEW_STATS)
    return get_top_users()


def load_spending(user):
    cant(user, VIEW_STATS)
    return get_spending_by_marketplace()


def load_rate_stats(user, code):
    #статистика курса за последние 30 записей; None, если данных меньше 8
    cant(user, VIEW_STATS)
    rows = get_history(code, 30)  # новые даты первыми
    if len(rows) < 8:
        return None

    values = [float(rate) for _, rate in rows]
    return {
        "code": code,
        "last7": [(str(day), float(rate)) for day, rate in rows[:7]],
        "avg7": round(total(values[:7]) / 7, 4),
        "avg_all": round(total(values) / len(values), 4),
        "count": len(values),
        "week_change": round((values[0] - values[7]) / values[7] * 100, 2),
    }


def load_my_operations(user):
    return get_user_operations(user["id"])

def load_top_currencies(user, limit=5):
    cant(user, VIEW_STATS)
    return get_top_currencies(limit)


def load_users(user):
    # Все пользователи с балансами: только для админа
    cant(user, MANAGE_USERS)
    balances = {}
    for user_id, code, balance in get_all_balances():
        balances.setdefault(user_id, []).append({"currency": code, "balance": float(balance)})
    return [
        {"id": uid, "login": login, "role": role, "blocked": blocked, "balances": balances.get(uid, [])}
        for uid, login, role, blocked in get_all_users()
    ]


def change_block(user, target_id, blocked):
    cant(user, MANAGE_USERS)
    if target_id == user["id"]:
        raise ValueError("You cannot block yourself")
    set_blocked(target_id, blocked)
    log_action(user["id"], "block" if blocked else "unblock", "users", f"user {target_id}")


def change_balance(user, target_id, code, amount):
    cant(user, MANAGE_USERS)
    set_balance(user["id"], target_id, code, amount)
