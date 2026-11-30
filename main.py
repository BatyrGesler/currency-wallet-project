import math
from api import get_rates
from currencies import NAMES

def ask_accurancy(question, rates):
    while True:
        code = input(f"{question}: ").strip().upper()

        if code in rates:
            return code
        print("Error: there is not enough money")

def convert(amount, from_code, to_code, rates):
    in_usd = amount / rates[from_code]

    return in_usd * rates[to_code]


def get_rate(item):
    return item[1]

def main():
    rates = get_rates()

    while True:
        print("\n==== Currency converter====")
        print("1. Converting")
        print("2. List of currencies")
        print("3. Quick converting")
        print("4. Search currencies")
        print("5. Exit")

        choice = input("Enter your choice: ").strip()
        if choice == "1":
            while True:
                text = input("Enter a summ: ")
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

        elif choice == "2":
            sort_choice = input("Sort by: \n1 - code\n2 - rate (low to high)\n3 - rate (high to low): ").strip()

            items = list(rates.items())

            if sort_choice == "2":
                items = sorted(items, key=get_rate)
            elif sort_choice == "3":
                items = sorted(items, key=get_rate, reverse=True)
            else:
                items = sorted(items)

            print("№".ljust(6) + "Код".ljust(8) + "Название".ljust(34) + "Курс к USD")
            print("-" * 60)

            for num, (code, rate) in enumerate(items, start=1):
                name = NAMES.get(code, "-")
                print(str(num).ljust(6) + code.ljust(8) + name.ljust(34) + f"{rate:.4f}")

            print("-" * 60)
            print(f"Всего валют: {len(rates)}")

        elif choice == "3":
            line = input("Enter: amount from to (example: 100 usd kzt): ").split()
            if len(line) != 3:
                print("Error: need exactly 3 values, example: 100 usd kzt")
            else:
                amount_quick, from_code, to_code = line

                amount_quick = amount_quick.replace(",", ".")
                from_code = from_code.upper()
                to_code = to_code.upper()

                try:
                    amount = float(amount_quick)
                except ValueError:
                    print("Please enter a number")
                else:
                    if not math.isfinite(amount):
                        print("Please enter a number")
                    elif amount <= 0:
                        print("Please enter a positive number")
                    elif from_code not in rates or to_code not in rates:
                        print("Error: unknown currency code")
                    else:
                        result = convert(amount, from_code, to_code, rates)
                        print(f"\n{amount} {from_code} = {round(result, 2)} {to_code}")
        elif choice == "4":
            query = input("Search (code or part of name): ").strip().lower()

            if query == "":
                print("Error: enter something to search")
            else:
                found = 0

                for code, rate in rates.items():
                    name = NAMES.get(code, "")

                    if query in code.lower() or query in name.lower():
                        print(code.ljust(8) + name.ljust(34) + f"{rate:.4f}")
                        found += 1

                if found == 0:
                    print("Nothing found")
                else:
                    print(f"Found: {found}")
        elif choice == "5":
            print("Bye!")
            break
        else:
            print("\nInvalid choice")


if __name__ == "__main__":
    main()
