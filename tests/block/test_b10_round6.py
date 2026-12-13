"""B10 frontend 시험 (6차 F66~F69): 책상 물건 실제 크기, 피규어·인형, 사기 창 코인, 내 정보 한 장.

정적 파일과 렌더한 페이지만 읽는다.
"""

import re

from tests.block.conftest import ids, login
from tests.block.static_helpers import CSS_DIR, JS_DIR, read, rule, table

LAMP = "desk_lamp"
PEDESTAL_TOP = "K"  # 받침대 윗면(밝은 회색)
PEDESTAL_SIDE = "D"  # 받침대 옆면(어두운 회색)
FIGURES = ("figure_cat", "figure_duck")
EDIT_ROWS = ("name", "email", "password")


def _art_rows(item_id: str) -> list[str]:
    desk_items = table(read(JS_DIR / "look-art.js"), "export const DESK_ITEMS")
    found = re.search(rf"\n  {item_id}: \[([^\]]*)\]", desk_items)
    assert found, item_id
    return re.findall(r'"([^"]*)"', found.group(1))


def _heights() -> dict[str, float]:
    entries = table(read(JS_DIR / "look-art.js"), "export const DESK_ITEM_HEIGHT = {")
    return {name: float(value) for name, value in re.findall(r"(\w+): ([\d.]+)", entries)}


def _monitor_rows(kind: str) -> int:
    monitors = table(read(JS_DIR / "look-art.js"), "export const MONITORS = {")
    block = monitors[monitors.index(f"  {kind}: {{") :]
    rows = block[block.index("rows: [") : block.index("],")]
    return len(re.findall(r'"([^"]*)"', rows))


def test_every_desk_item_has_a_real_height_and_the_lamp_is_monitor_tall():
    desk_items = table(read(JS_DIR / "look-art.js"), "export const DESK_ITEMS")
    item_ids = re.findall(r"\n  (\w+): \[", desk_items)
    heights = _heights()
    assert set(item_ids) == set(heights)
    assert all(value > 0 for value in heights.values())
    assert heights[LAMP] >= _monitor_rows("monitor_one")  # 스탠드는 모니터 1대만큼


def test_desk_items_scale_by_their_own_height():
    character_js = read(JS_DIR / "character.js")
    assert 'svg.style.setProperty("--item-scale", (height / rows.length)' in character_js
    office_css = read(CSS_DIR / "office.css")
    assert "--item-cell" not in office_css and "--topper-cell" not in office_css
    assert "var(--item-scale, 0.6)" in rule(office_css, ".desk-item")
    # 진열대 카드·꾸미기 칸의 그림은 그쪽 규칙(더 구체적인 선택자)이 정한다
    assert ".shelf-art :is(.monitor, .desk-item) {" in office_css
    assert ".choice-grid .desk-item {" in read(CSS_DIR / "character.css")


def test_figures_stand_on_a_pedestal():
    for item_id in FIGURES:
        rows = _art_rows(item_id)
        assert len({len(row) for row in rows}) == 1, item_id
        width = len(rows[0])
        assert rows[-1] == "O" * width, item_id
        assert rows[-3] == "O" + PEDESTAL_TOP * (width - 2) + "O", item_id
        assert rows[-2] == "O" + PEDESTAL_SIDE * (width - 2) + "O", item_id


def test_lying_cat_has_ears_eyes_and_nose():
    rows = _art_rows("topper_cat")
    assert len({len(row) for row in rows}) == 1
    assert rows[0].count("O") == 2  # 세모 귀 끝 둘
    assert "".join(rows).count("E") == 2 and "B" in "".join(rows)


def test_buy_dialog_shows_only_my_coins():
    shop_js = read(JS_DIR / "shop.js")
    assert "남아요" not in shop_js and "더 필요해요" not in shop_js
    assert "`내 코인 ${shop.data.coins}`" in shop_js
    assert '"코인이 모자라요"' in shop_js


def test_my_info_is_one_card_with_pencil_rows(app):
    html = login(app.test_client(), "member").get("/account").get_data(as_text=True)
    assert html.count('class="card account-card"') == 1
    assert 'id="ai-key' not in html
    for key in EDIT_ROWS:
        assert f'id="{key}-edit"' in html and f'aria-controls="{key}-form"' in html
        assert f'<form class="account-edit" id="{key}-form" novalidate hidden>' in html
    assert html.count('class="icon-btn edit-pencil"') == len(EDIT_ROWS)
    assert 'aria-label="비밀번호 고치기"' in html
    account_js = read(JS_DIR / "account.js")
    assert 'const ROWS = ["name", "email", "password"]' in account_js
    assert "ai-key" not in account_js


def test_room_ai_hints_stay_without_the_key_link(app):
    """안내 글은 남고 내 정보 링크(#ai-key)가 없는지는 test_b10_frontend.py 가 본다."""
    client = login(app.test_client(), "member")
    html = client.get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    assert 'id="organize-key-hint"' in html and 'id="minutes-key-hint"' in html
