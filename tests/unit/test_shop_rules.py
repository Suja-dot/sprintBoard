"""B20 shop 단위 시험: 할인·시즌·진열 계산과 데이터 파일 검사 (DB 없음)."""

from datetime import date, timedelta

import pytest

from src import shop

CHRISTMAS_DAY = date(2026, 12, 25)
SUMMER_DAY = date(2026, 6, 1)
MONTH = 30
MIN_DIFFERENT_DAYS = 25
SEASONS = shop._parse_seasons([{"id": "winter", "label": "겨울", "start": "12-20", "end": "01-05"}])


def _group_of(item_id: str) -> str:
    slot = shop.item(item_id).slot
    return next(group for group, slots in shop.SALE_GROUPS if slot in slots)


def test_same_day_same_sales_and_two_or_three_per_shelf_tab():
    """9차 F95: 할인은 진열대 칸(종목)마다 2~3개."""
    assert shop.daily_sales(SUMMER_DAY) == shop.daily_sales(SUMMER_DAY)
    groups = [group for group, _ in shop.SALE_GROUPS]
    for offset in range(MONTH):
        sales = shop.daily_sales(SUMMER_DAY + timedelta(days=offset))
        per_group = {group: 0 for group in groups}
        for item_id in sales:
            per_group[_group_of(item_id)] += 1
        assert all(2 <= count <= 3 for count in per_group.values()), per_group
        assert set(sales.values()) <= set(shop.SALE_PERCENTS)


def test_every_slot_is_in_exactly_one_sale_group():
    slots = [slot for _, group_slots in shop.SALE_GROUPS for slot in group_slots]
    assert sorted(slots) == sorted(shop.SLOTS)
    assert [group for group, _ in shop.SALE_GROUPS] == [
        "outfit",
        "hat",
        "effect",
        "trail",
        "desk",
        "pet",
        "room",
    ]


def test_small_tab_gets_only_what_it_has():
    items = (
        shop.Item("only_pet", "pet", "하나뿐", 30, None),
        shop.Item("a", "hat", "가", 10, None),
        shop.Item("b", "hat", "나", 10, None),
        shop.Item("c", "hat", "다", 10, None),
    )
    for offset in range(MONTH):
        sales = shop.daily_sales(SUMMER_DAY + timedelta(days=offset), items)
        assert "only_pet" in sales
        assert 2 <= len(set(sales) & {"a", "b", "c"}) <= 3


def test_sales_change_with_the_day():
    days = [shop.daily_sales(SUMMER_DAY + timedelta(days=offset)) for offset in range(MONTH)]
    changed = sum(1 for before, after in zip(days, days[1:], strict=False) if before != after)
    assert changed >= MIN_DIFFERENT_DAYS


def test_sales_skip_free_and_off_season_items():
    items = (
        shop.Item("free_thing", "hat", "공짜", 0, None),
        shop.Item("santa", "hat", "산타", 20, "christmas"),
        shop.Item("a", "hat", "가", 10, None),
        shop.Item("b", "hat", "나", 10, None),
        shop.Item("c", "hat", "다", 10, None),
    )
    for offset in range(MONTH):
        sales = shop.daily_sales(SUMMER_DAY + timedelta(days=offset), items)
        assert "free_thing" not in sales and "santa" not in sales


@pytest.mark.parametrize(
    ("price", "percent", "expected"), [(10, 30, 7), (5, 40, 3), (1, 40, 1), (8, 20, 6)]
)
def test_sale_price_rounds_down_but_at_least_one(price, percent, expected):
    assert shop.sale_price(price, percent) == expected


@pytest.mark.parametrize(
    ("day", "inside"),
    [
        (date(2026, 12, 1), True),
        (date(2026, 12, 31), True),
        (date(2027, 1, 1), False),
        (date(2026, 11, 30), False),
    ],
)
def test_christmas_season_edges(day, inside):
    season = shop.season_on(day)
    assert (season is not None and season.id == "christmas") is inside


@pytest.mark.parametrize(
    ("day", "inside"),
    [
        (date(2026, 12, 19), False),
        (date(2026, 12, 20), True),
        (date(2027, 1, 5), True),
        (date(2027, 1, 6), False),
    ],
)
def test_season_crossing_the_year(day, inside):
    assert (shop.season_on(day, SEASONS) is not None) is inside


def test_season_items_only_on_shelf_in_season():
    summer = {entry.id for entry in shop.on_shelf(SUMMER_DAY)}
    winter = {entry.id for entry in shop.on_shelf(CHRISTMAS_DAY)}
    assert "santa_suit" not in summer and "santa_suit" in winter
    assert "hoodie" in summer and "hoodie" in winter


def test_catalog_file_is_valid():
    assert len(shop.catalog()) == len({entry.id for entry in shop.catalog()})
    assert all(entry.slot in shop.SLOTS and entry.price > 0 for entry in shop.catalog())


@pytest.mark.parametrize(
    "raw",
    [
        [
            {"id": "a", "slot": "hat", "label": "가", "price": 1},
            {"id": "a", "slot": "hat", "label": "나", "price": 1},
        ],
        [{"id": "a", "slot": "cape", "label": "가", "price": 1}],
        [{"id": "a", "slot": "hat", "label": "가", "price": -1}],
        [{"id": "a", "slot": "hat", "label": "가", "price": 1, "season": "summer"}],
        [{"id": "a", "slot": "hat", "label": "가", "price": 1, "sides": True}],
        [{"id": "a", "slot": "furniture", "label": "가", "price": 1, "size": [2, 1], "sides": 1}],
        {"id": "a"},
    ],
)
def test_bad_item_file_stops_start(raw):
    with pytest.raises(SystemExit):
        shop._parse_items(raw, shop.SEASONS)


@pytest.mark.parametrize(
    "raw",
    [
        [{"id": "x", "label": "가", "start": "13-01", "end": "12-31"}],
        [{"id": "x", "label": "가", "start": "12", "end": "12-31"}],
        [{"label": "가", "start": "12-01", "end": "12-31"}],
    ],
)
def test_bad_season_file_stops_start(raw):
    with pytest.raises(SystemExit):
        shop._parse_seasons(raw)
