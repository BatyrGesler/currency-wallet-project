import readline
from app.cli.menu import auth_menu, show_rates_info, main_menu
from app.services.rates import load_current_rates, load_currency_names
from app.exceptions import RatesUnavailableError

def run():
    user = auth_menu()
    if user is None:
        print("Bye!")
        return
    try:
        snapshot = load_current_rates()
    except RatesUnavailableError as error:
        print(error)
        return
    show_rates_info(snapshot)
    main_menu(user, snapshot.rates, load_currency_names())




if __name__ == "__main__":
    run()
