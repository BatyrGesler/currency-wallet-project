import psycopg2

from app.db.connection import fetch_all, get_connection
from app.exceptions import DatabaseError
from app.repositories.users import write_audit


def get_spending_by_marketplace():
    return fetch_all(
        "SELECT m.name, c.target_currency, sum(i.converted) AS spent "
        "FROM cart_items i "
        "JOIN marketplaces m ON m.id = i.marketplace_id "
        "JOIN carts c ON c.id = i.cart_id "
        "GROUP BY m.name, c.target_currency "
        "ORDER BY m.name, spent DESC"
    )


def get_marketplaces():
    return fetch_all("SELECT id, name, default_currency FROM marketplaces ORDER BY id")


def save_cart(user_id, target_code, cart_total, items):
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
                        "(cart_id, marketplace_id, name, amount, currency_code, converted, quantity) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        (cart_id, item["marketplace_id"], item["name"], item["amount"],
                         item["currency"], item["converted"], item.get("quantity", 1)),
                    )
                write_audit(cur, user_id, "save_cart", "carts",
                            f"{target_code} {cart_total}, items: {len(items)}")
    except psycopg2.Error as error:
        raise DatabaseError(f"Cannot save cart: {error}")
    finally:
        conn.close()


def get_user_carts(user_id):
    return fetch_all(
        "SELECT id, target_currency, total FROM carts WHERE user_id = %s ORDER BY id DESC",
        (user_id,),
    )


def get_user_cart(cart_id, user_id):
    rows = fetch_all(
        "SELECT id, target_currency, total FROM carts WHERE id = %s AND user_id = %s",
        (cart_id, user_id),
    )
    return rows[0] if rows else None


def get_cart_items(cart_id, user_id):
    return fetch_all(
        "SELECT i.name, m.name, i.currency_code, i.amount, i.quantity, i.converted "
        "FROM cart_items i "
        "JOIN marketplaces m ON m.id = i.marketplace_id "
        "JOIN carts c ON c.id = i.cart_id "
        "WHERE i.cart_id = %s AND c.user_id = %s ORDER BY i.id",
        (cart_id, user_id),
    )