from api import get_rates_with_date
from db import save_rates, DatabaseError
import requests

def main():
    try:
        rate_date, rate = get_rates_with_date()
        added = save_rates(rate_date, rate)
        print(f"{rate_date}: added {added} rates")
    except DatabaseError as e:
        print("Database error:",e)
    except (requests.RequestException, ValueError) as e:
        print("Cannot get rates:", e)



if __name__ == "__main__":
    main()