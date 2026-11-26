import math
from api import get_rates

def ask_accurancy(question, rates):
    while True:
        code = input(f"{question}: ").strip().upper()

        if code in rates:
            return code
        print("Error: there is not enough money")


def main():
    rates = get_rates()

    while True:
        print("\n==== Currency converter====")
        print("1. Converting")
        print("2. List of currencies")
        print("3. Exit")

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

            in_usd = amount/rates[from_code]
            result = in_usd * rates[to_code]

            print(f"\n{amount} {from_code} = {round(result, 2)} {to_code}")

        elif choice == "2":
            print("№".ljust(6) + "Code".ljust(8) + "in usd USD")
            print("-" * 28)

            for num, (code, rate) in enumerate(rates.items(), start=1):
                print(str(num).ljust(6) + code.ljust(8) + f"{rate:.4f}")

            print("-" * 28)
            print(f"Total count of currencies: {len(rates)}")

        elif choice == "3":
            break
        else:
            print("\nInvalid choice")

if __name__ == "__main__":
    main()