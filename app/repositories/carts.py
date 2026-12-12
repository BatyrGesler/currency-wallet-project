import psycopg2

from app.db.connection import fetch_all, get_connection
from app.exceptions import DatabaseError
from app.repositories.wallets import ADD_AUDIT



def get_spending_by_marketplace():
    return fetch_all(
        "SELECT m.name, c.target_currency, sum(i.converted) AS spent "
        "FROM cart_items i "
        "JOIN marketplaces m ON m.id = i.marketplace_id "
        "JOIN carts c ON c.id = i.cart_id "
        "GROUP BY m.name, c.target_currency " #разные валюты не смешиваем поэтому группируем по курренцу
        "ORDER BY m.name, spent DESC"
    )



def get_marketplaces():
    return fetch_all("SELECT id, name, default_currency FROM marketplaces ORDER BY id")


def save_cart(user_id, target_code, cart_total, items):
    # Шапка и позиции одной транзакцией: либо всё, либо ничего
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO carts (user_id, target_currency, total) "
                    "VALUES (%s, %s, %s) RETURNING id",
                    (user_id, target_code, cart_total),
                )
                cart_id = cur.fetchone()[0]
                for item in items:
                    cur.execute(
                        "INSERT INTO cart_items "
                        "(cart_id, marketplace_id, name, amount, currency_code, converted) "
                        "VALUES (%s, %s, %s, %s, %s, %s)",
                        (cart_id, item["marketplace_id"], item["name"], item["amount"],
                         item["currency"], item["converted"]),
                    )
                cur.execute(ADD_AUDIT, (user_id, "save_cart", "carts"))
    except psycopg2.Error as error:
        raise DatabaseError(f"Cannot save cart: {error}")
    finally:
        conn.close()