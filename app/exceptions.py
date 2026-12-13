class AppError(Exception):
    pass

class ConfigError(AppError):
    pass

class DatabaseError(AppError):
    pass

class HistoryError(AppError):
    pass

class RatesApiError(AppError):
    pass

class RatesUnavailableError(AppError):
    pass

class PermissionDeniedError(AppError):
    pass

class AiError(AppError):
    pass