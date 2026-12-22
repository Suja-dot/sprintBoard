"""B20 shop 블록 시험: 진열대·사기·가진 것 (실제 DB, coins 블록 그대로)."""

from datetime import date, datetime, timedelta, timezone

import pytest

from src import coins, shop
from src.db import transaction
from src.errors import Conflict, NotFound, ValidationError
from tests.block.static_helpers import JS_DIR, read, table
from tests.conftest import give_coins

SUMMER_DAY = date(2026, 6, 1)
CHRISTMAS_DAY = date(2026, 12, 24)
NOW = datetime(2026, 6, 1, 3, tzinfo=timezone.utc)


def _personal(entry):
    return entry.slot not in shop.ROOM_SLOTS  # 교실 상품은 B21 이 교실을 골라 판다


def _full_price_item(day):
    sales = shop.daily_sales(day)
    return next(e for e in shop.on_shelf(day) if e.id not in sales and _personal(e))


def _personal_sale():
    """여름 중 내 상품(옷·책상)이 할인하는 첫날과 그 상품·할인 %."""
    for offset in range(60):
        day = SUMMER_DAY + timedelta(days=offset)
        for item_id, percent in shop.daily_sales(day).items():
            if _personal(shop.item(item_id)):
                return day, item_id, percent
    raise AssertionError("여름 60일 동안 내 상품 할인이 없어요")


def test_buy_takes_coins_and_records(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(SUMMER_DAY)
    give_coins(conn, user_id, entry.price + 5)
    result = shop.buy(conn, user_id, shop.Order(entry.id), SUMMER_DAY, NOW)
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
    shop.buy(conn, user_id, shop.Order(entry.id), SUMMER_DAY, NOW)
    with pytest.raises(Conflict):
        shop.buy(conn, user_id, shop.Order(entry.id), SUMMER_DAY, NOW)
    assert coins.coins_of(conn, user_id) == entry.price * 2


def test_not_enough_coins_says_how_many_more(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(SUMMER_DAY)
    give_coins(conn, user_id, entry.price - 1)
    with pytest.raises(ValidationError, match="1개 더"):
        shop.buy(conn, user_id, shop.Order(entry.id), SUMMER_DAY, NOW)
    assert shop.owned_items(conn, user_id) == set()
    assert coins.coins_of(conn, user_id) == entry.price - 1


def test_unknown_and_off_season_items(conn, people):
    user_id = people["member"].id
    give_coins(conn, user_id, 500)
    with pytest.raises(NotFound):
        shop.buy(conn, user_id, shop.Order("cape"), SUMMER_DAY, NOW)
    with pytest.raises(ValidationError, match="지금은"):
        shop.buy(conn, user_id, shop.Order("santa_hat"), SUMMER_DAY, NOW)
    shop.buy(conn, user_id, shop.Order("santa_hat"), CHRISTMAS_DAY, NOW)
    assert "santa_hat" in shop.owned_items(conn, user_id)


def test_sale_day_price_is_paid(conn, people):
    user_id = people["member"].id
    day, item_id, percent = _personal_sale()
    price = shop.sale_price(shop.item(item_id).price, percent)
    give_coins(conn, user_id, price)
    assert shop.buy(conn, user_id, shop.Order(item_id), day, NOW)["paid"] == price
    assert coins.coins_of(conn, user_id) == 0


def test_shelf_marks_owned_sales_and_season(conn, people):
    user_id = people["member"].id
    entry = _full_price_item(CHRISTMAS_DAY)
    give_coins(conn, user_id, entry.price)
    shop.buy(conn, user_id, shop.Order(entry.id), CHRISTMAS_DAY, NOW)
    shelf = shop.shelf(conn, user_id, CHRISTMAS_DAY)
    assert shelf["coins"] == 0 and shelf["season"] == {"id": "christmas", "label": "크리스마스"}
    by_id = {view["id"]: view for view in shelf["items"]}
    assert by_id[entry.id]["owned"] is True
    assert "santa_suit" in by_id
    for item_id, percent in shelf["sales"].items():
        assert by_id[item_id]["sale_percent"] == percent and by_id[item_id]["sale_price"]
    summer = shop.shelf(conn, user_id, SUMMER_DAY)
    assert summer["season"] is None and "santa_suit" not in {view["id"] for view in summer["items"]}


def test_room_item_cannot_be_bought_for_me(conn, people):
    """3단계(F40): 교실 상품은 캐릭터용 사기로 못 산다 — 코인도 안 빠진다."""
    user_id = people["member"].id
    give_coins(conn, user_id, 500)
    with pytest.raises(ValidationError, match="교실을 골라"):
        shop.buy(conn, user_id, shop.Order("sofa"), SUMMER_DAY, NOW)
    assert coins.coins_of(conn, user_id) == 500 and shop.owned_items(conn, user_id) == set()


def test_charge_checks_shelf_and_balance_inside_outer_transaction(conn, people):
    user_id = people["member"].id
    sofa = shop.item("sofa")
    give_coins(conn, user_id, sofa.price - 1)
    with pytest.raises(ValidationError, match="1개 더"), transaction(conn):
        shop.charge(conn, user_id, sofa, _no_sale_day(sofa), NOW)
    with pytest.raises(ValidationError, match="지금은"), transaction(conn):
        shop.charge(conn, user_id, shop.item("fireplace"), SUMMER_DAY, NOW)
    give_coins(conn, user_id, 1)
    day = _no_sale_day(sofa)
    with transaction(conn):
        assert shop.charge(conn, user_id, sofa, day, NOW) == sofa.price
    assert coins.coins_of(conn, user_id) == 0


def _no_sale_day(entry):
    return next(
        SUMMER_DAY + timedelta(days=offset)
        for offset in range(60)
        if entry.id not in shop.daily_sales(SUMMER_DAY + timedelta(days=offset))
    )


def test_pet_variants_are_on_the_shelf(conn, people):
    shelf = shop.shelf(conn, people["member"].id, SUMMER_DAY)
    by_id = {view["id"]: view for view in shelf["items"]}
    assert [choice["id"] for choice in by_id["cat"]["variants"]] == [
        "cheese",
        "calico",
        "mackerel",
        "black",
    ]
    assert by_id["hoodie"]["variants"] == [] and by_id["sofa"]["slot"] == "furniture"


def test_pet_is_mine_with_a_fur_colour(conn, people):
    """4차(F54): 애완동물은 옷처럼 내가 사고, 털색과 함께 갖는다."""
    user_id = people["member"].id
    give_coins(conn, user_id, 500)
    with pytest.raises(ValidationError, match="털색"):
        shop.buy(conn, user_id, shop.Order("cat"), SUMMER_DAY, NOW)
    with pytest.raises(ValidationError, match="털색"):
        shop.buy(conn, user_id, shop.Order("hoodie", "black"), SUMMER_DAY, NOW)
    assert coins.coins_of(conn, user_id) == 500  # 털색을 먼저 본다
    shop.buy(conn, user_id, shop.Order("cat", "black"), SUMMER_DAY, NOW)
    shop.buy(conn, user_id, shop.Order("hamster"), SUMMER_DAY, NOW + timedelta(seconds=1))
    shop.buy(conn, user_id, shop.Order("hoodie"), SUMMER_DAY, NOW + timedelta(seconds=2))
    assert shop.my_pets(conn, user_id) == [
        {"item_id": "cat", "variant": "black"},
        {"item_id": "hamster", "variant": None},
    ]


def test_set_pet_variant_only_for_my_pet(conn, people):
    user_id = people["member"].id
    give_coins(conn, user_id, 500)
    with pytest.raises(NotFound):
        shop.set_pet_variant(conn, user_id, "dog", "white")
    shop.buy(conn, user_id, shop.Order("dog", "white"), SUMMER_DAY, NOW)
    assert shop.set_pet_variant(conn, user_id, "dog", "brown") == {
        "item_id": "dog",
        "variant": "brown",
    }
    assert shop.my_pets(conn, user_id) == [{"item_id": "dog", "variant": "brown"}]
    with pytest.raises(ValidationError, match="털색"):
        shop.set_pet_variant(conn, user_id, "dog", "pink")
    with pytest.raises(ValidationError, match="애완동물이 아니"):
        shop.set_pet_variant(conn, user_id, "hoodie", None)


def test_topper_is_a_desk_item_i_can_buy(conn, people):
    # 5차 F62: 모니터 위 칸 상품도 내 것으로 산다
    user_id = people["member"].id
    give_coins(conn, user_id, 500)
    shop.buy(conn, user_id, shop.Order("topper_lights"), SUMMER_DAY, NOW)
    assert "topper_lights" in shop.owned_items(conn, user_id)
    assert shop.item("topper_lights").slot in shop.DESK_SLOTS


def test_wear_tabs_fill_three_shelf_rows():
    # 5차 F63: 옷·모자·이펙트·걸음 자국은 칸마다 21개(1440px 진열대 7개 × 3줄).
    # 8차(F86) 크리스마스 상품이 더해져 21개 이상(넷째 줄에 놓인다)
    counts = {slot: sum(entry.slot == slot for entry in shop.catalog()) for slot in shop.WEAR_SLOTS}
    assert all(count >= 21 for count in counts.values()), counts


def test_trail_names_without_footprints():
    """7차(F72, 미정 53): 발자국 모양이 없어진 자국 셋의 이름. id·값은 그대로."""
    labels = {item.id: (item.label, item.price) for item in shop.catalog()}
    # 값은 10차 F104 에서 30% 내림 (10→7, 20→14)
    assert labels["footprints"] == ("흙먼지", 7)
    assert labels["snow_steps"] == ("눈가루", 14)
    assert labels["puddles"] == ("물방울", 14)


def test_side_furniture_is_a_desk_slot_with_four_items():
    # 8차 F85(미정 58): 책상 옆 가구 4종, 시즌 없이 늘 진열. 10차 F103 에서 2종 더함,
    # 값은 10차 F104 에서 30% 내림 (30→21, 25→18, 20→14)
    side = {entry.id: entry for entry in shop.catalog() if entry.slot == "side"}
    assert {item_id: entry.price for item_id, entry in side.items()} == {
        "side_desk": 21,
        "drawer_cabinet": 18,
        "file_cabinet": 18,
        "mini_shelf": 14,
        "plant_stand": 14,
        "mini_fridge": 21,
    }
    assert "side" in shop.DESK_SLOTS and all(entry.season is None for entry in side.values())


CHRISTMAS_ITEMS = {
    "elf_suit",
    "gingerbread_suit",
    "elf_hat",
    "holly_pin",
    "gift_pop",
    "candy_snow",
    "cookie_crumbs",
    "xmas_mug",
    "topper_wreath",
    "snow_globe",
    "sleigh",
    "cookie_table",
}


def test_christmas_items_show_only_in_season(conn, people):
    # 8차 F86(미정 57): 크리스마스 상품 12개, 값은 15~60 → 10차 F104 30% 내림으로 11~42
    user_id = people["member"].id
    for item_id in CHRISTMAS_ITEMS:
        entry = shop.item(item_id)
        assert entry.season == "christmas" and 11 <= entry.price <= 42, item_id
    in_season = {view["id"] for view in shop.shelf(conn, user_id, CHRISTMAS_DAY)["items"]}
    summer = {view["id"] for view in shop.shelf(conn, user_id, SUMMER_DAY)["items"]}
    assert in_season >= CHRISTMAS_ITEMS and not CHRISTMAS_ITEMS & summer


# 8차 새 가구 10종. 값은 10차 F104 에서 30% 내림
NEW_FURNITURE = {
    "round_table": 25,
    "armchair": 18,
    "piano": 42,
    "vending_machine": 28,
    "ping_pong": 35,
    "arcade": 31,
    "treadmill": 28,
    "fridge": 21,
    "aquarium": 31,
    "dart_board": 14,
}
ART_PIXELS_PER_CELL = 4  # 쉼터 바닥 한 칸 = 가구 그림 4픽셀 (미정 61)
MAX_DEPTH = 3


def _art_width(furniture_js: str, item_id: str) -> int:
    start = furniture_js.index(f"\n  {item_id}: {{")
    first_row = furniture_js[start:].split('"', 2)[1]
    return len(first_row)


def test_every_furniture_has_a_size_that_matches_its_art():
    # 8차 F87·F90(미정 59·61): 가구마다 [너비, 깊이], 너비는 그림 너비 ÷ 4 올림, 새 가구 10종
    furniture = [entry for entry in shop.catalog() if entry.slot == "furniture"]
    assert {e.id: e.price for e in furniture if e.id in NEW_FURNITURE} == NEW_FURNITURE
    art = table(read(JS_DIR / "room-art.js"), "export const FURNITURE = {")
    for entry in furniture:
        width, depth = entry.size
        assert 1 <= depth <= MAX_DEPTH, entry.id
        assert width == -(-_art_width(art, entry.id) // ART_PIXELS_PER_CELL), entry.id
    assert all(entry.size is None for entry in shop.catalog() if entry.slot != "furniture")


SIDE_FURNITURE = {"sofa", "armchair", "tv", "piano"}


def test_only_four_furniture_have_sides():
    # 8차 3단계(F92, 미정 62): sides 는 4종 가구에만 (옆모습 그림 크기는 test_b10_round10)
    sides = {entry.id for entry in shop.catalog() if entry.sides}
    assert sides == SIDE_FURNITURE


# --- 10차 (F102·F103·F104) -----------------------------------------------------------------------
NEWYEAR_COUNTS = {
    "outfit": 2,
    "hat": 2,
    "effect": 2,
    "trail": 2,
    "drink": 1,
    "food": 1,
    "topper": 1,
    "deco": 1,
    "pet": 1,
    "furniture": 1,
}
GENERAL_10TH = {
    "drink": {"iced_americano", "orange_juice", "green_tea"},
    "food": {"sandwich", "tteokbokki", "fruit_cup"},
    "lamp": {"mood_lamp", "lava_lamp"},
    "figure": {"figure_penguin", "figure_astronaut"},
    "side": {"plant_stand", "mini_fridge"},
    "desk_color": {"desk_wood", "desk_sky"},
    "wall": {"wall_heart", "wall_wood"},
    "floor": {"floor_checker", "floor_tatami"},
    "pet": {"turtle", "hedgehog"},
    "furniture": {"coat_rack"},
}


def test_newyear_items_per_slot():
    """F102: 신년맞이 14개, 칸별 개수. 애완동물은 털색 없음."""
    newyear = [entry for entry in shop.catalog() if entry.season == "newyear"]
    counts = {}
    for entry in newyear:
        counts[entry.slot] = counts.get(entry.slot, 0) + 1
    assert counts == NEWYEAR_COUNTS
    assert not shop.item("lamb").variants


def test_general_items_of_the_tenth_round():
    """F103: 일반 상품 21개가 상품이 적던 칸에, 시즌 없음."""
    for slot, ids in GENERAL_10TH.items():
        entries = [shop.item(item_id) for item_id in ids]
        assert all(entry.slot == slot and entry.season is None for entry in entries), slot
    assert sum(len(ids) for ids in GENERAL_10TH.values()) == 21


@pytest.mark.parametrize(
    ("day", "shown"),
    [
        (date(2026, 12, 25), False),
        (date(2027, 1, 1), True),
        (date(2027, 2, 14), True),
        (date(2027, 2, 15), False),
    ],
)
def test_newyear_season_crosses_the_year(day, shown):
    """F102: 신년맞이는 12-26 ~ 02-14 (해를 넘김)."""
    on_shelf = {entry.id for entry in shop.on_shelf(day)}
    assert ("tteokguk" in on_shelf) is shown


def test_prices_are_thirty_percent_lower():
    """F104: 모든 가격 30% 내림 (× 0.7 반올림)."""
    prices = {entry.id: entry.price for entry in shop.catalog()}
    assert (prices["hoodie"], prices["crown"], prices["coffee"], prices["afterimage"]) == (
        7,
        56,
        4,
        56,
    )
    assert all(price >= 1 for price in prices.values())


def test_buying_at_the_new_price(conn, people):
    user_id = people["member"].id
    day = next(
        SUMMER_DAY + timedelta(days=offset)
        for offset in range(60)
        if "hoodie" not in shop.daily_sales(SUMMER_DAY + timedelta(days=offset))
    )
    give_coins(conn, user_id, 7)
    result = shop.buy(conn, user_id, shop.Order("hoodie"), day, NOW)
    assert result == {"coins": 0, "item_id": "hoodie", "paid": 7}


@pytest.mark.parametrize("day", [date(2026, 12, 26), date(2026, 12, 31)])
def test_christmas_and_newyear_overlap_at_year_end(conn, people, day):
    """F102: 12-26~12-31 은 두 시즌 상품이 함께, 장식용 시즌은 크리스마스."""
    view = shop.shelf(conn, people["member"].id, day)
    ids = {item["id"] for item in view["items"]}
    assert {"santa_suit", "tteokguk"} <= ids
    assert view["season"]["id"] == "christmas"


def test_newyear_alone_in_january(conn, people):
    view = shop.shelf(conn, people["member"].id, date(2027, 1, 1))
    ids = {item["id"] for item in view["items"]}
    assert "tteokguk" in ids and "santa_suit" not in ids
    assert view["season"]["id"] == "newyear"
