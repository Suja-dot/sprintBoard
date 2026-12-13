"""8차 피드백 3단계 B10 (F92) — 정적 파일 시험.

가구 4종(소파·안락의자·TV·피아노) 옆모습 그림, 왼쪽 보기 거울,
옮기기 모드의 '돌리기'·R 키·못 돌릴 때 알림, 저장에 실리는 방향, 옆으로 돌린 가구에 옆으로 앉기.
JS 동작 자체는 화면 스크립트(Playwright)로 확인한다 (DESIGN 'JS 자동 시험').
"""

import re

from src import shop
from tests.block.static_helpers import CSS_DIR, JS_DIR, STATIC, read, rule, side_block, side_rows

ART_PIXELS_PER_CELL = 4
SIDE_SEATED = ("sofa", "armchair", "piano")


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


def test_side_art_is_a_box_as_tall_as_the_front_width_plus_height():
    # 옆모습: 너비 = 깊이 × 4, 세로는 앞 너비만큼의 바닥 칸(앞 너비 × 4) 이상 — 줄 길이가 모두 같다
    for entry in shop.catalog():
        if not entry.sides:
            continue
        rows = side_rows(entry.id)
        width, depth = entry.size
        assert {len(row) for row in rows} == {depth * ART_PIXELS_PER_CELL}, entry.id
        assert len(rows) >= width * ART_PIXELS_PER_CELL, entry.id


def test_only_furniture_with_side_art_can_turn():
    # 화면이 돌리기 단추를 켜는 가구(그림에 side) == 서버가 돌리기를 받는 가구(sides)
    art = read(JS_DIR / "room-art.js")
    furniture = art[art.index("export const FURNITURE = {") :]
    drawn = set()
    for match in re.finditer(r"^  (\w+): \{$", furniture, re.M):
        piece = furniture[match.end() : furniture.index("\n  },", match.end())]
        if "side: {" in piece:
            drawn.add(match.group(1))
    assert drawn == {entry.id for entry in shop.catalog() if entry.sides}


def test_side_seats_are_points_inside_the_side_art():
    for name in ("sofa", "armchair", "piano"):
        rows = side_rows(name)
        seats = re.search(r"seats: (\[\[.*?\]\])", side_block(name))
        assert seats, name
        for x, y in re.findall(r"\[(\d+), (\d+)\]", seats.group(1)):
            assert 0 <= int(x) < len(rows[0]) and 0 <= int(y) < len(rows), name


def test_furniture_draws_by_facing_and_left_is_a_mirror():
    view = read(JS_DIR / "room-view.js")
    assert "export function furnitureShape(id, facing" in view
    assert 'facing = "front"' in view and "width - 1 - x" in view
    lounge = read(JS_DIR / "lounge.js")
    assert "facing: item.facing" in lounge and "facing-${item.facing}" in lounge
    css = read(CSS_DIR / "room.css")
    assert "transform: scaleX(-1)" in rule(css, ".lounge-piece.facing-left .room-art")


def test_move_mode_has_a_turn_button_r_key_and_blocked_message():
    office = read(STATIC.parent / "templates" / "office.html")
    assert re.search(
        r'<button class="btn" id="lounge-edit-turn" type="button" disabled>돌리기</button>', office
    )
    edit = read(JS_DIR / "lounge-edit.js")
    assert 'const FACING_ORDER = [FRONT, "right", "left"]' in edit
    assert 'const TURN_KEY = "KeyR"' in edit and "event.code === TURN_KEY" in edit
    assert "!event.ctrlKey && !event.metaKey" in edit  # Ctrl+R 새로고침은 막지 않는다
    assert "if (drag || !turnable(piece)) return;" in edit  # 끄는 동안은 돌리지 않는다
    assert "여기서는 돌릴 수 없어요. 빈 곳으로 옮긴 뒤 돌려 주세요." in edit
    assert "`${nameOf(selected)} 돌리기`" in edit
    assert "facing: piece.facing }" in edit  # 저장 본문에 방향


def test_turned_seats_use_side_poses_that_can_be_drawn():
    uses = _uses()
    poses = _body_poses()
    for name in SIDE_SEATED:
        sideways = re.search(r'sideways: \{ pose: "([\w-]+)"', uses[name])
        assert sideways, name
        assert sideways.group(1) in poses, name
    assert "lookAt: true" in uses["piano"]
    grid = read(JS_DIR / "lounge-grid.js")
    assert "if (art.turned) return sideSpots(piece, art, usable);" in grid
    wander = read(JS_DIR / "wander.js")
    assert (
        "Math.hypot(other.x - spot.x, other.y - spot.y) < 1" in wander
    )  # 같은 x 의 두 자리도 가린다
