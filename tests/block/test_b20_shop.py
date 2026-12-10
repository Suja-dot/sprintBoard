"""B20 shop 블록 시험: 진열대·사기·가진 것 (실제 DB, coins 블록 그대로)."""

from datetime import date, datetime, timezone

import pytest

from src import coins, shop
from src.errors import Conflict, NotFound, ValidationError
from tests.conftest import give_coins

SUMMER_DAY = date(2026, 6, 1)
CHRISTMAS_DAY = date(2026, 12, 24)
NOW = datetime(2026, 6, 1, 3, tzinfo=timezone.utc)


def _full_price_item(day):
    sales = shop.daily_sales(day)
    return next(entry for entry in shop.on_shelf(day) if entry.id not in sales)


def test_buy_takes_coins_and_records(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(SUMMER_DAY)
    give_coins(conn, user_id, entry.price + 5)
    result = shop.buy(conn, user_id, entry.id, SUMMER_DAY, NOW)
    assert result == {"coins": 5, "item_id": entry.id, "paid": entry.price}
    assert coins.coins_of(conn, user_id) == 5
    assert shop.owned_items(conn, user_id) == {entry.id}
    spent = conn.execute(
        "SELECT amount, reason, item_id FROM coin_ledger WHERE reason = 'purchase'"
    ).fetchone()
    assert tuple(spent) == (-entry.price, "purchase", entry.id)


def test_second_buy_is_conflict_and_charges_once(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(SUMMER_DAY)
    give_coins(conn, user_id, entry.price * 3)
    shop.buy(conn, user_id, entry.id, SUMMER_DAY, NOW)
    with pytest.raises(Conflict):
        shop.buy(conn, user_id, entry.id, SUMMER_DAY, NOW)
    assert coins.coins_of(conn, user_id) == entry.price * 2


def test_not_enough_coins_says_how_many_more(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(SUMMER_DAY)
    give_coins(conn, user_id, entry.price - 1)
    with pytest.raises(ValidationError, match="1개 더"):
        shop.buy(conn, user_id, entry.id, SUMMER_DAY, NOW)
    assert shop.owned_items(conn, user_id) == set()
    assert coins.coins_of(conn, user_id) == entry.price - 1


def test_unknown_and_off_season_items(conn, people):
    user_id = people["member"].id
    give_coins(conn, user_id, 500)
    with pytest.raises(NotFound):
        shop.buy(conn, user_id, "cape", SUMMER_DAY, NOW)
    with pytest.raises(ValidationError, match="지금은"):
        shop.buy(conn, user_id, "santa_hat", SUMMER_DAY, NOW)
    shop.buy(conn, user_id, "santa_hat", CHRISTMAS_DAY, NOW)
    assert "santa_hat" in shop.owned_items(conn, user_id)


def test_sale_day_price_is_paid(conn, people):
    user_id = people["member"].id
    sales = shop.daily_sales(SUMMER_DAY)
    item_id, percent = next(iter(sales.items()))
    price = shop.sale_price(shop.item(item_id).price, percent)
    give_coins(conn, user_id, price)
    assert shop.buy(conn, user_id, item_id, SUMMER_DAY, NOW)["paid"] == price
    assert coins.coins_of(conn, user_id) == 0


def test_shelf_marks_owned_sales_and_season(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(CHRISTMAS_DAY)
    give_coins(conn, user_id, entry.price)
    shop.buy(conn, user_id, entry.id, CHRISTMAS_DAY, NOW)
    shelf = shop.shelf(conn, user_id, CHRISTMAS_DAY)
    assert shelf["coins"] == 0 and shelf["season"] == {"id": "christmas", "label": "크리스마스"}
    by_id = {view["id"]: view for view in shelf["items"]}
    assert by_id[entry.id]["owned"] is True
    assert "santa_suit" in by_id
    for item_id, percent in shelf["sales"].items():
        assert by_id[item_id]["sale_percent"] == percent and by_id[item_id]["sale_price"]
    summer = shop.shelf(conn, user_id, SUMMER_DAY)
    assert summer["season"] is None and "santa_suit" not in {view["id"] for view in summer["items"]}
