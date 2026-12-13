"""8차 피드백 2단계 B10 (F87~F91) — 정적 파일 시험.

쉼터 칸 바닥(lounge-grid.js)·옮기기 모드(lounge-edit.js)·가구를 지나지 않는 길 찾기·가구 쓰는 법·
새 가구 10종 그림·꾸미기 묶음 넷. JS 동작 자체는 화면 스크립트(Playwright)로 확인한다
(DESIGN 'JS 자동 시험').
"""

import re

from src import shop
from tests.block.static_helpers import CSS_DIR, JS_DIR, STATIC, read, rule

GRID_EXPORTS = (
    "blockedCells",
    "packLayout",
    "findPath",
    "corners",
    "nearestFree",
    "useSpots",
    "freeSpot",
    "fits",
)
NEW_FURNITURE = (
    "round_table",
    "armchair",
    "piano",
    "vending_machine",
    "ping_pong",
    "arcade",
    "treadmill",
    "fridge",
    "aquarium",
    "dart_board",
)
# 쓰는 중에만 움직이는 그림이 있는 새 가구 (누가 쓰면 건반·공·화면·벨트가 움직인다)
USE_ANIMATED = ("piano", "ping_pong", "arcade", "treadmill")
STANDING_POSES = {"standing", "front"}


def _uses() -> dict[str, str]:
    wander = read(JS_DIR / "wander.js")
    block = wander[wander.index("const USES = {") :]
    block = block[: block.index("\n};")]
    return dict(re.findall(r"^  (\w+): (\{.*?\}),?$", block, re.M | re.S))


def _body_poses() -> set[str]:
    character = read(JS_DIR / "character.js")
    block = character[character.index("const BODY_POSES = {") :]
    block = block[: block.index("\n};")]
    return set(re.findall(r'^  "?([\w-]+)"?:', block, re.M))


def _art(name: str) -> str:
    art = read(JS_DIR / "room-art.js")
    piece = art[art.index(f"\n  {name}: {{") :]
    return piece[: piece.index("\n  },")]


def test_lounge_grid_exports_the_floor_helpers():
    grid = read(JS_DIR / "lounge-grid.js")
    for name in GRID_EXPORTS:
        assert re.search(rf"export function {name}\(", grid), name
    assert "export const LOUNGE_COLS = 64;" in grid
    assert "export const LOUNGE_ROWS = 12;" in grid


def test_walkers_and_pets_route_on_the_grid_not_levels():
    for name in ("wander.js", "pets.js"):
        text = read(JS_DIR / name)
        assert "levels" not in text and "gates" not in text, name
    wander = read(JS_DIR / "wander.js")
    assert "findPath(" in wander and "nearestFree(" in wander


def test_lounge_places_pieces_on_tiles_with_cssom():
    lounge = read(JS_DIR / "lounge.js")
    assert 'node.style.setProperty("--x", item.x)' in lounge
    assert 'floor.style.setProperty("--cols", layout.cols)' in lounge
    assert "packLayout(" in lounge and "lounge-packed" in lounge
    css = read(CSS_DIR / "room.css")
    piece = rule(css, ".lounge-piece")
    assert "position: absolute" in piece and "calc(var(--x) * 1rem)" in piece
    assert "calc(var(--cols, 64) * 1rem)" in rule(css, ".lounge-floor")


def test_move_mode_uses_pointer_keyboard_and_saves_layout():
    edit = read(JS_DIR / "lounge-edit.js")
    for needle in (
        "setPointerCapture",
        "pointermove",
        "pointerup",
        "pointercancel",
        "ArrowLeft",
        "Escape",
        "/room/layout",
        'method: "PUT"',
        "lounge-bad",
        "lounge-editing",
        "CONFLICT = 409",
    ):
        assert needle in edit, needle
    assert "옮기기${facing}, 가로 ${piece.x} 세로 ${piece.y}" in edit  # 8차 F92: 방향이 끼어든다
    assert "pause(on)" in edit and "lounge.setEditing(true)" in edit


def test_move_bar_and_button_markup():
    office = read(STATIC.parent / "templates" / "office.html")
    for needle in (
        'id="lounge-edit-bar"',
        'id="lounge-edit-save"',
        'id="lounge-edit-cancel"',
        'id="lounge-edit-error"',
        'id="decor-move"',
    ):
        assert needle in office, needle
    decor = read(JS_DIR / "decor.js")
    assert "넓은 화면에서 옮길 수 있어요" in decor and "가구는 12개까지" in decor
    assert "mover.packed()" in decor and "room.can_buy" in decor


def test_move_mode_css_outlines_and_grid():
    css = read(CSS_DIR / "room.css")
    assert "var(--danger)" in rule(css, ".lounge-editing .lounge-piece.lounge-bad")
    assert "repeating-linear-gradient" in rule(css, ".lounge-editing .lounge-floor")
    assert "touch-action: none" in rule(css, '.lounge-editing .lounge-piece[role="button"]')
    assert "display: none" in rule(css, ".lounge-editing .lounge-auto")


def test_every_lounge_furniture_has_a_drawable_use():
    uses = _uses()
    drawable = _body_poses() | STANDING_POSES
    furniture = [item.id for item in shop.catalog() if item.slot == "furniture"]
    for name in NEW_FURNITURE:
        assert name in uses, name
    for name, use in uses.items():
        assert name in furniture, name
        for pose in re.findall(r'pose: "([\w-]+)"', use):
            assert pose in drawable, (name, pose)


def test_use_animated_furniture_moves_only_in_use():
    for name in USE_ANIMATED:
        assert "use: true" in _art(name), name
    css = read(CSS_DIR / "room.css")
    assert ".lounge-piece:not(.in-use) .room-use :is(.room-frame-a, .room-frame-b)" in css


def test_new_furniture_art_is_drawn():
    for name in NEW_FURNITURE:
        art = _art(name)
        rows = re.findall(r'"([^"]+)"', art[art.index("rows: [") : art.index("]")])
        assert rows and len({len(row) for row in rows}) == 1, name


def test_room_sections_split_floor_and_wall():
    view = read(JS_DIR / "room-view.js")
    sections = '[["furniture", "가구"], ["floor", "바닥"], ["wall", "벽"], ["deco", "장식"]]'
    assert f"ROOM_SECTIONS = {sections}" in view
    section = view[view.index("export function roomSection") :]
    section = section[: section.index("\n}")]
    assert 'if (item.slot === "wall") return "wall";' in section
    assert 'SURFACE_SLOTS.has(item.slot)) return "floor"' in section


def test_every_use_pose_has_a_spoken_label():
    """쓰는 자세마다 화면 읽기 이름이 있다 (없으면 그 자세로 바꿀 때 사람 그림이 깨진다)."""
    office = read(JS_DIR / "office.js")
    labels = office[office.index("const POSE_LABELS = {") :]
    labels = set(re.findall(r'^  "?([\w-]+)"?:', labels[: labels.index("\n};")], re.M))
    for name, use in _uses().items():
        for pose in re.findall(r'pose: "([\w-]+)"', use):
            assert pose in labels, (name, pose)
