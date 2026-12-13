"""B8 characters 블록 시험: 바탕·옷장 모습(look), 내 책상(desk), 업로드 얼굴, 기본 캐릭터."""

from datetime import date, datetime, timezone

import pytest

from src import characters, coins, shop
from src.errors import ValidationError
from tests.conftest import give_coins, image_bytes

COLORS = {"skin": "#ffeedd", "hair": "#112233", "outfit": "#abcdef"}
HUMAN_LOOK = {
    "base": "human",
    "hair": "ponytail",
    "eyes": "smile",
    "glasses": "horn",
    "colors": COLORS,
    "hat": "ribbon",
}
OUTSIDE_SEASON = date(2026, 6, 1)
NOW = datetime(2026, 6, 1, 3, tzinfo=timezone.utc)
RICH = 500


def test_default_character_differs_by_user(conn, people):
    first = characters.get_character(conn, people["owner"].id)
    second = characters.get_character(conn, people["member"].id)
    assert first["kind"] == "preset" and first["has_photo"] is False
    assert first["look"] != second["look"]
    assert first["desk"] == characters.default_desk()


def test_save_look_keeps_human_and_animal_rules(conn, people):
    user_id = people["member"].id
    saved = characters.save_look(conn, user_id, {**HUMAN_LOOK, "pattern": "spots"})
    assert saved["look"]["hair"] == "ponytail" and saved["look"]["pattern"] == "none"
    animal = characters.save_look(
        conn, user_id, {**HUMAN_LOOK, "base": "panda", "pattern": "socks"}
    )
    assert animal["look"]["hair"] == "none" and animal["look"]["pattern"] == "socks"
    assert characters.get_character(conn, user_id)["look"]["base"] == "panda"


@pytest.mark.parametrize(
    "change",
    [
        {"base": "dragon"},
        {"hair": "mohawk"},
        {"eyes": "laser"},
        {"colors": {"skin": "#fff"}},
        {"outfit": "cape"},
        {"hat": "crown"},
        {"outfit": "crown"},
    ],
)
def test_bad_or_unowned_look_rejected(conn, people, change):
    with pytest.raises(ValidationError):
        characters.save_look(conn, people["member"].id, {**HUMAN_LOOK, **change})


def test_bought_items_can_be_worn_and_placed(conn, people):
    user_id = people["member"].id
    give_coins(conn, user_id, RICH)
    for item_id in ("crown", "hoodie", "sparkle", "footprints", "monitor_two", "coffee"):
        shop.buy(conn, user_id, shop.Order(item_id), OUTSIDE_SEASON, NOW)
    look = {
        **HUMAN_LOOK,
        "hat": "crown",
        "outfit": "hoodie",
        "effect": "sparkle",
        "trail": "footprints",
    }
    worn = characters.save_look(conn, user_id, look)["look"]
    assert (worn["hat"], worn["outfit"], worn["effect"], worn["trail"]) == (
        "crown",
        "hoodie",
        "sparkle",
        "footprints",
    )
    desk = characters.save_desk(conn, user_id, {"monitor": "monitor_two", "drink": "coffee"})
    assert desk == {**characters.default_desk(), "monitor": "monitor_two", "drink": "coffee"}
    with pytest.raises(ValidationError):
        characters.save_desk(conn, user_id, {"food": "donut"})  # 안 산 것
    with pytest.raises(ValidationError):
        characters.save_desk(conn, user_id, {"drink": "hoodie"})  # 다른 칸 상품
    assert coins.coins_of(conn, user_id) < RICH


def test_season_item_bought_in_season_is_still_worn_after_it(conn, people):
    # F39: 시즌이 지나 진열에서 빠져도 이미 산 것은 입을 수 있다
    user_id = people["member"].id
    give_coins(conn, user_id, RICH)
    shop.buy(conn, user_id, shop.Order("santa_hat"), date(2026, 12, 24), NOW)
    assert "santa_hat" not in {entry.id for entry in shop.on_shelf(OUTSIDE_SEASON)}
    worn = characters.save_look(conn, user_id, {**HUMAN_LOOK, "hat": "santa_hat"})["look"]
    assert worn["hat"] == "santa_hat"


def test_upload_keeps_body_and_can_be_cleared(conn, people):
    user_id = people["member"].id
    characters.save_look(conn, user_id, HUMAN_LOOK)
    uploaded = characters.save_upload(conn, user_id, image_bytes("JPEG", (300, 200)))
    assert uploaded["kind"] == "upload" and uploaded["has_photo"] is True
    assert uploaded["look"]["hair"] == "ponytail"
    assert characters.avatar_png(conn, user_id).startswith(b"\x89PNG")
    # 모습을 바꿔도 사진은 남는다
    recolored = characters.save_look(conn, user_id, {**HUMAN_LOOK, "hair": "buzz"})
    assert recolored["has_photo"] is True
    cleared = characters.clear_upload(conn, user_id)
    assert cleared["has_photo"] is False and cleared["look"]["hair"] == "buzz"
    assert characters.avatar_png(conn, user_id) is None


def test_look_catalog_has_choices_and_eight_quick_starts():
    catalog = characters.look_catalog()
    assert len(catalog["quick"]) == len(characters.PRESETS)
    assert len(catalog["hair"]) == len(characters.HAIR_STYLES)
    assert catalog["bases"][0] == "human" and len(catalog["bases"]) == 1 + len(characters.ANIMALS)
    assert "ribbon" in catalog["free_wear"]["hat"]
    # 시즌 상품도 이름표가 있다 (시즌이 지나도 옷장에 보여야 해서)
    labels = {entry["id"]: entry for entry in catalog["items"]}
    assert labels["santa_hat"]["slot"] == "hat" and labels["santa_hat"]["label"]
    assert len(labels) == len(shop.catalog())


def test_desk_saved_before_topper_reads_as_none(conn, people):
    # 5차 F62: topper 칸이 생기기 전에 저장한 책상(JSON 에 칸 없음)도 없음으로 읽힌다
    user_id = people["member"].id
    characters.save_desk(conn, user_id, {})
    conn.execute(
        "UPDATE characters SET desk_json = ? WHERE user_id = ?",
        ('{"color": "wood", "monitor": "laptop"}', user_id),
    )
    conn.commit()
    assert characters.get_character(conn, user_id)["desk"]["topper"] == "none"


def test_bought_topper_sits_on_my_desk(conn, people):
    user_id = people["member"].id
    give_coins(conn, user_id, RICH)
    shop.buy(conn, user_id, shop.Order("topper_cat"), OUTSIDE_SEASON, NOW)
    desk = characters.save_desk(conn, user_id, {"topper": "topper_cat"})
    assert desk == {**characters.default_desk(), "topper": "topper_cat"}


def test_desk_side_defaults_to_none_and_old_desks_read_as_none(conn, people):
    # 8차 F85: 책상 옆 가구 칸은 기본 없음, side 칸이 생기기 전에 저장한 책상도 없음으로 읽힌다
    user_id = people["member"].id
    assert characters.default_desk()["side"] == "none"
    characters.save_desk(conn, user_id, {})
    conn.execute(
        "UPDATE characters SET desk_json = ? WHERE user_id = ?",
        ('{"color": "wood", "monitor": "laptop", "topper": "none"}', user_id),
    )
    conn.commit()
    assert characters.get_character(conn, user_id)["desk"]["side"] == "none"


def test_only_bought_side_furniture_stands_by_my_desk(conn, people):
    user_id = people["member"].id
    with pytest.raises(ValidationError):
        characters.save_desk(conn, user_id, {"side": "side_desk"})
    give_coins(conn, user_id, RICH)
    shop.buy(conn, user_id, shop.Order("side_desk"), OUTSIDE_SEASON, NOW)
    desk = characters.save_desk(conn, user_id, {"side": "side_desk"})
    assert desk == {**characters.default_desk(), "side": "side_desk"}
