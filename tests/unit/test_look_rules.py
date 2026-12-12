"""B8 모습·책상 검사 단위 시험 (DB 없음)."""

import pytest

from src.characters import check_desk, check_look, default_desk, look_from_preset
from src.errors import ValidationError

COLORS = {"skin": "#ffeedd", "hair": "#112233", "outfit": "#abcdef"}


def test_free_values_and_defaults_pass_without_owning_anything():
    look = check_look({"base": "human", "colors": COLORS}, set())
    assert look["hair"] == "short" and look["outfit"] == "tshirt" and look["hat"] == "none"
    assert (
        check_look({"base": "fox", "colors": COLORS, "hat": "headset"}, set())["hat"] == "headset"
    )
    assert check_desk({}, set()) == default_desk()


def test_human_ignores_pattern_and_animal_ignores_hair():
    human = check_look(
        {"base": "human", "hair": "bowl", "pattern": "spots", "colors": COLORS}, set()
    )
    animal = check_look(
        {"base": "cat", "hair": "bowl", "pattern": "spots", "colors": COLORS}, set()
    )
    assert (human["hair"], human["pattern"]) == ("bowl", "none")
    assert (animal["hair"], animal["pattern"]) == ("none", "spots")


@pytest.mark.parametrize(
    "change",
    [
        {"base": "dragon"},
        {"glasses": "monocle"},
        {"pattern": "plaid", "base": "cat"},
        {"outfit": "hoodie"},
        {"effect": "rainbow"},
        {"trail": 3},
    ],
)
def test_unknown_or_unowned_values_rejected(change):
    with pytest.raises(ValidationError):
        check_look({"base": "human", "colors": COLORS, **change}, set())


def test_owned_item_only_in_its_slot():
    assert (
        check_look({"base": "human", "colors": COLORS, "outfit": "hoodie"}, {"hoodie"})["outfit"]
        == "hoodie"
    )
    with pytest.raises(ValidationError):
        check_look({"base": "human", "colors": COLORS, "hat": "hoodie"}, {"hoodie"})
    with pytest.raises(ValidationError):
        check_desk({"figure": "coffee"}, {"coffee"})
    with pytest.raises(ValidationError):
        check_desk("wood", set())


def test_legacy_preset_becomes_same_look():
    look = look_from_preset("bunny_bun", COLORS, "glasses")
    assert (look["base"], look["hair"], look["glasses"], look["hat"]) == (
        "human",
        "bun",
        "round",
        "none",
    )
    animal = look_from_preset("kitty", COLORS, "ribbon")
    assert (animal["base"], animal["hair"], animal["hat"]) == ("cat", "none", "ribbon")


def test_monitor_topper_slot():
    # 5차 F62: 모니터 위 칸은 산 topper 만, 빠지면 없음
    assert check_desk({}, set())["topper"] == "none"
    assert check_desk({"topper": "topper_duck"}, {"topper_duck"})["topper"] == "topper_duck"
    with pytest.raises(ValidationError):
        check_desk({"topper": "topper_duck"}, set())
    with pytest.raises(ValidationError):
        check_desk({"topper": "coffee"}, {"coffee"})
