"""교실 규칙 단위 시험 (B21 순수 함수, 3단계 F40·4차 F54).

털색 검사·함께 넣어 둘 것·데이터 파일 털색·동물 고르기(사람마다 돌아가며).
"""

import pytest

from src import shop
from src.errors import ValidationError
from src.room import MAX_PLACED, MAX_ROOM_PETS, round_robin, to_put_away
from src.shop import Item, check_variant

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


def test_pets_are_no_longer_room_items():
    assert "pet" not in shop.ROOM_SLOTS
    assert "pet" not in MAX_PLACED
    assert shop.PET_SLOTS == ("pet",)


@pytest.mark.parametrize("slot", ["furniture"])
def test_furniture_has_a_limit(slot):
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


def _pets(owner: int, count: int) -> list[dict]:
    return [{"owner_id": owner, "item_id": f"pet{index}"} for index in range(count)]


def test_round_robin_takes_one_from_each_person_in_turn():
    chosen = round_robin([_pets(1, 3), _pets(2, 1), _pets(3, 2)])
    assert [pet["owner_id"] for pet in chosen] == [1, 2, 3, 1, 3, 1]


def test_round_robin_stops_at_the_limit_and_skips_people_without_pets():
    groups = [_pets(1, 6), [], _pets(3, 6)]
    chosen = round_robin(groups)
    assert len(chosen) == MAX_ROOM_PETS == 8
    assert {pet["owner_id"] for pet in chosen} == {1, 3}
    assert sum(pet["owner_id"] == 1 for pet in chosen) == 4
    assert round_robin([_pets(1, 3)], limit=2) == _pets(1, 2)
    assert round_robin([]) == []
    assert round_robin([[], []]) == []
