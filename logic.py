from functools import reduce

def convert(amount, from_code, to_code, rates):
    in_usd = amount / rates[from_code]

    return in_usd * rates[to_code]

def get_rate(item):
    return item[1]

def convert_list(amounts, from_code, to_code, rates):
    return list(map(lambda x: round(convert(x, from_code, to_code, rates), 2), amounts))

def filter_rates(rates, porog):
    return dict(filter(lambda item: item[1] > porog, rates.items()))

def total(amounts):
    return reduce(lambda acc, x: acc + x, amounts, 0)

def avg_rate(rates):
    if not rates:
        return 0
    return round(total(rates.values()) / len(rates), 4)