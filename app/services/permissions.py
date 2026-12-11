from app.exceptions import PermissionDeniedError

CONVERT = "convert"
VIEW_RATES = "view_rates"
VIEW_HISTORY = "view_history"
VIEW_STATS = "view_stats"
USE_WALLETS = "use_wallets"
MANAGE_USERS = "manage_users"
MANAGE_REFERENCES = "manage_references"
VIEW_AUDIT = "view_audit"

BASIC = {CONVERT, VIEW_RATES, VIEW_HISTORY}

PREMISSIONS = {
    "admin": BASIC | {VIEW_STATS, MANAGE_USERS, MANAGE_REFERENCES, VIEW_AUDIT},
    "analyst": BASIC | {VIEW_STATS},
    "client": BASIC | {USE_WALLETS}
}

def can(user, action):
    return action in PREMISSIONS.get(user["role"], set())

def cant(user, action):
    if not can(user, action):
        raise PermissionDeniedError(f"User '{user['role']}' cant do '{action}'")

