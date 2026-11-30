import requests

URL = "https://open.er-api.com/v6/latest/{base}"

def get_rates(base="USD"):
    responce = requests.get(URL.format(base=base), timeout=10)
    responce.raise_for_status()
    data = responce.json()
    if data.get("result") != "success":
        raise ValueError("API returned an error")
    return data["rates"]
