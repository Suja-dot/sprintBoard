"""B10 frontend 블록 시험 (4차 장면, F45·F51·F52·F53): 눈 대신 장식, 복도 고침, 매점 가게·진열대.

정적 파일·템플릿을 읽어 계약을 본다. 움직임·그림 모양은 PROGRESS.md 의 화면 확인으로 본다.
"""

import re
from pathlib import Path

from tests.block.conftest import login

SRC = Path(__file__).resolve().parents[2] / "src"
JS_DIR = SRC / "static" / "js"
CSS_DIR = SRC / "static" / "css"
SHELF_LABELS = ["옷", "모자", "이펙트", "자국", "책상", "애완동물", "교실"]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _rows_ok(block: str) -> bool:
    """픽셀 지도 배열마다 줄 너비가 모두 같은지."""
    for rows_text in re.findall(r"\[((?:\s*\"[.\w]+\",?)+)\s*\]", block):
        rows = re.findall(r"\"([.\w]+)\"", rows_text)
        if len(rows) > 1 and len({len(row) for row in rows}) != 1:
            return False
    return True


def test_no_snow_anywhere():
    """F45: 실내라 눈은 내리지 않는다 — 눈 층 코드·CSS 가 없다."""
    for path in [*JS_DIR.glob("*.js"), *CSS_DIR.glob("*.css")]:
        text = _read(path)
        for piece in (
            "snowLayer",
            "snowflake {",
            ".snow {",
            "snow-fall",
            "showSeasonSnow",
            "seasonSnow(",
        ):
            assert piece not in text, f"{path.name}: {piece}"


def test_season_decor_for_hall_and_shop_only_in_christmas():
    """F45: 복도(창문 전구·양말·산타/루돌프 오림·계단 옆 눈사람)와 매점(트리·눈사람·가랜드) 장식."""
    season_js = _read(JS_DIR / "season.js")
    for piece in (
        "export function seasonDecor(scene, container, season, page = 0)",
        "if (season?.id !== CHRISTMAS || !container) return;",
        'item.querySelector(".hall-window")?.append(windowLights())',
        "item.append(stocking(index + page))",
        'page % 2 ? ["rudolph", "santa"] : ["santa", "rudolph"]',
        'stairs.append(snowman("by-stairs"))',
        'drawFurniture("xmas_tree")',
        'snowman("by-tree")',
        '"aria-hidden": "true"',
    ):
        assert piece in season_js, piece
    art = _read(JS_DIR / "season-art.js")
    for name in ("STOCKING", "SANTA", "RUDOLPH", "GARLAND_TILE", "export function lightRows"):
        assert name in art, name
    assert _rows_ok(art)
    lobby_js = _read(JS_DIR / "lobby.js")
    assert 'seasonDecor("hall", incoming, hall.season, target)' in lobby_js  # 옆 복도에도
    office_css = _read(CSS_DIR / "office.css")
    decor = office_css[office_css.index(".season-decor {") :]
    assert "pointer-events: none;" in decor[: decor.index("}")]


def test_season_lights_stop_with_reduced_motion():
    """전구는 두 프레임(room-frame-a/b)이라 room.css 의 움직임 줄이기 규칙으로 멈춘다."""
    season_js = _read(JS_DIR / "season.js")
    assert 'group("room-frame-a"' in season_js and 'group("room-frame-b"' in season_js
    room_css = _read(CSS_DIR / "room.css")
    reduced = room_css[room_css.rindex("@media (prefers-reduced-motion: reduce)") :]
    assert ".room-frame-a," in reduced and ".room-frame-b," in reduced


def test_hall_fixes_page_number_door_and_stairs_arrow(app):
    """F51: 쪽 번호 표지 없음, 문틀 아래 끝이 바닥 선에, 계단 화살표는 돌리지 않은 왼쪽 화살표."""
    html = login(app.test_client(), "member").get("/").get_data(as_text=True)
    assert "hall-page" not in html
    assert "hall-page" not in _read(JS_DIR / "lobby.js")
    office_css = _read(CSS_DIR / "office.css")
    assert ".hall-page" not in office_css and "arrow-nudge-down" not in office_css
    arrow = office_css[office_css.index(".stairs-down-arrow {") :]
    assert "rotate" not in arrow[: arrow.index("}")]
    assert "padding: 0 1.25rem calc(var(--hall-floor) + var(--door-lift));" in office_css


def test_shop_stand_keeper_and_snack_shelves(app):
    """F52: 매점 아주머니(NPC 모습)와 매대, 진열장은 상품 그림 줄, 사면 '고마워요!'.

    5차 F58 부터 가판대(#shop-stand)는 없고 아주머니·매대는 창 안쪽에 있다(test_b10_round5_shop).
    """
    page = login(app.test_client(), "member").get("/shop").get_data(as_text=True)
    for piece in ('id="shop-keeper"', 'id="shop-counter"', 'id="keeper-bubble"'):
        assert piece in page, piece
    shop_js = _read(JS_DIR / "shop.js")
    for piece in (
        'import { NPC_LOOKS } from "./npc.js";',
        'drawCharacter(NPC_LOOKS.shopkeeper, "front")',
        '$("shop-inside").replaceChildren(...snackShelves())',
        "sayThanks();",
        'const THANKS_TEXT = "고마워요!";',
    ):
        assert piece in shop_js, piece
    art = _read(JS_DIR / "shop-art.js")
    for kind in ("chips", "drink", "ramen", "milk", "candy", "kimbap"):
        assert f"  {kind}: [" in art, kind
    assert _rows_ok(art)
    office_css = _read(CSS_DIR / "office.css")
    assert "--goods" not in office_css  # 색 네모 줄은 그림으로 바뀌었다
    keeper_reduced = office_css[
        office_css.index("@media (prefers-reduced-motion: reduce) {\n  .shop-keeper") :
    ]
    assert "animation: none;" in keeper_reduced[:200]


def test_shelf_panel_icon_tabs_and_no_description(app):
    """F53: 진열대 설명 글 없음, 탭 일곱은 아이콘 + aria-label·title, 누르는 칸 44px 이상."""
    page = login(app.test_client(), "member").get("/shop").get_data(as_text=True)
    head = page[page.index('class="shelf-head"') :]
    assert "<p" not in head[: head.index("</div>")]
    shop_js = _read(JS_DIR / "shop.js")
    tabs = shop_js[shop_js.index("const SHELF_TABS") : shop_js.index("const DESK_TAB")]
    assert re.findall(r'\[(?:"\w+"|\w+), "([^"]+)"\]', tabs) == SHELF_LABELS
    assert '"aria-label": label, title: label' in shop_js and "tabIcon(key)" in shop_js
    art = _read(JS_DIR / "shop-art.js")
    for key in ("outfit", "hat", "effect", "trail", "desk", "pet", "room"):
        assert f"  {key}: [" in art[art.index("const TAB_ICON_ROWS") :], key
    office_css = _read(CSS_DIR / "office.css")
    tab = office_css[office_css.index(".shop-shelf .shelf-tab {") :]
    assert "min-width: var(--tap);" in tab[: tab.index("}")]
    assert "min-height: var(--tap);" in tab[: tab.index("}")]


def test_sale_and_season_cards_have_their_own_borders():
    """F53: 할인은 빨간 픽셀 테두리, 시즌은 초록 테두리와 금색 안쪽 선.

    둘 다면 빨간 바깥·초록 안쪽.
    """
    shop_js = _read(JS_DIR / "shop.js")
    assert (
        'item.sale_percent ? "on-sale" : ""' in shop_js
        and 'item.season ? "seasonal" : ""' in shop_js
    )
    office_css = _read(CSS_DIR / "office.css")
    for piece in (
        ".shelf-card.on-sale {\n  --edge: var(--sale-red);",
        ".shelf-card.seasonal {\n  --edge: var(--season-green);",
        "--edge-in: var(--season-gold);",
        ".shelf-card.on-sale.seasonal {\n  --edge-out: var(--sale-red);",
    ):
        assert piece in office_css, piece
    tokens = _read(CSS_DIR / "tokens.css")
    for token in ("--sale-red:", "--season-green:", "--season-gold:"):
        assert token in tokens, token


def test_trail_preview_walks_only_when_seen_and_stops_for_reduced_motion():
    """F53: 걸음 자국 카드·확인 창은 작은 캐릭터가 걸으며 자국을 찍는다(보일 때만).

    움직임 줄이기면 자국 다섯 개 옆에 멈춘 그림.
    """
    art = _read(JS_DIR / "shop-art.js")
    for piece in (
        "new IntersectionObserver(onPreviewSeen)",
        "watcher.observe(stage)",
        "if (reducedMotion.matches || !watcher) {",
        "trailSample(kind, STILL_MARKS)",
        "await stepTo(state.walker,",
    ):
        assert piece in art, piece
    shop_js = _read(JS_DIR / "shop.js")
    assert shop_js.count("trailPreview(item.id,") == 2  # 카드와 확인 창


def test_pet_tab_buys_with_fur_colour_not_a_room():
    """F54: 매점 애완동물 칸은 털색만 고르고 교실은 고르지 않는다."""
    room_js = _read(JS_DIR / "shop-room.js")
    assert (
        "return isPet(item) ? { item_id: item.id, variant: chosen.variant } : { item_id: item.id };"
        in room_js
    )
    assert '"pet"' not in next(
        line for line in room_js.splitlines() if "export const ROOM_SLOTS" in line
    )
    page_html = _read(SRC / "templates" / "shop.html")
    room_box = page_html[page_html.index('id="buy-room"') :]
    assert room_box.index('id="buy-coats"') > room_box.index("</div>")  # 털색 줄은 교실 고르기 밖
