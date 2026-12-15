from functools import reduce

ROUNDING_DIGITS = 2  #до скольки знаков округляем результат конвертации
RATE_DIGITS = 4  #до скольки знаков округляем средний курс


def convert(amount, from_code, to_code, rates):
    #конвертирует сумму через доллар все курсы в rates даны к баксу
    in_usd = amount / rates[from_code]  #переводим в доллары
    return in_usd * rates[to_code]  #из долларов в нужную валюту


def get_rate(item):
    #item - пара (код, курс)
    return item[1]


def convert_list(amounts, from_code, to_code, rates):
    #перещитывает список сумм; map применяет лямбду к каждой сумме
    return list(map(
        lambda amount: round(convert(amount, from_code, to_code, rates), ROUNDING_DIGITS),
        amounts,
    ))


def filter_rates(rates, threshold):
    #сставляет только валюты, у которых курс выше порога
    return dict(filter(lambda item: item[1] > threshold, rates.items()))


def total(amounts):
    #сумма чисел редюс по очереди прибавляет каждое число к накопленному
    return reduce(lambda accumulated, amount: accumulated + amount, amounts, 0)


def avg_rate(rates):
    #сред курс по словарю {код: курс} для пустого словаря 0
    if not rates:
        return 0
    return round(total(rates.values()) / len(rates), RATE_DIGITS)