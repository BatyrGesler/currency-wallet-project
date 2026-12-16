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
    # Статистика курса за последние 30 записей; None, если данных меньше 8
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