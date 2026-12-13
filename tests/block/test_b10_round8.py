"""8차 피드백 1단계 B10 (F78~F86) — 정적 파일 시험.

옷이 다리까지·명암 두 단계·색 견본·모자 10종·이펙트 7종·불꽃 자리·자국 3종·책상 물건 3종·
모니터 위 장식 자리·책상 옆 가구·크리스마스 상품 그림.
"""

import re

from src import shop
from tests.block.static_helpers import CSS_DIR, JS_DIR, STATIC, read, rule, table

GRID_W = 16
SOLID_OUTFITS = ("hoodie", "stripe_knit", "check_shirt", "tracksuit", "overalls")
SHADE_LETTERS = set("XCVZ")
# 노란 우비는 고른 색 대신 고정 노랑 네 단계(2026-12-13 사용자 결정)
RAINCOAT_YELLOWS = set("YgyJ")
# 몸 밖으로 천이 나오는 옷(꼬리·가시·자락·치마 폭·후드)은 덧그림이 있다.
# 몸 안 표시(끈·넥타이·주머니)는 규칙 칸으로 칠한다
OUTSIDE_THE_BODY = (
    "dino_pajama",
    "raincoat",
    "spacesuit",
    "apron",
    "lab_coat",
    "hanbok",
    "bear_suit",
    "reindeer_pajama",
    "elf_suit",
)
HOODED = ("dino_pajama", "bear_suit", "reindeer_pajama")
REDRAWN_HATS = (
    "reindeer",
    "pompom_beanie",
    "beanie",
    "cat_ears",
    "sunglasses",
    "beret",
    "frog_hat",
    "flower_crown",
    "pirate_hat",
    "umbrella_hat",
)
REDRAWN_EFFECTS = (
    "fairy_lights",
    "sparks",
    "leaves",
    "fireflies",
    "orbit_stars",
    "coin_rain",
    "aura",
)
# 다시 그린 자국·책상 물건의 줄 수
# (예전: 동전 4 · 번개 5 · 사탕 지팡이 5 · 과자 7 · 버블티 7 · 컵라면 6)
REDRAWN_ROWS = {
    "coin_trail": 5,
    "lightning": 7,
    "candy_cane": 7,
    "snack_bag": 9,
    "bubble_tea": 9,
    "cup_noodle": 10,
}
SIDE_ITEMS = ("side_desk", "drawer_cabinet", "file_cabinet", "mini_shelf")


def _entries(block: str) -> dict[str, str]:
    """`  id: {` 또는 `  id: [` 로 시작하는 줄 묶음을 id → 본문으로 (다음 id 앞까지)."""
    parts = re.split(r"\n  (\w+): [\[{]", block)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def _outfits() -> dict[str, str]:
    return _entries(table(read(JS_DIR / "outfit-art.js"), "export const OUTFITS = {"))


def _rows(body: str) -> list[str]:
    return re.findall(r'"([.A-Za-z]+)"', body)


def test_every_outfit_dresses_the_legs_or_keeps_them_on_purpose():
    """F78: 옷마다 다리 칸(P)에 칠할 글자를 돌려주거나 legs: "keep" 으로 그대로임을 드러낸다."""
    outfits = _outfits()
    assert {item.id for item in shop.catalog() if item.slot == "outfit"} == set(outfits)
    for item_id, body in outfits.items():
        assert 'cell === "P"' in body or 'legs: "keep"' in body, item_id
    character_js = read(JS_DIR / "character.js")
    assert 'const DRESSED_CELLS = new Set(["C", "P"]);' in character_js
    assert 'outfit.legs === "keep" ? TORSO_CELLS : DRESSED_CELLS' in character_js
    assert "outfit.rule(x, y, view, cell)" in character_js


def test_outfits_outside_the_body_have_overlays_sixteen_wide():
    """F78: 꼬리·자락·치마 폭은 over, 잠옷 후드는 overHead. 덧그림 줄은 몸 좌표 16칸."""
    outfits = _outfits()
    for item_id in OUTSIDE_THE_BODY:
        assert "over:" in outfits[item_id], item_id
    for item_id in HOODED:
        assert "overHead: decoratedHood(" in outfits[item_id], item_id
    # 글자 그대로 적은 덧그림 줄
    layer_rows = re.findall(r'"([.A-Za-z]{8,})"', read(JS_DIR / "outfit-art.js"))
    assert layer_rows and all(len(row) == GRID_W for row in layer_rows)
    character_js = read(JS_DIR / "character.js")
    assert (
        "return [...parts, ...frames, ...overParts(art, pose)];" in character_js
    )  # 걷는 다리 다음
    for view in ("front", "side", "back"):  # 머리 다음·모자 앞
        assert f'paint(grid, overHeadOf(look, "{view}"));' in character_js


def test_palette_has_two_more_shades_and_solid_outfits_use_only_shades():
    """F79: 밝은 면 X(+0.6)·진한 선 Z(−0.5). 단색 옷 규칙은 고른 색의 명암 글자만 쓴다."""
    character_js = read(JS_DIR / "character.js")
    assert "const OUTFIT_LIGHTEST = 0.6;" in character_js
    assert "const OUTFIT_DEEPEST = -0.5;" in character_js
    assert "X: shade(outfit, OUTFIT_LIGHTEST), Z: shade(outfit, OUTFIT_DEEPEST)," in character_js
    outfits = _outfits()
    for item_id in SOLID_OUTFITS:
        rule_part = outfits[item_id].split("over:")[0]
        letters = set(re.findall(r'"([A-Za-z])"', rule_part)) - {"P"}
        assert letters <= SHADE_LETTERS, (item_id, letters - SHADE_LETTERS)


def test_raincoat_is_always_yellow():
    """F79 결정: 노란 우비는 고른 옷 색을 따르지 않는다.

    규칙·덧그림 모두 고정 노랑 글자만 쓰고, 칸을 비워 두지 않는다.
    """
    raincoat = _outfits()["raincoat"]
    rule_part, over_part = raincoat.split("over:")
    letters = set(re.findall(r'"([A-Za-z])"', rule_part)) - {"P"}
    assert letters == RAINCOAT_YELLOWS
    assert "null" not in rule_part  # null 이면 옷 칸에 고른 색(C)이 남는다
    over_cells = set("".join(re.findall(r'"([.A-Za-z]{16})"', over_part))) - {".", "O"}
    assert over_cells <= RAINCOAT_YELLOWS, over_cells - RAINCOAT_YELLOWS
    assert 'J: "#b07d12"' in read(JS_DIR / "character.js")


def test_me_page_has_twelve_outfit_swatches():
    """F79: 옷 색 입력 옆 견본 12개, 단추마다 이름표, 44px(--tap), 색은 CSSOM."""
    html = read(STATIC.parent / "templates" / "me.html")
    assert 'class="color-swatches" id="outfit-swatches" role="group"' in html
    me_js = read(JS_DIR / "me.js")
    swatches = me_js[me_js.index("const OUTFIT_SWATCHES = [") :]
    swatches = swatches[: swatches.index("];")]
    assert len(re.findall(r'\["[^"]+", "#[0-9a-f]{6}"\]', swatches)) == 12
    assert '"aria-label": `옷 색 ${name}`' in me_js
    assert "button.style.backgroundColor = hex;" in me_js
    swatch = rule(read(CSS_DIR / "character.css"), ".color-swatch")
    assert "width: var(--tap);" in swatch and "height: var(--tap);" in swatch


def test_redrawn_hats_have_front_side_and_back():
    """F80: 지적한 모자 10종은 앞·옆·뒤를 모두 둔다."""
    hats = _entries(table(read(JS_DIR / "look-art.js"), "export const HATS_EXTRA = {"))
    for item_id in REDRAWN_HATS:
        body = hats[item_id]
        for view in ("front", "side", "back"):
            assert f"{view}: layer(" in body, (item_id, view)


def test_fire_floats_away_and_redrawn_effects_have_two_frames():
    """F81: 불꽃은 몸에 붙지 않고(bob) 바쁠 때만, 다시 그린 7종은 둘째 프레임·여러 그림."""
    effects = _entries(table(read(JS_DIR / "look-art.js"), "export const EFFECTS = {"))
    fire = effects["fire"]
    assert 'motion: "bob"' in fire and "busyOnly: true" in fire and "at: [[-6, 3], [17, 5]]" in fire
    for item_id in REDRAWN_EFFECTS:
        assert "spriteB:" in effects[item_id] or "sprites:" in effects[item_id], item_id
    assert 'motion: "worn"' in effects["aura"] and 'motion: "worn"' in effects["fairy_lights"]


def test_redrawn_trails_and_desk_items_are_new_pictures():
    """F82·F83: 자국 3종·책상 물건 3종은 예전보다 줄이 많은 새 그림, 줄 너비는 같다."""
    art = read(JS_DIR / "look-art.js")
    trails = _entries(table(art, "export const TRAILS = {"))
    desk_items = _entries(table(art, "export const DESK_ITEMS = {"))
    for item_id, count in REDRAWN_ROWS.items():
        body = trails.get(item_id) or desk_items[item_id]
        frame = body.split("b:")[0].split("a:")[-1]  # 자국은 첫 프레임(a)만
        rows = _rows(frame)
        assert len(rows) == count and len({len(row) for row in rows}) == 1, item_id


def test_every_topper_has_a_place_and_corner_is_gone():
    """F84: 모든 모니터 위 장식이 자리 표에 있고, 예전 corner 는 없다. sit·cap 은 덮개 끝 기준."""
    desk_view = read(JS_DIR / "desk-view.js")
    places = desk_view[desk_view.index("const TOPPER_PLACES = {") :]
    places = places[: places.index("};")]
    toppers = {item.id for item in shop.catalog() if item.slot == "topper"}
    assert set(re.findall(r"(topper_\w+):", places)) == toppers
    assert "corner" not in desk_view
    office_css = read(CSS_DIR / "office.css")
    sit = rule(office_css, ".monitor-slot .desk-item.desk-topper.topper-sit")
    cap = rule(office_css, ".monitor-slot .desk-item.desk-topper.topper-cap")
    assert "right: calc(var(--cell) * (var(--lid-end, 0) + 1));" in sit
    assert "right: calc(var(--cell) * (var(--lid-end, 0) - 1));" in cap
    assert "--cell) * -1.5" not in office_css


def test_side_furniture_stands_on_the_floor_by_the_desk():
    """F85: 책상 옆 가구는 상판 오른쪽 끝 바깥, 다리 높이만큼 내려 바닥선에. 그림 4종·높이 표."""
    desk_view = read(JS_DIR / "desk-view.js")
    assert 'art?.classList.add("desk-side");' in desk_view
    assert 'side: "none"' in desk_view
    side = rule(read(CSS_DIR / "office.css"), ".desk-top > .desk-item.desk-side")
    assert "left: 100%;" in side and "bottom: calc(var(--desk-leg-h, 1.5rem) * -1);" in side
    office_css = read(CSS_DIR / "office.css")
    assert "height: var(--desk-leg-h, 1.5rem);" in rule(office_css, ".desk-legs")
    # 미리보기 상자는 옆 가구 자리를 비워 사기 창 글을 덮지 않는다
    preview = rule(office_css, ".desk-preview.desk-with-side")
    assert "margin-right: calc(var(--cell) * 10);" in preview
    assert 'desk.side !== NO_DESK.side ? " desk-with-side" : ""' in desk_view
    art = read(JS_DIR / "look-art.js")
    desk_items = _entries(table(art, "export const DESK_ITEMS = {"))
    heights = table(art, "export const DESK_ITEM_HEIGHT = {")
    for item_id in SIDE_ITEMS:
        assert len({len(row) for row in _rows(desk_items[item_id])}) == 1, item_id
        assert re.search(rf"\b{item_id}: \d+", heights), item_id


def test_christmas_items_have_pictures():
    """F86: 크리스마스 12개가 옷·모자·이펙트·자국·책상 물건·교실 가구 그림 표에 있다."""
    art = read(JS_DIR / "look-art.js")
    tables = {
        "outfit": _outfits(),
        "hat": _entries(table(art, "export const HATS_EXTRA = {")),
        "effect": _entries(table(art, "export const EFFECTS = {")),
        "trail": _entries(table(art, "export const TRAILS = {")),
        "furniture": _entries(table(read(JS_DIR / "room-art.js"), "export const FURNITURE = {")),
    }
    desk_items = _entries(table(art, "export const DESK_ITEMS = {"))
    christmas = [item for item in shop.catalog() if item.season == "christmas"]
    new = {
        "elf_suit",
        "gingerbread_suit",
        "elf_hat",
        "holly_pin",
        "gift_pop",
        "candy_snow",
        "cookie_crumbs",
        "xmas_mug",
        "topper_wreath",
        "snow_globe",
        "sleigh",
        "cookie_table",
    }
    assert new <= {item.id for item in christmas}
    for item in christmas:
        if item.id in new:
            assert item.id in tables.get(item.slot, desk_items), item.id
    assert '"xmas_mug"' in art[art.index("export const HOT_DRINKS") :].split("\n")[0]
