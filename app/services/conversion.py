from functools import reduce  # reduce не встроен в Python, он лежит в functools

ROUNDING_DIGITS = 2  # до скольки знаков округляем результат конвертации
RATE_DIGITS = 4  # до скольки знаков округляем средний курс


def convert(amount, from_code, to_code, rates):
    # Конвертирует сумму через доллар: все курсы в rates даны к USD
    in_usd = amount / rates[from_code]  # переводим в доллары
    return in_usd * rates[to_code]  # из долларов в нужную валюту


def get_rate(item):
    # item - пара (код, курс); нужна как key для сортировки по курсу
    return item[1]


def convert_list(amounts, from_code, to_code, rates):
    # Пересчитывает список сумм; map применяет лямбду к каждой сумме
    return list(map(
        lambda amount: round(convert(amount, from_code, to_code, rates), ROUNDING_DIGITS),
        amounts,
    ))


def filter_rates(rates, threshold):
    # Оставляет только валюты, у которых курс выше порога
    return dict(filter(lambda item: item[1] > threshold, rates.items()))


def total(amounts):
    # Сумма чисел; reduce по очереди прибавляет каждое число к накопленному
    return reduce(lambda accumulated, amount: accumulated + amount, amounts, 0)


def avg_rate(rates):
    # Средний курс по словарю {код: курс}; для пустого словаря возвращаем 0
    if not rates:
        return 0
    return round(total(rates.values()) / len(rates), RATE_DIGITS)