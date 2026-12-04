"""B8 characters 블록 시험: 프리셋 저장, 업로드 얼굴, 기본 캐릭터."""

import pytest

from src import characters
from src.errors import ValidationError
from tests.conftest import image_bytes

COLORS = {"skin": "#ffeedd", "hair": "#112233", "outfit": "#abcdef"}


def test_default_character_differs_by_user(conn, people):
    first = characters.get_character(conn, people["owner"].id)
    second = characters.get_character(conn, people["member"].id)
    assert first["kind"] == "preset"
    assert first["has_photo"] is False
    assert first["preset_key"] != second["preset_key"]


def test_save_preset(conn, people):
    saved = characters.save_preset(conn, people["member"].id, "kitty", COLORS, "ribbon")
    assert saved["species"] == "cat"
    assert saved["colors"] == COLORS
    assert saved["accessory"] == "ribbon"


def test_bad_preset_or_colors_rejected(conn, people):
    with pytest.raises(ValidationError):
        characters.save_preset(conn, people["member"].id, "dragon", COLORS, None)
    with pytest.raises(ValidationError):
        characters.save_preset(conn, people["member"].id, "kitty", {"skin": "#fff"}, None)


def test_upload_keeps_body_and_can_be_cleared(conn, people):
    user_id = people["member"].id
    characters.save_preset(conn, user_id, "bear", COLORS, "hat")
    uploaded = characters.save_upload(conn, user_id, image_bytes("JPEG", (300, 200)))
    assert uploaded["kind"] == "upload"
    assert uploaded["has_photo"] is True
    assert uploaded["preset_key"] == "bear"
    assert characters.avatar_png(conn, user_id).startswith(b"\x89PNG")
    # 몸 색을 바꿔도 사진은 남는다
    recolored = characters.save_preset(conn, user_id, "bear", {**COLORS, "outfit": "#000000"}, None)
    assert recolored["has_photo"] is True
    cleared = characters.clear_upload(conn, user_id)
    assert cleared["has_photo"] is False
    assert characters.avatar_png(conn, user_id) is None


def test_catalog_lists_eight_presets():
    catalog = characters.preset_catalog()
    assert len(catalog["presets"]) == 8
    assert "none" in catalog["accessories"]
