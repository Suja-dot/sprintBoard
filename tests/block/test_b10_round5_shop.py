"""B10 frontend 블록 시험 (5차 F57·F58·F59·F60·F65).

복도 눈사람 자리, 매점 창구·설비, 진열대 순서·탭, 갸웃.

정적 파일·템플릿을 읽어 계약을 본다. 겹침·움직임은 PROGRESS.md 의 화면 확인(Playwright)으로 본다.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

from tests.block.conftest import login

SRC = Path(__file__).resolve().parents[2] / "src"
JS_DIR = SRC / "static" / "js"
CSS_DIR = SRC / "static" / "css"
PROPS = ("microwave", "vending", "bins")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _rule(css: str, selector: str) -> str:
    """선택자 하나의 첫 규칙 본문 ({ } 안)."""
    start = css.index(f"{selector} {{")
    return css[start : css.index("}", start)]


def _keyframes(css: str, name: str) -> str:
    start = css.index(f"@keyframes {name} {{")
    end = css.index("\n}\n", start)
    return css[start:end]


class _WindowParser(HTMLParser):
    """.shop-window 안에 든 요소 id 들과 그 순서(뒤에서 앞으로)."""

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.inside: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        if self.depth:
            self.depth += 1
            self.inside.append(values.get("id") or ".".join(classes))
        elif "shop-window" in classes:
            self.depth = 1

    def handle_endtag(self, tag: str) -> None:
        if self.depth:
            self.depth -= 1


def _shop_page(app) -> str:
    return login(app.test_client(), "member").get("/shop").get_data(as_text=True)


def test_sale_note_and_outside_stand_are_gone(app):
    """F58: 간판 아래 할인 개수 쪽지와 가게 밖 가판대가 없다."""
    page = _shop_page(app)
    assert 'id="sale-note"' not in page and 'id="shop-stand"' not in page
    shop_js = _read(JS_DIR / "shop.js")
    assert "sale-note" not in shop_js and "오늘의 할인" not in shop_js
    assert ".shop-note" not in _read(CSS_DIR / "office.css")


def test_keeper_and_counter_sit_inside_the_window(app):
    """F58: 창 안 층 순서 — 뒤 선반 → 아주머니 → 매대 → 셔터. 말풍선은 창 밖."""
    parser = _WindowParser()
    parser.feed(_shop_page(app))
    assert parser.inside == ["shop-inside", "shop-keeper", "shop-counter", "shop-shutter"]
    office_css = _read(CSS_DIR / "office.css")
    layers = [_rule(office_css, sel) for sel in (".shop-keeper", ".shop-counter", ".shop-shutter")]
    assert [re.search(r"z-index: (\d+);", body).group(1) for body in layers] == ["1", "2", "3"]
    assert "bottom: 0;" in layers[1] and "left: 0;" in layers[1] and "right: 0;" in layers[1]
    art = _read(JS_DIR / "shop-art.js")
    counter = re.findall(
        r'"([.\w]+)"',
        art[art.index("const COUNTER_ROWS") : art.index("];", art.index("const COUNTER_ROWS"))],
    )
    assert {len(row) for row in counter} == {44}  # 창(44칸) 너비 전체


def test_shop_props_are_drawn_and_hidden_from_readers(app):
    """F59: 전자레인지 장·자판기·휴지통 셋, 누를 수 없고 화면 읽기 도구가 읽지 않는다."""
    page = _shop_page(app)
    assert '<div class="shop-props" id="shop-props" aria-hidden="true">' in page
    for key in PROPS:
        assert f'id="prop-{key}"' in page, key
    art = _read(JS_DIR / "shop-art.js")
    for name in (
        "VENDING_ROWS",
        "VENDING_LIGHT_A",
        "VENDING_LIGHT_B",
        "BIN_ROWS",
        "MICROWAVE_ROWS",
    ):
        block = art[
            art.index(f"const {name} = [") : art.index("];", art.index(f"const {name} = ["))
        ]
        assert len({len(row) for row in re.findall(r'"([.\w]+)"', block)}) == 1, name
    assert "shopProps()" in _read(JS_DIR / "shop.js")
    office_css = _read(CSS_DIR / "office.css")
    assert "pointer-events: none;" in _rule(office_css, ".shop-props")
    narrow = office_css[office_css.index("@media (max-width: 768px)") :]
    assert ".prop-slot-microwave {\n    display: none;" in narrow


def test_prop_lights_stop_for_reduced_motion():
    office_css = _read(CSS_DIR / "office.css")
    start = office_css.index("@media (prefers-reduced-motion: reduce) {\n  .prop-light-a")
    assert "animation: none;" in office_css[start : start + 200]


def test_shelf_puts_season_items_first():
    """F60: 칸 탭은 shelfOrder(시즌 먼저, 나머지 순서 그대로). 교실 탭도 시즌이 맨 앞 —
    10차 F100 부터 소제목 줄 없이 roomOrder 로 이어 놓는다 (실제 순서는 test_b10_round12)."""
    shop_js = _read(JS_DIR / "shop.js")
    assert "function shelfOrder(items) {" in shop_js
    assert "return splitSeason(items).flat();" in shop_js
    assert "shelfOrder(shop.data.items.filter(onTab))" in shop_js
    assert "roomOrder(shop.data.items.filter(isRoomItem))" in shop_js
    room = _read(JS_DIR / "shop-room.js")
    body = room[room.index("export function roomOrder") :]
    assert "const [seasonal, regular] = splitSeason(items);" in body
    assert "return [...seasonal," in body[: body.index("\n}\n")]
    assert "SEASON_SECTION" not in room


def test_selected_shop_tab_has_no_side_lines():
    """F60: 진열대 고른 탭은 노란 바탕만 (옆·위 테두리 그림자 없음). 다른 화면 탭은 그대로."""
    office_css = _read(CSS_DIR / "office.css")
    assert "box-shadow: none;" in _rule(office_css, '.shop-shelf .mode-tab[aria-selected="true"]')
    board_css = _read(CSS_DIR / "board.css")
    assert "box-shadow: var(--px) 0 0 0 var(--ink)" in _rule(
        board_css, '.mode-tab[aria-selected="true"]'
    )


def test_head_tilt_moves_one_cell():
    """F65: SVG 안의 머리는 1px = 그림 칸 하나. 화면 픽셀 토큰(--px)으로 움직이지 않는다."""
    office_css = _read(CSS_DIR / "office.css")
    for name in ("head-tilt", "keeper-nod"):
        frames = _keyframes(office_css, name)
        assert "var(--px)" not in frames, name
    assert "translateX(-1px)" in _keyframes(office_css, "head-tilt")
    assert "translate(1px, 1px)" in _keyframes(office_css, "head-tilt")


def test_hall_snowman_has_its_own_room():
    """F57: 시즌이면 첫머리를 넓혀 눈사람이 계단 오른쪽 자기 자리에 선다 (첫 문에 걸치지 않음)."""
    office_css = _read(CSS_DIR / "office.css")
    snowman = _rule(office_css, ".xmas-snowman.by-stairs")
    assert "100%" not in snowman and "right: 0.15rem;" in snowman
    assert re.search(r"\.hallway\.season-christmas \{\n  --hall-start: [\d.]+rem;", office_css)
    assert "width: calc(var(--landing) + 6 * var(--stair-run));" in _rule(
        office_css, ".hall-stairs"
    )
    season_js = _read(JS_DIR / "season.js")
    assert 'list.closest(".hallway")?.classList.add(SEASON_HALL);' in season_js
    assert "export function markSeasonHall(hallway, season)" in season_js
    # 시즌 클래스는 문 자리를 재기 전에 단다 (교실에서 나오는 중에 문이 밀리지 않게)
    lobby_js = _read(JS_DIR / "lobby.js")
    load = lobby_js[lobby_js.index("async function load()") :]
    assert load.index('markSeasonHall($("hallway"), season);') < load.index("doorsPerPage()")
    assert "loadSeason().catch(() => null)" in load
