"""B10 frontend 4차 피드백 — 교실·내 캐릭터.

F46 블라인드, F47 청소부, F49 복합기 메뉴, F50 관리, F54 동물. 브라우저 동작(끌기·걷기)은
PROGRESS.md 의 화면 확인으로 보고, 여기서는 페이지 뼈대와 코드의 약속을 본다.
"""

import re
from pathlib import Path

from tests.block.conftest import ids, login

SRC = Path(__file__).resolve().parents[2] / "src"
JS_DIR = SRC / "static" / "js"
CSS_DIR = SRC / "static" / "css"
TEMPLATES = SRC / "templates"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _office_page(app) -> str:
    client = login(app.test_client(), "member")
    return client.get(f"/p/{ids(app)['project']}").get_data(as_text=True)


def test_header_has_no_minutes_button_and_manage_is_just_manage(app):
    """F49·F50: 머리줄 '회의록' 단추는 없고(복합기 메뉴로), '담당자 관리'는 '관리'."""
    page = _office_page(app)
    assert 'id="open-minutes"' not in page and "담당자 관리" not in page
    assert re.search(r'id="manage-link"[^>]*hidden>관리</a>', page)
    owner = login(app.test_client(), "owner")
    manage = owner.get(f"/p/{ids(app)['project']}/manage").get_data(as_text=True)
    assert "· 관리</h1>" in manage and "담당자 관리" not in manage
    assert "open-minutes" not in _read(JS_DIR / "minutes.js")


def test_copier_opens_a_keyboard_menu_with_scan_and_print(app):
    """F49: 복합기는 메뉴 단추 — 회의록 스캔(스캔 연출 뒤 회의록 창)·스프린트 정리 뽑기.

    지난 스프린트면 스캔이 꺼진다.
    """
    page = _office_page(app)
    assert 'aria-haspopup="menu"' in page and 'aria-controls="copier-menu"' in page
    assert re.search(r'id="copier-menu" role="menu"[^>]*hidden', page)
    assert page.count('role="menuitem"') == 2
    assert ">회의록 스캔<" in page and ">스프린트 정리 뽑기<" in page
    menu_js = _read(JS_DIR / "copier-menu.js")
    for piece in (
        "ArrowDown",
        "ArrowUp",
        "Escape",
        "Home",
        "End",
        "aria-expanded",
        "aria-disabled",
        "if (reduced())",
    ):
        assert piece in menu_js, piece
    office_js = _read(JS_DIR / "office.js")
    assert "initCopierMenu({" in office_js and "minutes.open()" in office_js
    assert "지난 스프린트에는 회의록을 스캔할 수 없어요." in office_js
    office_css = _read(CSS_DIR / "office.css")
    assert ".copier.scanning .scan-paper" in office_css and "steps(4)" in office_css
    assert "min-height: var(--tap);" in office_css[office_css.index(".copier-item {") :]


def test_blind_is_longer_doodled_and_can_be_pulled():
    """F46: 줄은 메모판 높이의 1/3, 손잡이는 천 계열 색, 크레파스 낙서, 끌기(반 넘으면 내림)."""
    board_css = _read(CSS_DIR / "board.css")
    cord = board_css[board_css.index(".memo-blind-cord {") :]
    cord = cord[: cord.index("}")]
    assert (
        "height: 33%;" in cord and "min-height: 4.5rem;" in cord and "touch-action: none;" in cord
    )
    handle = board_css[board_css.index("\n.cord-handle {") :]
    assert "background: var(--cream);" in handle[: handle.index("}")]
    assert ".memo-board.blind-down .cord-handle {\n  background: var(--line);" in board_css
    assert 'url("../img/blind-doodle.svg")' in board_css
    assert ".memo-board.blind-pulling .blind-sheet" in board_css
    assert "calc((100% - 0.5rem) * var(--drop))" in board_css
    doodle = _read(SRC / "static" / "img" / "blind-doodle.svg")
    assert 'shape-rendering="crispEdges"' in doodle and doodle.count("<rect") > 50
    memo_js = _read(JS_DIR / "memo-board.js")
    for piece in (
        "export function blindDrop(dy, sheetHeight, wasDown)",
        "export function settleBlind(drop)",
        "setPointerCapture",
        '"pointercancel"',
        'sheet.style.setProperty("--drop"',
        "set(wasDown ? false : settleBlind(drop));",
    ):
        assert piece in memo_js, piece


def test_janitor_comes_only_when_trash_was_emptied_and_not_when_reduced():
    """F47: trash_emptied_at 이 같은 스프린트에서 더 새로워질 때만, 움직임 줄이기면 오지 않는다."""
    janitor_js = _read(JS_DIR / "janitor.js")
    for piece in (
        "export function janitorDue(oldBoard, newBoard)",
        "newBoard.trash_emptied_at",
        "if (visiting || reduced()) return;",
        "NPC_LOOKS.janitor",
        "trash-dumping",
        "walkPath(",
    ):
        assert piece in janitor_js, piece
    office_js = _read(JS_DIR / "office.js")
    assert "if (janitorDue(previous, data)) janitor.visit();" in office_js
    board_css = _read(CSS_DIR / "board.css")
    assert ".trash-dumping .trash-papers" in board_css and "@keyframes papers-to-bag" in board_css


def test_npc_looks_draw_with_character_parts():
    """청소부·매점 아주머니(F47·F52): 두건·앞치마는 npc.js, character.js 가 모자·옷 표에 더한다."""
    npc_js = _read(JS_DIR / "npc.js")
    assert "export const NPC_LOOKS" in npc_js and "janitor:" in npc_js and "shopkeeper:" in npc_js
    assert 'hair: "curly"' in npc_js  # 뽀글 머리
    character_js = _read(JS_DIR / "character.js")
    assert 'import { NPC_HATS, NPC_OUTFITS } from "./npc.js";' in character_js
    assert "...NPC_HATS" in character_js and "OUTFITS[look.outfit]" in character_js
    for row in re.findall(r'"([.A-Za-z]{10,})"', npc_js):
        assert len(row) == 16, row


def test_pets_follow_their_owners_in_the_classroom():
    """F54: 교실 동물은 보드 응답 pets(주인별). 강아지 따라가기·고양이 주인 책상·앵무새 어깨."""
    pets_js = _read(JS_DIR / "pets.js")
    for piece in (
        '["followOwner", 6',
        '["ownerDesk", 5',
        '["shoulder", 8',
        "perch.append(pet.node)",
        "export const petKey = (pet) => `${pet.owner_id}:${pet.item_id}`",
        'if (pet.kind === "parrot" && perchStill(pet)) {',
    ):
        assert piece in pets_js, piece
    assert "decor" not in pets_js[pets_js.index("function sync(") :].split("\n")[0]
    office_js = _read(JS_DIR / "office.js")
    assert "owner: ownerSpot" in office_js and 'perch: $("wander")' in office_js
    assert "memberId: Number(desk.dataset.memberId)" in office_js
    assert "id: walker.member.id" in _read(JS_DIR / "wander.js")
    assert "coatButton(" not in _read(JS_DIR / "decor.js")


def test_my_page_has_pets_tab_that_recolours_at_once(app):
    """F54: 꾸미기의 애완동물 탭 — 내 동물과 털색 견본, 누르면 PATCH /api/me/pets/<id>."""
    page = login(app.test_client(), "member").get("/me").get_data(as_text=True)
    assert 'id="tab-pets"' in page and 'id="panel-pets" role="tabpanel"' in page
    assert 'id="pet-choices"' in page and 'id="pet-preview"' in page
    me_js = _read(JS_DIR / "me.js")
    assert "/api/me/pets/${encodeURIComponent(pet.item_id)}" in me_js and 'method: "PATCH"' in me_js
    assert "state.pets = data.pets || [];" in me_js
    catalog = login(app.test_client(), "member").get("/api/me").get_json()["look_catalog"]
    cat = next(item for item in catalog["items"] if item["id"] == "cat")
    assert [choice["id"] for choice in cat["variants"]][:1] == ["cheese"]
