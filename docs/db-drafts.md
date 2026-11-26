# Черновик БД (27.11)

## Таблицы

| Таблица | Что хранит |
|:---|:---|
| roles | роли: admin, analyst, client |
| users | пользователи: логин, хэш пароля, роль |
| currencies | справочник валют: код и название |
| rates | история курсов: валюта, дата, курс к USD |
| wallets | кошельки: сколько какой валюты у пользователя |
| operations | журнал обменов валюты |
| marketplaces | справочник маркетплейсов |
| carts | корзины пользователей |
| cart_items | позиции в корзинах |
| audit_log | журнал действий |

## Связи (кто на кого ссылается)

- users.role_id -> roles.id
- rates.currency_code -> currencies.code
- wallets.user_id -> users.id
- wallets.currency_code -> currencies.code
- operations.user_id -> users.id
- operations.from_currency -> currencies.code
- operations.to_currency -> currencies.code
- carts.user_id -> users.id
- cart_items.cart_id -> carts.id
- cart_items.marketplace_id -> marketplaces.id
- cart_items.currency_code -> currencies.code
- audit_log.user_id -> users.id

## Типы связей

- Одна роль -> много пользователей
- Один пользователь -> много кошельков, операций, корзин
- Одна валюта -> много курсов (по одному на каждую дату)
- Одна корзина -> много позиций
- Один маркетплейс -> много позиций

## Важные ограничения

- rates: одна валюта, одна дата, один курс (UNIQUE), курс больше нуля (CHECK)
- wallets: у пользователя один кошелёк на валюту (UNIQUE), баланс не меньше нуля (CHECK)