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


def test_notes_stick_to_the_side_and_lights_span_the_monitor():
    """6차 추가 F70: 포스트잇은 오른쪽 옆 테두리, 꼬마전구는 모니터 너비만큼 윗변 전체."""
    desk_view = read(JS_DIR / "desk-view.js")
    assert 'const TOPPER_PLACES = { topper_notes: "side", topper_lights: "span" };' in desk_view
    assert "drawDeskItem(desk[key], { span: lid.width })" in desk_view
    assert 'slot.style.setProperty("--lid-start", lid.start)' in desk_view
    assert 'slot.style.setProperty("--lid-end", lid.end)' in desk_view
    assert 'export const SPAN_ITEMS = new Set(["topper_lights"]);' in read(JS_DIR / "look-art.js")
    character_js = read(JS_DIR / "character.js")
    assert "span && SPAN_ITEMS.has(itemId)" in character_js
    assert "mapRects(stretch(frame), ITEM_COLORS)" in character_js  # 깜박 프레임도 함께 늘어난다
    lights = _art_rows("topper_lights")
    assert len(lights) == _heights()["topper_lights"]  # 모니터와 같은 칸 크기
    assert all(row == row[:4] * 3 for row in lights)  # 4칸 무늬라 몇 칸으로 늘여도 이어진다
    office_css = read(CSS_DIR / "office.css")
    side = rule(office_css, ".monitor-slot .desk-item.desk-topper.topper-side")
    assert "top: var(--cell)" in side and "bottom: auto" in side
    # 정수 칸만큼 옮겨 픽셀 격자가 맞는다
    assert "right: calc(var(--cell) * (var(--lid-end, 0) - 1))" in side
    span = rule(office_css, ".monitor-slot .desk-item.desk-topper.topper-span")
    assert "top: 0" in span and "left: calc(var(--cell) * var(--lid-start, 0))" in span


def _lid(top_row: str) -> tuple[int, int]:
    """desk-view.js lidOf 와 같은 셈: 윗줄 왼쪽·오른쪽 끝의 빈 칸 수."""
    return len(top_row) - len(top_row.lstrip(".")), len(top_row) - len(top_row.rstrip("."))


def test_lights_and_notes_follow_the_lid_not_the_picture_edge():
    """노트북·곡면은 윗줄 양 끝이 비어 덮개가 그림보다 좁다. 깜박 전구는 노란 전구 자리에만."""
    monitors = table(read(JS_DIR / "look-art.js"), "export const MONITORS")
    tops = dict(re.findall(r'\n  (\w+): \{\n    rows: \["([^"]*)"', monitors))
    assert _lid(tops["laptop"]) == (1, 1) and _lid(tops["monitor_curved"]) == (1, 1)
    assert _lid(tops["monitor_one"]) == (0, 0) and _lid(tops["monitor_two"]) == (0, 0)
    blinks = table(read(JS_DIR / "look-art.js"), "export const BLINKS")
    bulbs = {index for index, cell in enumerate(_art_rows("topper_lights")[-1]) if cell == "Y"}
    for frame in re.findall(r'\[("[^\]]*")\]', blinks):
        last = re.findall(r'"([^"]*)"', frame)[-1]
        # 12칸 = 4칸 무늬 세 번이라 늘려도 맞물린다
        assert len(last) == len(_art_rows("topper_lights")[-1])
        assert {index for index, cell in enumerate(last) if cell != "."} == bulbs


def test_room_tab_lists_my_room_items(app):
    """6차 추가 F71: 내 캐릭터 '교실' 탭, 줄 그리기·넣어 두기는 꾸미기 창과 함께 쓴다."""
    html = login(app.test_client(), "member").get("/me").get_data(as_text=True)
    assert 'id="tab-room"' in html and 'id="panel-room"' in html and 'id="room-mine"' in html
    me_js = read(JS_DIR / "me.js")
    assert 'const TABS = ["base", "wardrobe", "desk", "pets", "room"];' in me_js
    assert 'api("/api/me/room-items")' in me_js and "?decor=1" in me_js
    room_view = read(JS_DIR / "room-view.js")
    assert "export function decorRow(item, onToggle)" in room_view
    assert "export async function runRoomToggle(projectId, item, { errorBox, reload })" in room_view
    assert "export function decorSection(label, head, items, onToggle)" in room_view
    decor_js = read(JS_DIR / "decor.js")
    assert "decorSection(title, " in decor_js and "runRoomToggle(projectId, item, " in decor_js
    assert "decorSection(entry.project_name, " in me_js
    assert "runRoomToggle(entry.project_id, item, " in me_js
    # ?decor=1 은 첫 보드를 받은 뒤 열고, 새로고침에 다시 열리지 않게 주소에서 지운다
    assert 'url.searchParams.get("decor") !== "1"' in decor_js
    assert "window.history.replaceState" in decor_js
    assert "loadBoard().then(decor.openFromUrl)" in read(JS_DIR / "office.js")
