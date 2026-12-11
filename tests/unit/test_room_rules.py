"""교실 규칙 단위 시험 (B21 순수 함수, 3단계 F40): 털색 검사·함께 넣어 둘 것·데이터 파일 털색."""

import pytest

from src import shop
from src.errors import ValidationError
from src.room import MAX_PLACED, check_variant, to_put_away
from src.shop import Item

CAT = Item("cat", "pet", "고양이", 60, None, (("cheese", "치즈"), ("black", "검정")))
SOFA = Item("sofa", "furniture", "소파", 40, None)


def _many(slot: str, count: int) -> list[Item]:
    return [Item(f"{slot}{index}", slot, "x", 1, None) for index in range(count)]


def test_variant_must_be_one_of_the_choices():
    assert check_variant(CAT, "black") == "black"
    for wrong in (None, "pink", 3):
        with pytest.raises(ValidationError, match="털색"):
            check_variant(CAT, wrong)


def test_item_without_variants_takes_none_only():
    assert check_variant(SOFA, None) is None
    with pytest.raises(ValidationError):
        check_variant(SOFA, "cheese")


@pytest.mark.parametrize("slot", ["floor", "wall", "rug"])
def test_only_one_slots_put_away_the_old_one(slot):
    old, new = _many(slot, 2)
    placed = [old, SOFA, *_many("floor" if slot != "floor" else "wall", 1)]
    assert to_put_away(placed, new) == [old.id]
    assert to_put_away([new], new) == []  # 이미 놓인 자기 자신은 넣어 두지 않는다


@pytest.mark.parametrize("slot", ["furniture", "pet"])
def test_furniture_and_pets_have_a_limit(slot):
    limit = MAX_PLACED[slot]
    full = _many(slot, limit)
    with pytest.raises(ValidationError, match="넣어 두고"):
        to_put_away(full, Item("new", slot, "x", 1, None))
    assert to_put_away(full[:-1], Item("new", slot, "x", 1, None)) == []
    assert to_put_away(full, full[0]) == []  # 이미 놓인 것을 다시 놓는 것은 수를 늘리지 않는다
    assert to_put_away(full + _many("rug", 1), _many("wall", 1)[0]) == []


def test_catalog_variants_only_on_pets():
    for entry in shop.catalog():
        if entry.variants:
            assert entry.slot == "pet"
            assert len({choice_id for choice_id, _ in entry.variants}) == len(entry.variants)
    assert len(shop.item("cat").variants) == len(shop.item("dog").variants) == 4


@pytest.mark.parametrize(
    "raw",
    [
        [
            {
                "id": "a",
                "slot": "hat",
                "label": "가",
                "price": 1,
                "variants": [{"id": "x", "label": "엑"}],
            }
        ],
        [{"id": "a", "slot": "pet", "label": "가", "price": 1, "variants": []}],
        [{"id": "a", "slot": "pet", "label": "가", "price": 1, "variants": [{"id": "x"}]}],
        [
            {
                "id": "a",
                "slot": "pet",
                "label": "가",
                "price": 1,
                "variants": [{"id": "x", "label": "엑"}, {"id": "x", "label": "엑2"}],
            }
        ],
    ],
)
def test_bad_variants_stop_start(raw):
    with pytest.raises(SystemExit):
        shop._parse_items(raw, shop.SEASONS)
