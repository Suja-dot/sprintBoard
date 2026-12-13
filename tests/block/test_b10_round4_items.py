"""B10 frontend 시험 (4차 F54·F55): 상품 둘째 묶음의 그림·칸이 서버 데이터와 맞는지.

정적 파일만 읽는다.
"""

import re
from pathlib import Path

from src import characters, shop

STATIC = Path(__file__).resolve().parents[2] / "src" / "static"
JS_DIR = STATIC / "js"
CSS_DIR = STATIC / "css"
FIRE_TASKS = 3  # 진행중 일이 이보다 많으면 불꽃


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _table(text: str, start: str) -> str:
    block = text[text.index(start) :]
    return block[: block.index("\n};")]


def test_desk_has_a_place_for_every_server_desk_slot():
    """책상 칸(서버 DESK_KEYS)마다 상판 자리(desk-view.js)와 꾸미기 칸 순서(me.js)가 있다.

    상판 양 끝(DESK_SIDES)이나 모니터 윗변(ON_MONITOR, 5차 F62) 중 꼭 한 곳에 놓인다.
    """
    desk_view = _read(JS_DIR / "desk-view.js")

    def keys_of(prefix: str) -> list[str]:
        line = next(row for row in desk_view.splitlines() if row.startswith(prefix))
        return re.findall(r'"(\w+)"', line)

    on_sides, on_monitor = keys_of("const DESK_SIDES"), keys_of("const ON_MONITOR")
    assert not set(on_sides) & set(on_monitor)
    assert len(on_sides) + len(on_monitor) == len(set(on_sides) | set(on_monitor))
    # 8차(F85) 책상 옆 가구(side)는 상판 위가 아니라 책상 오른쪽 바닥에 선다(sideFurniture)
    assert "sideFurniture(desk)" in desk_view
    beside = {"color", "monitor", "side"}
    assert set(on_sides) | set(on_monitor) == set(characters.DESK_KEYS) - beside
    me_js = _read(JS_DIR / "me.js")
    order_line = next(row for row in me_js.splitlines() if row.startswith("const DESK_ORDER"))
    assert set(re.findall(r'"(\w+)"', order_line)) == set(characters.DESK_KEYS)
    titles = _table(me_js + "\n};", "const DESK_TITLES")
    assert all(f"{slot}:" in titles for slot in shop.DESK_SLOTS)


def test_fire_effect_burns_only_for_busy_people():
    """불꽃(F55)은 busyOnly 표시 → 교실 사람 노드에 진행중 일이 3개 넘을 때만 .on-fire."""
    art = _read(JS_DIR / "look-art.js")
    effects = _table(art, "export const EFFECTS")
    fire = effects[effects.index("  fire: {") :]
    assert "busyOnly: true" in fire[: fire.index("}")]
    assert 'effect.busyOnly ? " fx-busy-only"' in _read(JS_DIR / "character.js")
    css = _read(CSS_DIR / "character.css")
    assert ":is(.person, .hall-me):not(.on-fire) .fx-busy-only {" in css
    office = _read(JS_DIR / "office.js")
    assert f"const FIRE_TASKS = {FIRE_TASKS};" in office
    assert 'member.doing_count > FIRE_TASKS) person.classList.add("on-fire")' in office


def test_game_console_is_used_by_two_together():
    """게임기(F55)는 방석 두 자리이고, 둘이 함께일 때만 쓴다. 화면은 쓸 때만 깜박인다."""
    wander = _read(JS_DIR / "wander.js")
    uses = _table(wander, "const USES = {")
    line = next(row for row in uses.splitlines() if row.startswith("  game_console:"))
    assert "seats: 2" in line and "together: true" in line
    assert "if (partner) goUse(partner, id, use, geo);" in wander
    art = _read(JS_DIR / "room-art.js")
    console = art[art.index("  game_console: {") :]
    console = console[: console.index("\n  },")]
    assert "use: true" in console and "seats: [3, 24]" in console
    room_css = _read(CSS_DIR / "room.css")
    # 8차 F87: 가구마다 적던 규칙을 use: true 그림의 room-use 한 규칙으로 묶었다
    assert ".lounge-piece:not(.in-use) .room-use :is(.room-frame-a, .room-frame-b)" in room_css
    assert '" room-use"' in _read(JS_DIR / "room-view.js")


def test_new_pets_have_poses_and_every_fur_colour():
    """토끼·앵무새(F55): 상품 id → 종, 걷기·앉기 자세, 데이터 파일 털색마다 COATS."""
    view = _read(JS_DIR / "room-view.js")
    art = _read(JS_DIR / "room-art.js")
    pets = _table(art, "export const PETS")
    for item_id in ("rabbit", "parrot"):
        assert f'{item_id}: "{item_id}"' in view
        block = pets[pets.index(f"  {item_id}: {{") :]
        block = block[: block.index("\n  },")]
        assert "    walk: [" in block and "    sit: [" in block, item_id
        coats = _table(art, "export const COATS")
        coat = coats[coats.index(f"  {item_id}: {{") :]
        coat = coat[: coat.index("\n  },")]
        for variant, _label in shop.item(item_id).variants:
            assert f"    {variant}: {{" in coat, (item_id, variant)


def test_pets_left_the_room_decor_and_room_slots():
    """애완동물(F54)은 교실 칸이 아니다: 매점 교실 칸 목록·꾸미기 창 소제목에 동물이 없다."""
    view = _read(JS_DIR / "room-view.js")
    sections = next(
        row for row in view.splitlines() if row.startswith("export const ROOM_SECTIONS")
    )
    assert '"pet"' not in sections
    assert 'item.slot === "pet"' not in view
    assert "애완동물은 4마리" not in _read(JS_DIR / "decor.js")


def test_afterimage_trail_copies_the_walker():
    """잔상(F55): walk.js 가 걷는 캐릭터 그림을 베껴 자국에 넣는다. 움직임 줄이기면 찍지 않는다.
    꽃잎·별똥별은 7차(F72)부터 CSS 도형이 아니라 픽셀 그림(round7 시험)."""
    walk = _read(JS_DIR / "walk.js")
    assert 'const GHOST_TRAIL = "afterimage";' in walk
    assert "addGhost(mark, svg, width);" in walk
    assert "if (!kind || reducedMotion.matches) return () => {};" in walk
    css = _read(CSS_DIR / "character.css")
    assert ".trail-afterimage {" in css
