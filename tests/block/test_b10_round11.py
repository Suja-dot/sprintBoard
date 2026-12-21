"""9차 피드백 B10 (F93~F99) — 정적 파일 시험.

출석·성적 알림(check-in), 산 물건 회색, 메모가 줄·단추를 비키고 서버 순서대로 쌓임, 종료일 칸은
마지막 스프린트만, 화이트보드 뒤집기 손잡이와 아이디어판 도구.
JS 동작 자체는 화면 스크립트(Playwright)로 확인한다 (DESIGN 'JS 자동 시험').
"""

import re

from src import ideas, shop
from tests.block.static_helpers import CSS_DIR, JS_DIR, STATIC, read, rule

TEMPLATES = STATIC.parent / "templates"


def test_topbar_checks_in_once_and_announces_gains():
    api = read(JS_DIR / "api.js")
    init = api[
        api.index("export function initTopbar()") : api.index("// 위 막대의 코인 칸을 고친다")
    ]
    assert init.count('"/api/me/check-in"') == 1
    assert 'method: "POST"' in init
    assert "gainMessage" in init and "출석 코인 +" in init
    assert "성적 ${gain.grade}" in init


def test_owned_cards_are_gray_with_a_check():
    shop_js = read(JS_DIR / "shop.js")
    assert 'if (item.owned) return "shelf-card owned";' in shop_js
    assert "check.svg" in shop_js
    css = read(CSS_DIR / "office.css")
    assert "grayscale(1)" in rule(css, ".shelf-card.owned .shelf-name")
    assert (STATIC / "img" / "check.svg").exists()


def test_memo_area_clears_cord_and_pad_and_keeps_server_order():
    memo = read(JS_DIR / "memo-board.js")
    place = memo[memo.index("function placeMemos") : memo.index("// 이미 붙은 메모들에서")]
    assert ".sort((a, b) => a.id - b.id).map" not in place
    assert "return memos.map(" in place
    board = read(CSS_DIR / "board.css")
    margin = rule(board, ".memo-list")
    assert "var(--memo-clear-right)" in margin and "var(--memo-clear-bottom)" in margin


def test_end_date_field_only_for_last_sprint():
    manage = read(JS_DIR / "manage.js")
    item = manage[manage.index("function sprintItem") : manage.index("function renderSprintForm")]
    assert "sprint.end_editable" in item and "sprint.editable" not in item
    assert "END_LOCKED_HINT" in item and 'role: "alert"' in item


def test_flip_strip_is_invisible_frame_edge():
    """노란 손잡이 없이 오른쪽 나무 테두리 전체가 끄는 자리 (2026-12-21 사용자 결정)."""
    office = read(TEMPLATES / "office.html")
    handle = re.search(r'<button class="wb-flip" id="wb-flip"[^>]*></button>', office, re.S)
    assert handle, "뒤집기 띠는 그림 없는 빈 버튼"
    assert 'aria-pressed="false"' in handle.group(0)
    assert 'aria-label="화이트보드 뒤집기"' in handle.group(0)
    assert not (STATIC / "img" / "flip-corner.svg").exists()
    assert (
        'id="idea-board"' in office and "inert" in office[office.index('id="idea-board"') :][:120]
    )
    css = read(CSS_DIR / "board.css")
    strip = rule(css, ".wb-flip")
    assert "width: var(--tap)" in strip and "background: none" in strip
    assert "top: var(--wb-frame-inset)" in strip and "bottom: var(--wb-frame-inset)" in strip
    assert "--lemon" not in rule(css, ".wb-flip::before")
    assert "backface-visibility: hidden" in css


def test_flip_script_handles_reduced_motion_and_inert():
    flip = read(JS_DIR / "board-flip.js")
    assert "reducedMotion.matches" in flip
    assert "front.inert = toBack" in flip and "back.inert = !toBack" in flip
    assert "if (event.detail === KEYBOARD_CLICK) flip();" in flip
    office = read(JS_DIR / "office.js")
    assert (
        "initBoardFlip({ onShow: ideaBoard.show, onHide: ideaBoard.hide, reducedMotion })" in office
    )
    assert "ideaBoard.changed()" in office


def test_idea_board_matches_server_rules_and_tools():
    board_js = read(JS_DIR / "idea-board.js")
    assert f"const BOARD_W = {ideas.BOARD_W};" in board_js
    assert f"const BOARD_H = {ideas.BOARD_H};" in board_js
    colors = re.search(r"const PEN_COLORS = \[(.*?)\];", board_js).group(1)
    assert tuple(re.findall(r'"(\w+)"', colors)) == ideas.PEN_COLORS
    assert f"const PEN_SIZES = [{', '.join(map(str, ideas.PEN_SIZES))}];" in board_js
    assert f"const MAX_POINTS = {ideas.MAX_POINTS};" in board_js
    assert "imageSmoothingEnabled = false" in board_js
    assert ".style.cssText" not in board_js and "innerHTML" not in board_js
    tokens = read(CSS_DIR / "tokens.css")
    assert all(f"--idea-{color}:" in tokens for color in ideas.PEN_COLORS)
    office = read(TEMPLATES / "office.html")
    for label in ("펜", "지우개", "글 쓰기", "되돌리기", "모두 지우기"):
        assert f'aria-label="{label}"' in office


def test_sale_groups_match_shelf_tabs():
    shop_js = read(JS_DIR / "shop.js")
    tabs = shop_js[shop_js.index("SHELF_TABS = [") :]
    tabs = tabs[: tabs.index("];")]
    room = read(JS_DIR / "shop-room.js")
    constants = dict(re.findall(r'export const (PET_SLOT|ROOM_TAB) = "(\w+)";', room))
    names = re.findall(r'\["(\w+)", "', tabs) + [
        constants[name] for name in re.findall(r"\[(PET_SLOT|ROOM_TAB),", tabs)
    ]
    assert names == [group for group, _ in shop.SALE_GROUPS]


def test_api_errors_say_whether_server_was_reached():
    """9차 고침 4: JSON 오류가 아닌 실패는 HTTP 코드를, 연결이 끊기면 연결 문구를 보인다."""
    api = read(JS_DIR / "api.js")
    assert "서버에 닿지 못했어요 (HTTP ${status})" in api
    assert "data.error || unreachableMessage(response.status)" in api
    assert 'OFFLINE_MESSAGE = "인터넷 연결을 확인하고 다시 해 주세요."' in api
    assert "문제가 생겼어요. 다시 해 주세요." not in api


def test_api_sends_patch_put_delete_as_post_with_override():
    """9차 고침 5: 일부 네트워크가 PATCH·PUT·DELETE 를 막아 POST + 원래 방식 헤더로 보낸다."""
    api = read(JS_DIR / "api.js")
    assert 'OVERRIDE_HEADER = "X-HTTP-Method-Override"' in api
    assert 'CARRIED_METHODS = ["PATCH", "PUT", "DELETE"]' in api
    assert "headers[OVERRIDE_HEADER] = method;" in api
    assert 'sendMethod = "POST";' in api
    assert "fetch(path, { method: sendMethod," in api
