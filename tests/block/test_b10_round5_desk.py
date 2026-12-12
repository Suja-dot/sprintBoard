"""B10 frontend 시험 (5차 F61·F62): 책상 물건 크기와 모니터 위 장식.

정적 파일만 읽는다.
"""

import re
from pathlib import Path

from src import shop

STATIC = Path(__file__).resolve().parents[2] / "src" / "static"
JS_DIR = STATIC / "js"
CSS_DIR = STATIC / "css"
TOPPER_SLOT = "topper"
ITEM_SCALE = 0.6  # 책상 물건 칸 = 캐릭터 칸 × 0.6
TOPPER_SCALE = 0.45  # 모니터 위 장식 칸 = 캐릭터 칸 × 0.45


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _rule(css: str, selector: str) -> str:
    block = css[css.index(f"{selector} {{") :]
    return block[: block.index("}")]


def _table(text: str, start: str) -> str:
    block = text[text.index(start) :]
    return block[: block.index("\n};")]


def test_desk_items_use_a_smaller_cell_than_the_character():
    office_css = _read(CSS_DIR / "office.css")
    items = _rule(office_css, ".desk-items")
    assert f"--item-cell: calc(var(--cell) * {ITEM_SCALE})" in items
    assert "var(--item-cell" in _rule(office_css, ".desk-item")
    # 진열대 카드·꾸미기 칸의 그림은 지금 크기 그대로(따로 정한 너비)
    assert ".shelf-art :is(.monitor, .desk-item) {" in office_css


def test_every_topper_has_art_and_lights_blink():
    toppers = [entry.id for entry in shop.catalog() if entry.slot == TOPPER_SLOT]
    assert len(toppers) == 8
    art = _read(JS_DIR / "look-art.js")
    desk_items = _table(art, "export const DESK_ITEMS")
    for item_id in toppers:
        rows = re.search(rf"\n  {item_id}: \[([^\]]*)\]", desk_items)
        assert rows, item_id
        widths = {len(row) for row in re.findall(r'"([^"]*)"', rows.group(1))}
        assert len(widths) == 1, item_id  # 픽셀 지도는 줄마다 너비가 같다
    blinks = _table(art, "export const BLINKS")
    assert "topper_lights:" in blinks
    assert "BLINKS[itemId]" in _read(JS_DIR / "character.js")


def test_topper_sits_on_the_monitor():
    desk_view = _read(JS_DIR / "desk-view.js")
    assert 'const ON_MONITOR = ["topper"]' in desk_view
    assert "monitor-slot monitor-slot-${desk.monitor}" in desk_view
    assert "drawMonitor(working, desk.monitor)" in desk_view
    office_css = _read(CSS_DIR / "office.css")
    slot = _rule(office_css, ".desk-top .monitor-slot")
    assert "position: absolute" in slot
    topper = _rule(office_css, ".monitor-slot .desk-item.desk-topper")
    assert f"--topper-cell: calc(var(--cell) * {TOPPER_SCALE})" in topper
    assert "bottom: calc(100% - var(--topper-cell))" in topper
    assert ".monitor-slot-monitor_two .desk-item.desk-topper {" in office_css


def test_decorate_page_has_a_topper_choice():
    me_js = _read(JS_DIR / "me.js")
    assert 'topper: "모니터 위"' in me_js
    order = next(row for row in me_js.splitlines() if row.startswith("const DESK_ORDER"))
    assert f'"{TOPPER_SLOT}"' in order


def test_blinking_lights_stop_for_reduced_motion():
    office_css = _read(CSS_DIR / "office.css")
    assert "opacity: 0" in _rule(office_css, ".desk-item .blink-b")  # 두 번째 프레임은 숨긴 채 시작
    animated = office_css[office_css.rindex(".desk-item .blink-b {") :]
    assert "animation: frame-b 1s steps(1) infinite" in animated[: animated.index("}")]
    character_css = _read(CSS_DIR / "character.css")
    at = character_css.index("  .desk-item .blink-b {")
    media = character_css.rindex("@media (prefers-reduced-motion: reduce)", 0, at)
    assert "\n}\n" not in character_css[media:at]  # 같은 미디어 블록 안
    assert "display: none" in character_css[at : character_css.index("}", at)]
