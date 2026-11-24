from api import get_rates

def main():
    rates = get_rates()

    for code in ["USD", "EUR", "RUB", "KZT"]:
        print(f"{code}: {rates[code]}")



if __name__ == "__main__":
    main()