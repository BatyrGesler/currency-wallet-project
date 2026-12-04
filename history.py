import json  # чтение JSON-файла
import os  # проверка файла: есть ли он и какого размера
import csv


HISTORY_FILE = "data/history.json"  # где лежит история курсов


class HistoryError(Exception):
    # Своя ошибка для проблем с файлом истории
    # Наследуем от Exception; тело пустое, нужны только имя и текст сообщения
    pass


def read_history(path=HISTORY_FILE):
    # Читает историю курсов {"дата": {код: курс}} и проверяет, что с файлом всё в порядке

    # Файла нет совсем
    if not os.path.exists(path):
        raise HistoryError("History file not found")

    # Файл есть, но в нём 0 байт
    if os.path.getsize(path) == 0:
        raise HistoryError("History file is empty")

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        # Файл есть, но это не корректный JSON (обрезан, испорчен вручную и т.д.)
        raise HistoryError("History file is corrupted (invalid JSON)")

    # JSON корректный, но внутри должен быть словарь, а не список или число
    if not isinstance(data, dict):
        raise HistoryError("History file has wrong structure")

    # Словарь есть, но пустой
    if not data:
        raise HistoryError("History file contains no data")

    return data


def compare_codes(history, known_codes):
    # Сравнивает коды валют из истории с нашим справочником
    # history - словарь {"дата": {код: курс}}, known_codes - коды из нашего справочника

    # Собираем все коды, которые встречаются в истории
    # Берём коды первого дня: список валют у API на каждый день одинаковый
    first_day = next(iter(history.values()))  # next(iter(...)) берёт первый элемент
    history_codes = set(first_day)  # set() превращает ключи словаря в множество

    known = set(known_codes)  # наши 166 кодов тоже как множество

    extra = history_codes - known    # есть в истории, но нет у нас: в базу не пойдут
    missing = known - history_codes  # есть у нас, но нет в истории: истории не будет
    common = history_codes & known   # есть и там, и там: их загрузим в базу

    return sorted(extra), sorted(missing), sorted(common)


def clean_history(history, known_codes):
    # Оставляет в истории только коды, которые есть в нашем справочнике
    # history - {"дата": {код: курс}}, known_codes - коды нашего справочника

    known = set(known_codes)  # множество, чтобы проверка "есть ли код" была быстрой

    # Внешний цикл идёт по дням, внутренний - по валютам внутри дня
    # if code in known: код попадает в новый словарь, только если он есть у нас
    return {
        day: {code: rate for code, rate in rates.items() if code in known}
        for day, rates in history.items()
    }

def export_csv(history, path="data/history.csv"):
    # Разворачивает историю {"дата": {код: курс}} в плоскую таблицу и пишет в CSV

    # newline="" нужен модулю csv, иначе между строками могут появиться пустые
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)

        # Первая строка файла: названия колонок
        writer.writerow(["date", "currency_code", "rate"])

        # Идём по дням по порядку, внутри дня по кодам по алфавиту
        for day in sorted(history):
            for code in sorted(history[day]):
                writer.writerow([day, code, history[day][code]])