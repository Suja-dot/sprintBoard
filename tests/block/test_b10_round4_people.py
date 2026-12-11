"""B10 frontend 블록 시험 (4차 F54·F56): 매점에 함께 있기·애완동물 따라다니기.

걷기·자리 고르기 같은 브라우저 동작은 PROGRESS.md 의 화면 확인으로 보고,
여기서는 정적 파일의 약속을 본다.
"""

import re
from pathlib import Path

from tests.block.conftest import login

SRC = Path(__file__).resolve().parents[2] / "src"
JS = SRC / "static" / "js"


def _js(name: str) -> str:
    return (JS / name).read_text(encoding="utf-8")


def test_hall_and_shop_share_the_presence_loop():
    loop = _js("presence-loop.js")
    assert '"/api/hall/here"' in loop and '"/api/hall/leave"' in loop
    assert "BEAT_MS = 3000" in loop
    for user in ("lobby.js", "shop-people.js"):
        text = _js(user)
        assert 'from "./presence-loop.js"' in text, user
        assert 'api("/api/hall/here"' not in text, f"{user} 가 신호를 따로 보낸다"


def test_shop_sends_place_and_browsing_with_ten_second_window():
    text = _js("shop-people.js")
    assert re.search(r'place:\s*"shop",\s*browsing:\s*isBrowsing\(\)', text)
    assert "BROWSE_WINDOW_MS = 10000" in text
    for panel in ('byId("shop-shelf")', 'byId("buy-dialog")'):
        assert panel in text  # 진열대·사기 창을 만지면 보는 중
    assert "startShopPeople(walker" in _js("shop.js")


def test_shop_has_no_click_to_walk():
    text = _js("shop-people.js")
    assert not re.search(
        r'(shop-hall|shop-people|layer)"?\)?\.addEventListener\("(click|pointerdown)"', text
    )
    assert 'byId("shop-hall")' not in text


def test_shop_spots_tables_and_poses():
    text = _js("shop-people.js")
    assert re.search(
        r"COUNTS = \{ front: \d+, seat: 4, standby: \d+ \}", text
    )  # 테이블 둘 × 의자 둘
    for pose in ('"tilt"', '"eating-side"', '"sitting-side"', '"eating"'):
        assert pose in text, pose
    character = _js("character.js")
    for pose in ('"tilt"', '"sitting-side"', '"eating-side"', "eating:"):
        assert pose in character, pose
    art = _js("shop-art.js")
    assert "export function drawShopTable" in art and "export function drawShopChair" in art
    css = (SRC / "static" / "css" / "office.css").read_text(encoding="utf-8")
    assert ".char-tilt .char-head" in css and ".shop-people > .shop-piece" in css


def test_pets_follow_with_eight_per_screen_mine_first():
    text = _js("pet-follow.js")
    assert "MAX_PETS = 8" in text and "export function choosePets" in text
    hall = _js("hall-people.js")
    assert "follow.sync([mine()," in hall  # 내 동물 먼저
    lobby = _js("lobby.js")
    assert "createPetFollow" in lobby and 'api("/api/me")' in lobby
    shop = _js("shop-people.js")
    assert "createPetFollow" in shop and "myPets" in shop


def test_reduced_motion_places_without_walking():
    assert "reduced()" in _js("pet-follow.js") and "REDUCED_POSE" in _js("pet-follow.js")
    shop = _js("shop-people.js")
    assert "prefers-reduced-motion: reduce" in shop
    assert re.search(r"if \(reduced\(\) \|\| !started\) \{\s*walker\.plan \+= 1;\s*put\(", shop)


def test_shop_page_has_people_layer(app):
    client = login(app.test_client(), "member")
    html = client.get("/shop").get_data(as_text=True)
    assert 'id="shop-people"' in html and "people-layer" in html
