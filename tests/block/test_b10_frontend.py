"""B10 frontend 블록 시험: 페이지 뼈대·정적 파일·템플릿 안전 규칙.

드래그·애니메이션 같은 브라우저 동작은 PROGRESS.md 의 수동 확인으로 본다.
"""

import re
from pathlib import Path

import pytest

from tests.block.conftest import ids, login

SRC = Path(__file__).resolve().parents[2] / "src"
OFFICE_IDS = (
    "whiteboard",
    "columns",
    "dday",
    "trash",
    "memo-list",
    "board-front",
    "floor",
    "wander",
    "exit-room",
    "progress-bar",
    "done-dialog",
    "minutes-dialog",
    "memo-dialog",
    "task-dialog",
)


def test_no_safe_filter_or_inline_script_in_templates():
    for template in (SRC / "templates").glob("*.html"):
        text = template.read_text(encoding="utf-8")
        assert "|safe" not in text.replace(" ", ""), template.name
        assert not re.search(r"<script(?![^>]*\bsrc=)", text), f"인라인 스크립트: {template.name}"
        assert "style=" not in text, f"인라인 style: {template.name}"


def test_office_page_has_board_skeleton(app):
    client = login(app.test_client(), "member")
    html = client.get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    for element_id in OFFICE_IDS:
        assert f'id="{element_id}"' in html, element_id
    assert "js/office.js" in html
    assert "theme-classroom" in html


@pytest.mark.parametrize("path", ["/login", "/signup"])
def test_auth_pages_render(app, path):
    html = app.test_client().get(path).get_data(as_text=True)
    assert "js/auth.js" in html
    assert "css/tokens.css" in html


def test_member_pages_render(app):
    client = login(app.test_client(), "member")
    assert "js/lobby.js" in client.get("/").get_data(as_text=True)
    assert "js/me.js" in client.get("/me").get_data(as_text=True)


def test_manage_page_only_for_owner(app):
    owner = login(app.test_client(), "owner")
    assert owner.get(f"/p/{ids(app)['project']}/manage").status_code == 200
    member = login(app.test_client(), "member")
    assert member.get(f"/p/{ids(app)['project']}/manage").status_code == 403


def test_static_assets_served(app):
    client = app.test_client()
    for asset in (
        "js/office.js",
        "js/board.js",
        "js/drag.js",
        "js/character.js",
        "css/board.css",
        "fonts/Galmuri11.woff2",
        "fonts/Galmuri14.woff2",
        "img/copier.svg",
        "css/report.css",
        "js/report.js",
        "img/trash.svg",
        "img/exit-arrow.svg",
        "js/wander.js",
        "js/walk.js",
        "js/writing.js",
        "js/task-detail.js",
        "js/task-organize.js",
        "js/shop.js",
        "img/coin.svg",
        "img/shop-front.svg",
        "img/stairs-up.svg",
        "img/stair-rail.svg",
    ):
        assert client.get(f"/static/{asset}").status_code == 200, asset


def test_static_js_never_uses_inner_html():
    # 사용자 글은 textContent 로만 넣는다 (XSS 방지).
    for script in (SRC / "static" / "js").glob("*.js"):
        assert "innerHTML" not in script.read_text(encoding="utf-8"), script.name


def test_css_uses_design_tokens():
    tokens = (SRC / "static" / "css" / "tokens.css").read_text(encoding="utf-8")
    for token in ("--font-base: 16px", "--fs-6", "--space-6", "--tap: 44px"):
        assert token in tokens


CSS_DIR = SRC / "static" / "css"


def test_pixel_style_tokens_and_no_rounded_corners():
    tokens = (CSS_DIR / "tokens.css").read_text(encoding="utf-8")
    assert "Galmuri11" in tokens
    assert "--px:" in tokens
    assert "--pixel-outline" in tokens
    for sheet in CSS_DIR.glob("*.css"):
        text = sheet.read_text(encoding="utf-8")
        assert "border-radius" not in text.replace("border-radius: 0", ""), sheet.name


def test_characters_and_images_render_crisp():
    character_css = (CSS_DIR / "character.css").read_text(encoding="utf-8")
    assert "shape-rendering: crispEdges" in character_css
    assert "image-rendering: pixelated" in character_css
    for image in (SRC / "static" / "img").glob("*.svg"):
        assert 'shape-rendering="crispEdges"' in image.read_text(encoding="utf-8"), image.name


def test_photo_pixelation_uses_data_url_allowed_by_csp(app):
    script = (SRC / "static" / "js" / "character.js").read_text(encoding="utf-8")
    assert 'toDataURL("image/png")' in script
    page = login(app.test_client(), "member").get("/")
    assert "img-src 'self' data:" in page.headers["Content-Security-Policy"]


def test_office_has_copier_beside_trash(app):
    """스프린트 정리는 책상 위 프린터가 아니라 쓰레기통 옆 바닥에 선 복합기에서 뽑는다."""
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    assert 'id="printer-template"' not in html
    assert 'class="copier tool" id="printer"' in html
    assert "img/copier.svg" in html
    front = html[html.index('class="front-board"') : html.index('id="front-memo"')]
    assert front.index('id="printer"') < front.index('id="trash"')
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    assert "printerDesk" not in office_js
    assert not (SRC / "static" / "img" / "printer.svg").exists()


def test_report_template_is_a4_and_script_free():
    css = (CSS_DIR / "report.css").read_text(encoding="utf-8")
    assert "size: A4" in css
    assert "@media print" in css
    template = (SRC / "templates" / "report.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)", template)


def test_pickup_motion_pieces_present():
    """F22: 들고 걷기 자세, todo→doing 비교 함수, 걷기 애니메이션, 움직임 줄이기 처리."""
    character_js = (SRC / "static" / "js" / "character.js").read_text(encoding="utf-8")
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    character_css = (CSS_DIR / "character.css").read_text(encoding="utf-8")
    assert 'pose === "carrying"' in character_js
    assert "function pickups(oldData, newData)" in office_js
    assert "prefers-reduced-motion: reduce" in office_js
    assert ".char-carrying .char-frame-a" in character_css
    assert ".pickup-walker" in character_css


def test_name_bubbles_hidden_until_hover_or_focus():
    """F23: 이름 말풍선은 기본 숨김, 올리기·초점·터치(.show-name)로 보임, 캐릭터·책상에 tabindex."""
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    bubble_rule = office_css[office_css.index(".name-bubble {") :]
    assert "visibility: hidden" in bubble_rule[: bubble_rule.index("}")]
    for selector in (
        ".person:hover > .name-bubble",
        ".person:focus-visible > .name-bubble",
        ".desk.show-name > .name-bubble",
    ):
        assert selector in office_css
    assert "person.tabIndex = 0" in office_js
    assert 'class: "desk", tabindex: 0' in office_js


def test_room_leaves_by_exit_arrow_instead_of_lobby_link(app):
    """교실에서는 왼쪽 도트 화살표로 나간다. 복도로 돌아가면 그 교실 문에서 나오게 from 을 붙인다.
    머리줄에는 '로비' 단추가 없다 (로고를 누르면 복도)."""
    client = login(app.test_client(), "member")
    project_id = ids(app)["project"]
    office = client.get(f"/p/{project_id}").get_data(as_text=True)
    assert ">로비</a>" not in office
    assert f'href="/?from={project_id}"' in office
    assert "img/exit-arrow.svg" in office
    assert ">로비</a>" not in client.get("/me").get_data(as_text=True)


def test_idle_people_wander_and_busy_desks_pile_up():
    """쉬는 사람은 돌아다니고(생각·두리번·바닥 가운데로 걷기·서서 수다), 일이 많으면 서류가 쌓이고
    힘들어한다.
    """
    wander_js = (SRC / "static" / "js" / "wander.js").read_text(encoding="utf-8")
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    for kind in ("think", "look", "roam", "chat"):
        assert f"{kind}:" in wander_js, kind
    assert "function paperStack(member)" in office_js
    assert "deskTopNode(desk, working, working ? paperStack(member) : null)" in office_js
    desk_view = (SRC / "static" / "js" / "desk-view.js").read_text(encoding="utf-8")
    assert "drawMonitor(working, desk.monitor)" in desk_view
    for selector in (".paper-stack", ".sweat", ".mood-bubble", ".wander .person", ".exit-arrow"):
        assert selector in office_css, selector
    # 탁자 위 커피·과자, 메모판 안내 문구, 스프린트 없음 안내는 없앴다
    assert "☕" not in office_js and "🍪" not in office_js
    memo_js = (SRC / "static" / "js" / "memo-board.js").read_text(encoding="utf-8")
    assert "끌어다 붙여 보세요" not in memo_js
    assert "첫 스프린트를 만들어 주세요" not in office_js


def test_walkers_face_where_they_go_and_workers_face_their_monitor():
    """걸을 때는 가는 쪽을 본다(옆으로는 옆모습, 왼쪽이면 뒤집기). 일하는 사람은 뒷모습으로 모니터를
    본다.
    복도 반 표지판은 벽에 납작하게, 쓰레기통은 세로로 길쭉하게."""
    js_dir = SRC / "static" / "js"
    character_js = (js_dir / "character.js").read_text(encoding="utf-8")
    character_css = (CSS_DIR / "character.css").read_text(encoding="utf-8")
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    for pose in ("walking-side", "carrying-side", "working"):
        assert f'"{pose}"' in character_js, pose
    assert "export function walkFacing(dx, dy)" in (js_dir / "walk.js").read_text(encoding="utf-8")
    for name in ("lobby.js", "office.js"):
        assert "walkFacing(" in (js_dir / name).read_text(encoding="utf-8"), name
    # 교실·복도 돌아다니기는 walk.js 의 walkPath 가 걷는 방향(walkFacing)으로 모습을 정한다
    assert "turn(walkFacing(point.x - walker.x, point.y - walker.y));" in (
        js_dir / "walk.js"
    ).read_text(encoding="utf-8")
    for name in ("wander.js", "hall-people.js"):
        assert "walkPath(" in (js_dir / name).read_text(encoding="utf-8"), name
    assert ".face-left > .char" in character_css
    assert 'personNode(member, "working")' in (js_dir / "office.js").read_text(encoding="utf-8")
    plate = office_css[office_css.index(".door-plate {") :]
    plate = plate[: plate.index("}")]
    assert "perspective" not in plate and "rotate" not in plate
    trash = (SRC / "static" / "img" / "trash.svg").read_text(encoding="utf-8")
    assert 'viewBox="0 0 16 18"' in trash


def test_desks_two_per_row_with_work_moods_and_hp_bar(app):
    """책상은 참여자 수만큼(같은 너비), 흰 탁자는 없다. 일하는 사람은 모니터 뒤에서
    타자·머리 싸매기·화이팅·생각·졸기를 번갈아 하고, 일이 많을수록 머리를 싸맨다. 진행률은 HP
    막대 하나."""
    js_dir = SRC / "static" / "js"
    office_js = (js_dir / "office.js").read_text(encoding="utf-8")
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert "grid-template-columns: repeat(2, auto)" in office_css
    assert "chatTable" not in office_js and ".chat-table" not in office_css
    for mood in ("type", "hold", "fight", "think", "doze"):
        assert f"{mood}: {{ weights:" in office_js, mood
    assert "hold: { weights: [0.5, 1.5, 3, 5]" in office_js
    assert ".hp-part" in office_css and "hp-part hp-${key}" in office_js
    assert "검증중" not in office_js
    assert "참여자만 할 일을 옮길 수 있어요" not in office_js
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    assert 'id="join-room"' not in html
    assert "export function routeBetween(from, to, geo)" in (js_dir / "wander.js").read_text(
        encoding="utf-8"
    )


def test_lobby_has_create_class_button_and_half_opening_doors(app):
    """새 교실은 복도 아래 '프로젝트 추가' 단추로 만들고,
    교실 문은 오른쪽 문짝만 밀려 반쪽 열린다."""
    html = login(app.test_client(), "member").get("/").get_data(as_text=True)
    assert (
        'id="create-class"' in html
        and ">프로젝트 추가</button>" in html
        and "Create Class" not in html
    )
    lobby_js = (SRC / "static" / "js" / "lobby.js").read_text(encoding="utf-8")
    assert "newRoomDoor" not in lobby_js
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert ".door-fixed" in office_css
    opening = office_css[office_css.index(".classroom.opening .door-slide {") :]
    assert "translateX(-100%)" in opening[: opening.index("}")]


def test_lobby_and_admin_drop_extra_text_and_new_room_form(app):
    """복도 안내 글은 없고 프로젝트 추가는 복도 그림 바로 아래 오른쪽에 있다. 관리자 화면에는 새
    교실 칸이 없다.
    """
    client = login(app.test_client(), "admin")
    lobby = client.get("/").get_data(as_text=True)
    assert "처음 가는 교실은" not in lobby
    assert 'class="btn btn-primary create-class" id="create-class"' in lobby
    after_hall = lobby[lobby.index('id="hallway"') :]
    assert (
        after_hall.index("</section>")
        < after_hall.index('<div class="lobby-actions">')
        < after_hall.index('id="create-class"')
    )
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert ".create-class {" not in office_css  # 화면에 떠 있지 않다
    actions = office_css[office_css.index(".lobby-actions {") :]
    assert "justify-content: flex-end" in actions[: actions.index("}")]
    admin = client.get("/admin").get_data(as_text=True)
    assert 'id="project-form"' not in admin and "새 교실</h2>" not in admin
    assert "project-form" not in (SRC / "static" / "js" / "admin.js").read_text(encoding="utf-8")


def test_character_page_is_tidy_three_steps():
    """내 캐릭터: 미리보기(앞·옆·뒷모습)와 저장, 탭 바탕·옷장·내 책상(2단계)·애완동물(4차 F54)·
    교실(6차 F71).
    바탕 탭은 빠른 시작 · 1 사람 또는 동물 · 2 색 · 3 사진 얼굴. 비밀번호 칸은 없다.
    """
    me_html = (SRC / "templates" / "me.html").read_text(encoding="utf-8")
    me_js = (SRC / "static" / "js" / "me.js").read_text(encoding="utf-8")
    for title in ("빠른 시작", "사람 또는 동물", ">색<", "사진 얼굴"):
        assert title in me_html, title
    tabs = re.findall(r'role="tab" id="tab-(\w+)"', me_html)
    assert tabs == ["base", "wardrobe", "desk", "pets", "room"]
    for tab in tabs:
        assert f'id="panel-{tab}" role="tabpanel"' in me_html
    assert 'id="char-save"' in me_html and 'id="desk-save"' in me_html
    assert "body: { look: state.look }" in me_js and "body: { desk: state.desk }" in me_js
    assert "password" not in me_html and "password" not in me_js
    assert '["front", "앞모습"], ["standing-side", "옆모습"], ["standing", "뒷모습"]' in me_js


def test_compact_notes_tears_cheers_and_sparkling_progress():
    """포스트잇은 작게 여러 장씩, 머리 싸매면 눈물, 할 일을 끝낸 사람은 만세하고 완료도 막대는
    반짝인다.
    """
    js_dir = SRC / "static" / "js"
    board_css = (CSS_DIR / "board.css").read_text(encoding="utf-8")
    lane = board_css[board_css.index(".lane {") :]
    assert "repeat(auto-fill, minmax(6.5rem, 1fr))" in lane[: lane.index("}")]
    assert "-webkit-line-clamp: 2" in board_css[board_css.index(".note-title {") :]
    character_js = (js_dir / "character.js").read_text(encoding="utf-8")
    assert "const TEARS_A" in character_js and "face face-tears" in character_js
    assert 'if (pose === "cheer")' in character_js  # 서서 만세
    assert "  cheer: [" in character_js  # 책상에서 만세하는 팔 (기분마다의 팔 층 WORK_ARMS)
    character_css = (CSS_DIR / "character.css").read_text(encoding="utf-8")
    for selector in (
        ".desk.mood-hold .char-working .face-tears",
        ".desk.mood-cheer .char-working .arms-cheer",
        ".char-cheer .char-all",
    ):
        assert selector in character_css, selector
    office_js = (js_dir / "office.js").read_text(encoding="utf-8")
    assert "cheer: { weights: [0, 0, 0, 0]" in office_js  # 무작위로는 만세하지 않는다
    assert (
        "function completions(oldData, newData)" in office_js
        and "finished.forEach(celebrate)" in office_js
    )
    assert "wander.cheer(memberId)" in office_js
    assert "function cheer(memberId)" in (js_dir / "wander.js").read_text(encoding="utf-8")
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert ".hp-gain .hp-done" in office_css and ".hp-spark" in office_css
    # 2026-12-10 F30: 막대 앞 '완료도' 글자는 진행 표정 얼굴로 바뀌었다
    assert 'id="progress-face"' in (SRC / "templates" / "office.html").read_text(encoding="utf-8")
    assert "@media (max-width: 1024px)" in office_css  # 좁은 화면에서는 메모판이 화이트보드 아래로
    memo_js = (js_dir / "memo-board.js").read_text(encoding="utf-8")
    assert 'method: "PATCH"' in memo_js and "LONG_PRESS_MS" in memo_js


def test_task_writer_stands_at_whiteboard(app):
    """할 일 붙이기 창을 연 사람은 화이트보드 앞(나가는 화살표 옆)에서 보드를 보며 쓰는 모습으로
    보인다.
    """
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    front = html[html.index('class="front-board"') : html.index('id="front-memo"')]
    assert 'class="front-task" id="front-task"' in front
    js_dir = SRC / "static" / "js"
    office_js = (js_dir / "office.js").read_text(encoding="utf-8")
    assert 'writingSignal(projectId, "task", loadBoard)' in office_js
    assert "taskWriting.start()" in office_js and "taskWriting.stop()" in office_js
    assert '$("front-task").replaceChildren(...writersAt("task"))' in office_js
    assert "writing_memo" not in office_js
    memo_js = (js_dir / "memo-board.js").read_text(encoding="utf-8")
    assert 'writingSignal(projectId, "memo", reload)' in memo_js
    assert "memos/writing" not in memo_js
    writing_js = (js_dir / "writing.js").read_text(encoding="utf-8")
    assert "/writing`" in writing_js and "sendOnLeave(path, { spot, writing: false })" in writing_js
    wander_js = (js_dir / "wander.js").read_text(encoding="utf-8")
    assert (
        "for (const [left, right] of geo.avoid)" in wander_js and "function makeWay()" in wander_js
    )
    assert "wander.makeWay()" in office_js
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert ".front-task {" in office_css and ".write-bubble::before" in office_css
    assert 'el("span", { class: "write-bubble", "aria-hidden": "true" })' in office_js


def test_lobby_pages_with_arrows_and_only_my_doors(app):
    """복도는 한 줄: 교실이 많으면 양 끝 화살표로 옆 복도로 넘어가고(걸어가며 화면이 밀린다),
    복도에는 내 교실 문만 있어 모두 불이 켜져 있다 (2026-12-07: 불 꺼진 교실·자물쇠·'승인 대기'
    쪽지·참여 요청 창은 없앴다)."""
    html = login(app.test_client(), "member").get("/").get_data(as_text=True)
    for piece in ('id="hall-track"', 'id="hall-prev"', 'id="hall-next"'):
        assert piece in html, piece
    assert 'id="hall-page"' not in html  # 4차(F51): 쪽 번호 표지는 없앴다
    lobby_js = (SRC / "static" / "js" / "lobby.js").read_text(encoding="utf-8")
    for piece in (
        "async function turnPage(step)",
        "function doorsPerPage()",
        "hall.queued = step",
        "pageOf(from)",
        "hall.rooms = rooms;",
        'el("a", { class: "classroom-door", href: `/p/${room.id}`',
    ):
        assert piece in lobby_js, piece
    for gone in (
        "ACCESS DENIED",
        "policeTape",
        "doorLock",
        "knock",
        "padlock",
        "승인 대기",
        "참여를 요청",
        "/join`",
        "STATE_ORDER",
    ):
        assert gone not in lobby_js, gone
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    for gone in (".door-lock", ".door-note", "knocking", ":not(.is-open)", "--glass-dark"):
        assert gone not in office_css, gone
    for piece in (
        ".hall-next img {",
        "repeat(var(--per-page, 1), minmax(0, 1fr))",
        ".classrooms.from-right {",
    ):
        assert piece in office_css, piece
    assert ".door-tape" not in office_css
    tokens = (CSS_DIR / "tokens.css").read_text(encoding="utf-8")
    assert "--glass-lit:" in tokens and "--glass-dark" not in tokens  # 복도의 교실은 모두 불이 켜짐
    assert not (SRC / "static" / "img" / "padlock.svg").exists()
    # 옆 복도에서 밀려 들어오는 문들은 움직이지 않는 창(.hall-view)에서 잘린다
    assert '<div class="hall-view" id="hall-view">' in html
    view = office_css[office_css.index(".hall-view {") :]
    assert "overflow: hidden" in view[: view.index("}")]


def test_smaller_tools_memo_title_close_last_and_name_link(app):
    """보드마카·포스트잇 뭉치는 작게, Memo 글자는 너무 크지 않게(fs-4), 닫기는 오른쪽 위 X, 위
    막대의 내 이름은 밑줄 링크.
    """
    board_css = (CSS_DIR / "board.css").read_text(encoding="utf-8")
    marker = board_css[board_css.index(".marker img {") :]
    assert "width: 4.3125rem" in marker[: marker.index("}")]
    pad = board_css[board_css.index(".memo-pad img {") :]
    assert "width: 3rem" in pad[: pad.index("}")]
    letters = board_css[board_css.index(".memo-letters {") :]
    assert "font-size: var(--fs-4)" in letters[: letters.index("}")]
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    assert ">닫기</button>" not in html  # 아래쪽 '닫기' 단추 대신 머리줄 오른쪽 위 X
    for dialog in html.split("<dialog ")[1:]:
        head = dialog[dialog.index('<div class="dialog-head">') :]
        head = head[: head.index("</div>")]
        close = head[head.rindex("<button") :]  # 맨 오른쪽(마지막) 단추가 X
        assert 'class="dialog-x"' in close and 'aria-label="닫기"' in close, dialog[:60]
        assert 'shape-rendering="crispEdges"' in close
    assert 'class="btn btn-ghost name-link" href="/account"' in html
    assert 'id="name-form"' in login(app.test_client(), "member").get("/account").get_data(
        as_text=True
    )


def test_drag_only_status_assign_comments_and_age(app):
    """상태는 보드에서 끌어서만 바꾼다(자세히 보기에 상태 단추·버리기 없음). 담당자는 담당자
    지정하기, 누구나 댓글,
    이력은 X 옆 시계 단추로 여는 따로 창(옮김은 빼고), 붙인 사람 옆에 +N Day. 검증중 칸은 없다."""
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    task_dialog = html[html.index('<dialog id="task-dialog"') :]
    task_dialog = task_dialog[: task_dialog.index("</dialog>")]
    for gone in (
        'id="status-buttons"',
        'id="task-discard"',
        'id="task-move-fields"',
        'id="task-history"',
        'id="task-edit-fields"',
        "교실 담당자만",
        "다른 참여자에게 맡기기",
        "placeholder=",
    ):
        assert gone not in task_dialog, gone
    for piece in (
        'id="task-assign"',
        'id="comment-form"',
        'id="task-comments"',
        'id="task-history-open"',
        ">담당자 지정하기</h3>",
    ):
        assert piece in task_dialog, piece
    head = task_dialog[task_dialog.index('<div class="dialog-head">') :]
    head = head[: head.index("</div>")]
    # 시계는 X 바로 옆
    assert head.index('id="task-history-open"') < head.index('aria-label="닫기"')
    history = html[html.index('<dialog id="history-dialog"') :]
    assert 'id="task-history"' in history[: history.index("</dialog>")]
    js_dir = SRC / "static" / "js"
    detail_js = (js_dir / "task-detail.js").read_text(encoding="utf-8")
    assert 'entry.action !== "move"' in detail_js
    assert "`+${days} Day`" in detail_js
    assert "/comments`" in detail_js and 'to_status: "doing", assignee_id: assigneeId' in detail_js
    # 담당자 지정은 얼굴과 이름 단추, 제목·설명은 눌러서 그 자리에서 고친다, 빈 댓글 안내 글은 없다
    assert (
        'miniAvatar(person.character, person.name), el("span", { text: person.name })' in detail_js
    )
    assert "function startEdit(field)" in detail_js and 'event.key === "Escape"' in detail_js
    assert 'method: "PATCH"' in detail_js and "event.isComposing" in detail_js
    for gone in ("아직 댓글이 없어요", "댓글이 없어요.", "task-edit-title", "task-assign-go"):
        assert gone not in detail_js, gone
    board_js = (js_dir / "board.js").read_text(encoding="utf-8")
    assert "review" not in board_js and "검증중" not in board_js
    assert "handoff-name" not in board_js
    office_js = (js_dir / "office.js").read_text(encoding="utf-8")
    assert "handsToOther(task, body) && !state.data.can_manage" in office_js
    board_css = (CSS_DIR / "board.css").read_text(encoding="utf-8")
    assert "minmax(12rem, 1fr) minmax(13rem, 1.25fr) minmax(12rem, 1fr)" in board_css  # 세 칸


def test_notes_show_faces_only_and_sit_naturally():
    """진행중·완료 포스트잇은 얼굴만(마우스를 올리면 '하는 사람: 이름'), 댓글 수 딱지, 할 일마다
    다른 기울기.
    """
    board_js = (SRC / "static" / "js" / "board.js").read_text(encoding="utf-8")
    assert 'noteMeta(task, membersById, task.assignee, "하는 사람")' in board_js
    assert 'noteMeta(task, membersById, task.completed_by, "완료")' in board_js
    assert "const tip = `${role}: ${person.name}`" in board_js
    assert "`tilt-${task.id % TILTS}`" in board_js
    board_css = (CSS_DIR / "board.css").read_text(encoding="utf-8")
    for piece in (
        ".note.tilt-4 {",
        ".note-comments {",
        "transform: translateY(var(--nudge)) rotate(var(--tilt))",
    ):
        assert piece in board_css, piece


def test_progress_bar_three_colours_without_legend(app):
    """완료도 막대는 완료(초록) · 진행중(노랑) · 시작 안 한 해야할일(까망) 세 칸. 글자 범례 없이
    색으로만
    (칸에 마우스를 올리면 수가 뜨고, 화면 읽기용 글은 숨겨 둔다)."""
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    assert (
        'const HP_PARTS = [["done", "완료"], ["doing", "진행중"], ["todo", "해야할일"]]'
        in office_js
    )
    assert "part.title = `${label} ${progress[key]}개`;" in office_js
    assert "hp-key" not in office_js
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert ".hp-key" not in office_css and ".progress-label" not in office_css
    for key, token in (("done", "--hp-high"), ("doing", "--hp-mid"), ("todo", "--hp-todo")):
        rule = office_css[office_css.index(f"\n.hp-{key} {{") :]
        assert token in rule[: rule.index("}")], key
    tokens = (CSS_DIR / "tokens.css").read_text(encoding="utf-8")
    assert "--hp-mid: #f5c542" in tokens  # 진행중은 노랑
    assert "--hp-todo: #1a1418" in tokens  # 해야할일은 까만색
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    assert '<p class="sr-only" id="progress-label"></p>' in html


def test_desks_rows_by_headcount():
    """책상은 우리 쪽을 보고 줄지어: 1명 하나, 2~4명 둘씩, 5~6명 셋씩, 7명부터 넷씩(8명이면 4×2)."""
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    for piece in (
        "if (count <= 1) return 1;",
        "if (count <= 4) return 2;",
        "if (count <= 6) return 3;",
        "`desk-grid per-${perRow(members.length)}`",
    ):
        assert piece in office_js, piece
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    assert ".desk-grid.per-4 {\n  grid-template-columns: repeat(4, auto);" in office_css
    wide = office_css[office_css.index("@media (max-width: 1024px)") :]
    assert ".desk-grid.per-4 {\n    grid-template-columns: repeat(3, auto);" in wide


def test_copier_opens_report_popup_and_ai_key_input_is_hidden(app):
    """복사기는 새 탭이 아니라 교실 위 창(iframe)에 보고서를 띄운다. AI 키 입력 칸은 6차 F69 로
    화면에서 뺐다(서버 API 는 남김) — 교실 안내에도 내 정보 링크가 없다.
    """
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    assert "window.open" not in office_js
    assert "/report?embed=1`" in office_js and '$("report-dialog").showModal()' in office_js
    client = login(app.test_client(), "member")
    html = client.get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    assert 'id="report-frame"' in html
    assert 'id="minutes-key"' not in html and "#ai-key" not in html
    assert 'id="new-task-tab-ai"' in html and 'id="organize-text"' in html
    minutes_js = (SRC / "static" / "js" / "minutes.js").read_text(encoding="utf-8")
    assert "api_key" not in minutes_js
    account = client.get("/account").get_data(as_text=True)
    assert 'id="ai-key"' not in account and 'id="ai-key-form"' not in account
    account_js = (SRC / "static" / "js" / "account.js").read_text(encoding="utf-8")
    assert "/api/me/ai-key" not in account_js


def test_trash_shows_heap_not_count_and_can_be_emptied(app):
    """쓰레기통은 개수 대신 쌓인 모습(종이가 솟고·넘침), 되살리기는 둥근 화살표 아이콘,
    교실 담당자는 쓰레기통 비우기. 지난 스프린트 '볼 수만 있어요' 딱지는 없다."""
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    for gone in ('id="trash-count"', 'id="readonly-badge"'):
        assert gone not in html, gone
    for piece in (
        'class="trash-papers"',
        'class="trash-ball"',
        'id="trash-empty"',
        ">쓰레기통 비우기</button>",
    ):
        assert piece in html, piece
    # 9차 고침: 그림 주소도 판 주소(/static/v/<판>/…)
    assert re.search(r'data-restore-icon="/static/v/[0-9a-f]{12}/img/restore\.svg"', html)
    office_js = (SRC / "static" / "js" / "office.js").read_text(encoding="utf-8")
    for piece in (
        'trash.classList.toggle("trash-overflow", overflow)',
        "/trash/empty`",
        'askConfirm({ title: "쓰레기통 비우기"',
        'class: "restore-btn"',
        "state.data?.can_manage",
        '${sprint.past ? " · 지난" : ""}',
    ):
        assert piece in office_js, piece
    for gone in ("trash-count", "볼 수만 있어요", "readonly-badge", 'text: "되살리기"'):
        assert gone not in office_js, gone
    board_css = (CSS_DIR / "board.css").read_text(encoding="utf-8")
    for piece in (
        ".trash-heaped .trash-papers {",
        ".trash-overflow .trash-lid {",
        ".restore-btn {",
    ):
        assert piece in board_css, piece
    assert ".trash-count" not in board_css
    for name in (
        "trash-papers.svg",
        "paper-ball.svg",
        "restore.svg",
        "eraser.svg",
        "marker-write.svg",
    ):
        assert 'shape-rendering="crispEdges"' in (SRC / "static" / "img" / name).read_text(
            encoding="utf-8"
        ), name


def test_sprint_switch_wipes_diagonally():
    """스프린트를 바꿀 때 지우개·마커는 비스듬한 선을 따라 대각선으로 오간다(자연스러운
    ease-in-out). (복도의 자물쇠는 2026-12-07 초대 코드로 바꾸며 없앴다.)"""
    wipe_js = (SRC / "static" / "js" / "board-wipe.js").read_text(encoding="utf-8")
    for piece in (
        "function edgeEnds(edge, slant, lean)",
        "polygon(",
        'strokePath(box, slant, "/"',
        'strokePath(box, slant, "\\\\"',
        "cubic-bezier(",
        "opacity: 0",
    ):
        assert piece in wipe_js, piece
    assert "inset(" not in wipe_js and "steps(" not in wipe_js


def test_themed_confirm_school_name_and_topbar_icons(app):
    """확인은 브라우저 팝업이 아니라 페이지 안 도트풍 창(askConfirm), 이름은 TeamSchool,
    위 막대의 내 캐릭터는 얼굴, 나가기는 아이콘."""
    client = login(app.test_client(), "member")
    for path in ("/", f"/p/{ids(app)['project']}", "/me", "/account"):
        html = client.get(path).get_data(as_text=True)
        assert 'id="confirm-dialog"' in html and 'id="confirm-ok"' in html, path
        assert "TeamSchool" in html and "TeamOffice" not in html, path
        nav = html[html.index('<nav aria-label="주 메뉴">') : html.index("</nav>")]
        assert 'class="me-link" href="/me" aria-label="내 캐릭터"' in nav and 'id="me-face"' in nav
        assert ">내 캐릭터</a>" not in nav
        logout = nav[nav.index('id="logout"') :]
        assert 'aria-label="나가기"' in logout[:200] and 'shape-rendering="crispEdges"' in logout
        assert ">나가기</button>" not in nav
    js_dir = SRC / "static" / "js"
    for name in sorted(js_dir.glob("*.js")):
        code = name.read_text(encoding="utf-8")
        assert "window.confirm(" not in code and "window.alert(" not in code, name.name
    api_js = (js_dir / "api.js").read_text(encoding="utf-8")
    assert (
        "export function askConfirm(" in api_js and "export async function setTopbarFace(" in api_js
    )
    manage_js = (js_dir / "manage.js").read_text(encoding="utf-8")
    assert 'askConfirm({ title: "새 코드 만들기"' in manage_js
    assert "setTopbarFace(character)" in (js_dir / "me.js").read_text(encoding="utf-8")
    base_css = (CSS_DIR / "base.css").read_text(encoding="utf-8")
    for piece in (".confirm-dialog {", ".me-link {", ".icon-btn {"):
        assert piece in base_css, piece


def test_hallway_windows_between_doors_and_slower_motion():
    """복도의 문과 문 사이에는 교실 창문(커튼·화분·블라인드·그림 등 교실마다 다름)이 있고,
    스프린트 바꾸기·교실 나가기 연출은 천천히."""
    lobby_js = (SRC / "static" / "js" / "lobby.js").read_text(encoding="utf-8")
    assert (
        'const WINDOW_LOOKS = ["plain", "curtain", "flower", "tied", "cactus", "blind", "drawing"]'
        in lobby_js
    )
    assert "function hallWindow(room)" in lobby_js and "hallWindow(room));" in lobby_js
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    for piece in (
        ".hall-window {",
        ".win-glass {",
        ".win-curtain,",
        ".win-blind {",
        ".prop-flower {",
        "--door-slot: 20rem;",
    ):
        assert piece in office_css, piece
    glass = office_css[office_css.index(".win-glass {") :]
    assert "background: var(--glass-lit)" in glass[: glass.index("}")]
    for name in ("win-flower.svg", "win-cactus.svg", "win-drawing.svg"):
        assert 'shape-rendering="crispEdges"' in (SRC / "static" / "img" / name).read_text(
            encoding="utf-8"
        )
    wipe_js = (SRC / "static" / "js" / "board-wipe.js").read_text(encoding="utf-8")
    assert "const ERASE_MS = 2600;" in wipe_js and "const WRITE_MS = 2800;" in wipe_js
    wander_js = (SRC / "static" / "js" / "wander.js").read_text(encoding="utf-8")
    assert "const EXIT_SPEED_REM = 4.5;" in wander_js
    assert "COME_OUT_SPEED_REM" in lobby_js


def test_coins_in_topbar_and_shop_at_hallway_start(app):
    """위 막대에 내 코인(동전+개수)이 있고, 첫 쪽 복도 맨 왼쪽(첫 교실 앞)의 내려가는 계단으로
    매점에 간다.
    교실이 늘면 복도는 오른쪽으로 길어지므로 계단은 첫머리에 있다. 옆에서 본 계단처럼 바닥이 한
    단씩 왼쪽 아래로
    내려가 복도 아래 끝 밖으로 이어지고(복도 그림 밖으로 튀어나오지 않는다), 벽에 난간, 위에는
    글자 없이 아래쪽
    초록 화살표만. 매점은 상품 없이 셔터에 '준비중..' 쪽지만 붙어 있고, 왼쪽 계단으로 복도에
    올라간다.
    (2026-12-10 2단계: 셔터가 말려 올라가고 아래에 진열대가 열린다 — '준비중..' 쪽지는 없다)"""
    client = login(app.test_client(), "member")
    for path in ("/", f"/p/{ids(app)['project']}", "/me", "/account", "/shop"):
        nav = client.get(path).get_data(as_text=True)
        nav = nav[nav.index('<nav aria-label="주 메뉴">') : nav.index("</nav>")]
        assert 'id="coin-chip" title="내 코인"' in nav and "img/coin.svg" in nav, path
        assert (
            '<span class="sr-only">내 코인 </span><span class="coin-count" id="coin-count">0</span>'
            in nav
        )
    lobby = client.get("/").get_data(as_text=True)
    hallway = lobby[lobby.index('id="hallway"') : lobby.index("</section>")]
    assert "매점" not in hallway  # 복도 그림에 '매점' 글자는 없다 (계단은 lobby.js 가 그린다)
    shop = client.get("/shop").get_data(as_text=True)
    assert "js/shop.js" in shop and 'data-page="shop"' in shop
    scene = shop[shop.index('id="shop-hall"') : shop.index("</section>")]
    assert "준비중" not in shop
    assert 'href="/?from=shop" aria-label="복도로 올라가기"' in scene
    texts = [part.split("<", 1)[0].strip() for part in scene.split(">")[1:]]
    # 매점 그림 안의 글자는 간판뿐 (할인 쪽지는 shop.js 가 채운다)
    assert [text for text in texts if text] == ["매점"]
    js_dir = SRC / "static" / "js"
    lobby_js = (js_dir / "lobby.js").read_text(encoding="utf-8")
    assert 'from === "shop"' in lobby_js and "onclick: live ? goShop" in lobby_js
    # 첫 쪽 복도 맨 앞에 옆에서 본 계단(계단참 + 왼쪽 아래로 내려가는 6단, 벽 난간, 글자 없이
    # 화살표)을 두고,
    # 옆 복도로 넘어가면 첫 쪽 문들과 함께 밀려 간다. 내 캐릭터는 계단 기울기대로 왼쪽 아래로 내려가
    # 복도 아래 끝 밖으로
    # 사라지고, 올라올 때는 거꾸로. 한 쪽의 문 수는 왼쪽 첫머리 자리를 빼고 센다
    for piece in (
        'href: "/shop", "aria-label": "매점으로 내려가기"',
        'id: live ? "to-shop" : null',
        'class: "stairs-down-arrow", src: ARROW_SRC',
        'const RAIL_SRC = "/static/img/stair-rail.svg";',
        "const STAIR_STEPS = 6;",
        'step.style.setProperty("--i", String(i));',
        "return page === 0 ? [stairsItem(live), ...doors] : doors;",
        "...doorsOf(target, false)",
        "await stepTo(walker.node, edge, below, STAIRS_SPEED_REM);",
        "await stepTo(walker.node, below, edge, STAIRS_SPEED_REM);",
        'hallMeasure("--hall-start") + hallMeasure("--hall-side")',
    ):
        assert piece in lobby_js, piece
    stairs_item = lobby_js[lobby_js.index("function stairsItem(live)") :]
    assert "text:" not in stairs_item[: stairs_item.index("\n}\n")]  # 글자 없음
    assert "sinkAt" not in (js_dir / "walk.js").read_text(encoding="utf-8")
    shop_js = (js_dir / "shop.js").read_text(encoding="utf-8")
    assert "async function arrive()" in shop_js and "async function goUp(event)" in shop_js
    api_js = (js_dir / "api.js").read_text(encoding="utf-8")
    assert "export function setTopbarCoins(total, announce = true)" in api_js
    assert "setTopbarCoins(coins)" in (js_dir / "office.js").read_text(encoding="utf-8")
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    for piece in (
        ".hall-start {",
        ".stair-step {",
        ".stair-step:first-child {",
        ".stair-rail {",
        ".stairs-down-arrow {",
        ".hall-me.stairs-out {",
        ".shop-hall {",
        ".shop-stairs {",
    ):
        assert piece in office_css, piece
    stairs = office_css[office_css.index(".hall-stairs {") :]
    assert "top: 100%" not in stairs[: stairs.index("}")]  # 복도 아래로 튀어나오지 않는다
    for rule, value in (
        (".classrooms {", "padding: 0 var(--hall-side) 0 var(--hall-start)"),
        (".hall-start {", "left: 0"),
        # 계단을 내려가는 내 캐릭터는 복도 아래 끝에서 가려진다
        (".hallway {", "overflow: hidden"),
        # 계단참 1.5rem + 6단 × 1rem (lobby.js 가 숫자로 읽는다)
        (".hallway {", "--hall-start: 7.5rem;"),
        (".stair-step {", "var(--i) * var(--stair-rise)"),
    ):
        block = office_css[office_css.index(rule) :]
        assert value in block[: block.index("}")], rule
    assert ".coin-chip {" in (CSS_DIR / "base.css").read_text(encoding="utf-8")
    for name in ("coin.svg", "shop-front.svg", "stairs-up.svg", "stair-rail.svg"):
        assert 'shape-rendering="crispEdges"' in (SRC / "static" / "img" / name).read_text(
            encoding="utf-8"
        )


def test_lobby_join_button_dialog_and_empty_note(app):
    """복도 아래 '프로젝트 추가' 왼쪽에 같은 모양의 '프로젝트 참여' 단추, 누르면 도트풍 창에
    초대 코드 한 칸. 성공하면 복도를 새로 그리고 내 캐릭터가 그 교실 문으로 걸어 들어간다.
    교실이 없으면 안내 쪽지 (F3·F4)."""
    html = login(app.test_client(), "outsider").get("/").get_data(as_text=True)
    actions = html[html.index('<div class="lobby-actions">') :]
    actions = actions[: actions.index("</div>")]
    assert actions.index('id="join-class"') < actions.index('id="create-class"')
    assert 'class="btn btn-primary join-class" id="join-class"' in actions
    assert ">프로젝트 참여</button>" in actions
    dialog = html[html.index('<dialog id="join-dialog"') :]
    dialog = dialog[: dialog.index("</dialog>")]
    for piece in (
        'class="dialog-head"',
        'id="join-title">프로젝트 참여</h2>',
        'id="join-code"',
        'placeholder="ABCD-EFGH"',
        'id="join-error"',
        'id="join-submit"',
    ):
        assert piece in dialog, piece
    hallway = html[html.index('id="hallway"') : html.index("</section>")]
    assert 'id="hall-empty" hidden' in hallway and "프로젝트 참여" in hallway
    assert 'id="hall-people"' in hallway
    lobby_js = (SRC / "static" / "js" / "lobby.js").read_text(encoding="utf-8")
    for piece in (
        'api("/api/join", { method: "POST", body: { code: $("join-code").value } })',
        "walkIn(roomId);",
        '$("hall-empty").hidden = hall.rooms.length > 0;',
        "presence.leaveThen(href);",
        "presence.stop();",
        "presence.start();",
        "crowd.show(hall.page, count);",
        "crowd.resettle();",
    ):
        assert piece in lobby_js, piece
    # 복도 신호·나가기는 매점과 함께 쓰는 presence-loop.js 로 옮겼다 (4차 F56)
    loop_js = (SRC / "static" / "js" / "presence-loop.js").read_text(encoding="utf-8")
    for piece in (
        'sendOnLeave("/api/hall/leave", {})',
        'api("/api/hall/here", { method: "POST", body: body() })',
        "if (document.hidden || state.leaving || state.beat) return;",
        "if (state.beat) await state.beat;",
        "setInterval(beat, BEAT_MS);",
        'window.addEventListener("pagehide", leave);',
    ):
        assert piece in loop_js, piece
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    actions_css = office_css[office_css.index(".lobby-actions {") :]
    assert "gap: var(--space-2)" in actions_css[: actions_css.index("}")]


def test_manage_page_has_invite_code_instead_of_requests(app):
    """담당자 관리의 '참여 요청' 칸은 '초대 코드' 칸으로: 지금 코드(크게)·복사·새 코드 만들기(있으면
    확인 창)·코드 끄기. 내보내기는 그대로."""
    html = login(app.test_client(), "owner").get(f"/p/{ids(app)['project']}/manage")
    html = html.get_data(as_text=True)
    assert "참여 요청" not in html and "pending-list" not in html
    for piece in ('id="invite-code"', 'id="invite-copy"', 'id="invite-new"', 'id="invite-off"'):
        assert piece in html, piece
    assert ">새 코드 만들기</button>" in html and ">코드 끄기</button>" in html
    manage_js = (SRC / "static" / "js" / "manage.js").read_text(encoding="utf-8")
    for piece in (
        "const inviteUrl = `/api/projects/${projectId}/invite`;",
        "navigator.clipboard.writeText(text)",  # 코드·링크 복사가 함께 쓰는 copyText
        "copyText(inviteCode,",
        "if (inviteCode) {",
        "/members/${member.id}/remove`",
    ):
        assert piece in manage_js, piece
    for gone in ("status=pending", "decision", "pendingItem"):
        assert gone not in manage_js, gone
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    code = office_css[office_css.index(".invite-code {") :]
    assert "font-size: var(--fs-6)" in code[: code.index("}")]


def test_hall_people_walk_chat_and_stay_still_when_reduced():
    """복도에 함께 있기(F25): 다른 사람들은 쪽마다 최대 12명, 걷기는 walk.js, 이야기는 교실의
    chat 모양·CSS 를 같이 쓰고, 한꺼번에 걷는 사람은 1/3, 움직임 줄이기면 서 있기만. 문·단추를
    가리지 않고 이름은 F23 말풍선."""
    js_dir = SRC / "static" / "js"
    people_js = (js_dir / "hall-people.js").read_text(encoding="utf-8")
    for piece in (
        "walkPath(walker, points, speed,",
        "forEachReady(people, { share: WALKERS_SHARE, retry: RETRY_MS }",
        "removeWalker(people, walker);",
        'import { drawCharacter, nameBubble } from "./character.js";',
        "const MAX_PER_PAGE = 12;",
        "const WALKERS_SHARE = 1 / 3;",
        'el("span", { class: "talk-bubble", "aria-hidden": "true" })',
        'setPose(walker, "standing-side", { left: chat.left, mood: "chat" });',
        'walker.node.classList.toggle("talk-1", chat.second);',
        "if (document.hidden || reduced() || !people.size) return;",
        "if (!comeIn || reduced()) {",
        "document.elementsFromPoint(x, y)",
        "controlBelow(event.clientX, event.clientY)?.click();",
        # 터치: 아래에 문·단추가 있으면 그것을, 없을 때만 이름을
        "if (control) control.click();",
        'else holder.classList.toggle("show-name");',
        ".slice(0, MAX_PER_PAGE)",
    ):
        assert piece in people_js, piece
    assert "export function nameBubble(member, ...extra)" in (js_dir / "character.js").read_text(
        encoding="utf-8"
    )
    assert "function nameBubble" not in (js_dir / "office.js").read_text(encoding="utf-8")
    # 교실·복도가 공용 도우미(walk.js)를 쓰고 같은 것을 따로 두지 않는다
    for name in ("wander.js", "hall-people.js"):
        code = (js_dir / name).read_text(encoding="utf-8")
        for gone in (
            "const between =",
            "function weightedChoice(",
            "function pathLength(",
            "const plan = walker.plan",
        ):
            assert gone not in code, (name, gone)
    # 사람 층은 교실·복도가 같은 .people-layer 규칙을 쓴다. 복도 층에는 z-index 가 없다('나'와 앞뒤)
    office_css = (CSS_DIR / "office.css").read_text(encoding="utf-8")
    layer = office_css[office_css.index(".people-layer {") :]
    layer = layer[: layer.index("}")]
    assert "pointer-events: none" in layer and "z-index" not in layer
    person = office_css[office_css.index(".people-layer > .person {") :]
    assert "pointer-events: auto" in person[: person.index("}")]
    assert ".hall-people {" not in office_css and ".hall-person {" not in office_css
    lobby_html = (SRC / "templates" / "lobby.html").read_text(encoding="utf-8")
    office_html = (SRC / "templates" / "office.html").read_text(encoding="utf-8")
    assert 'class="people-layer hall-people" id="hall-people"' in lobby_html
    assert 'class="people-layer wander" id="wander"' in office_html
    # 움직임 줄이기면 모든 움직임이 멈춘다 (base.css 의 전체 규칙)
    base_css = (CSS_DIR / "base.css").read_text(encoding="utf-8")
    assert "@media (prefers-reduced-motion: reduce)" in base_css


# --- 1단계 (2026-12-10) ---------------------------------------------------------------
JS_DIR = SRC / "static" / "js"
TEMPLATES = SRC / "templates"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_progress_face_replaces_progress_word():
    office_html = _read(TEMPLATES / "office.html")
    assert "완료도" not in office_html and 'id="progress-face"' in office_html
    office_js = _read(JS_DIR / "office.js")
    assert "export function progressMood(progress)" in office_js
    for mood in ("calm", "party", "anxious", "tired", "happy"):
        assert f'"{mood}"' in office_js or f"{mood}:" in _read(JS_DIR / "character.js"), mood
    character_js = _read(JS_DIR / "character.js")
    assert "export function drawProgressFace(mood)" in character_js
    for mood in ("calm", "anxious", "tired", "happy", "party"):
        assert f"  {mood}: {{" in character_js, mood
    assert ".face-bounce" in _read(CSS_DIR / "office.css")


def test_memo_blind_cord_and_motion():
    office_html = _read(TEMPLATES / "office.html")
    assert 'id="memo-blind-cord"' in office_html
    assert 'aria-pressed="false"' in office_html and 'aria-controls="memo-list"' in office_html
    board_css = _read(CSS_DIR / "board.css")
    assert "steps(6)" in board_css and ".memo-board.blind-down .blind-sheet" in board_css
    memo_js = _read(JS_DIR / "memo-board.js")
    assert "memo-blind:${projectId}" in memo_js and "list.inert = down" in memo_js
    # 움직임 줄이기면 전역 규칙이 transition·animation 을 끈다
    base_css = _read(CSS_DIR / "base.css")
    assert (
        "prefers-reduced-motion: reduce" in base_css and "transition: none !important" in base_css
    )


def test_memo_move_survives_redraw_and_touch_scroll():
    memo_js = _read(JS_DIR / "memo-board.js")
    assert "if (moving) {\n      held = data;" in memo_js
    assert "touch-action: none" in _read(CSS_DIR / "board.css")


def test_topbar_notes_and_notices_buttons(app):
    html = login(app.test_client(), "member").get("/").get_data(as_text=True)
    for element_id in ("notes-btn", "notices-btn", "notes-dialog", "notices-dialog", "note-form"):
        assert f'id="{element_id}"' in html, element_id
    assert 'import("./notes.js")' in _read(JS_DIR / "api.js")
    notes_js = _read(JS_DIR / "notes.js")
    assert "/api/notes/unread" in notes_js and "POLL_MS = 15000" in notes_js
    assert "document.hidden" in notes_js
    assert 'id="notes-btn"' not in app.test_client().get("/login").get_data(as_text=True)


def test_admin_page_has_notice_editor(app):
    html = login(app.test_client(), "admin").get("/admin").get_data(as_text=True)
    assert 'id="notice-form"' in html and 'id="notice-admin-list"' in html
    assert "/api/admin/notices" in _read(JS_DIR / "admin.js")


def test_lobby_door_shows_new_tasks():
    lobby_js = _read(JS_DIR / "lobby.js")
    assert "room.new_for_me" in lobby_js and "새로 맡은 일" in lobby_js
    assert ".new-task-note" in _read(CSS_DIR / "office.css")


def test_manage_has_link_copy_and_join_page_script(app):
    owner = login(app.test_client(), "owner")
    html = owner.get(f"/p/{ids(app)['project']}/manage").get_data(as_text=True)
    assert "링크 복사" in html
    assert "/join/${inviteCode}" in _read(JS_DIR / "manage.js")
    assert '"/api/join"' in _read(JS_DIR / "join.js")


def test_signup_has_email_and_goes_to_character_first(app):
    html = app.test_client().get("/signup").get_data(as_text=True)
    assert 'name="email"' in html and 'type="email"' in html
    auth_js = _read(JS_DIR / "auth.js")
    assert "/me?welcome=1" in auth_js and "/api/password/forgot" in auth_js


def test_done_dialog_credit_and_trash_hint():
    office_html = _read(TEMPLATES / "office.html")
    assert 'id="done-credit"' in office_html and "담당자만 비울 수 있어요" in office_html
    office_js = _read(JS_DIR / "office.js")
    assert "님 이름으로 완료돼요." in office_js
    assert '$("trash-empty").disabled = !canEmptyTrash();' in office_js


# --- 2단계 (2026-12-10): 바탕·옷장·책상·매점·시즌 (F34~F39) ---------------------------------
LOOK_ART = JS_DIR / "look-art.js"
DESK_ART_MARK = "// --- 내 책상"


def _table(text: str, start: str) -> str:
    """JS 상수 표 하나(start 부터 맨 처음 닫는 '\\n};' 까지)."""
    block = text[text.index(start) :]
    return block[: block.index("\n};")]


def _has_key(table: str, key: str) -> bool:
    return re.search(rf"^\s+{re.escape(key)}: ", table, re.M) is not None


def test_every_shop_item_has_art():
    """상품 데이터의 모든 상품이 그림 표(look-art.js)나 CSS(자국·책상 색)에 있다."""
    from src import shop

    art = _read(LOOK_ART)
    character_css = _read(CSS_DIR / "character.css")
    office_css = _read(CSS_DIR / "office.css")
    tables = {
        "outfit": _table(_read(JS_DIR / "outfit-art.js"), "export const OUTFITS"),  # 8차(F78)
        "hat": _table(art, "export const HATS_EXTRA"),
        "effect": _table(art, "export const EFFECTS"),
        "monitor": _table(art, "export const MONITORS"),
    }
    desk_items = _table(art, "export const DESK_ITEMS")
    trails = _table(art, "export const TRAILS")
    for item in shop.catalog():
        if item.slot in shop.ROOM_SLOTS or item.slot in shop.PET_SLOTS:
            continue  # 교실 상품·애완동물(room-art.js)은 test_every_room_item_has_art
        if item.slot == "trail":  # 예전 자국은 CSS 도형, 5차(F63) 자국은 픽셀 그림 표(TRAILS)
            drawn = f".trail-{item.id} {{" in character_css or _has_key(trails, item.id)
            assert drawn, item.id
        elif item.slot == "desk_color":
            assert f".desk-top.desk-color-{item.id} {{" in office_css, item.id
        else:
            assert _has_key(tables.get(item.slot, desk_items), item.id), item.id


def test_every_base_value_has_art():
    """바탕(F34)의 머리 모양·동물·눈·안경·무늬, 무료 모자가 모두 그림이 있다."""
    from src import characters

    art = _read(LOOK_ART)
    character_js = _read(JS_DIR / "character.js")
    hair = _table(character_js, "const HAIR = {") + _table(art, "export const HAIR_EXTRA")
    for style in characters.HAIR_STYLES:
        assert _has_key(hair, style), style
    animals = _table(character_js, "const EARS = {") + _table(art, "export const SPECIES_EXTRA")
    for animal in characters.ANIMALS:
        assert _has_key(animals, animal), animal
    for name in ("EYES_FRONT", "EYES_SIDE"):
        for eyes in characters.EYES:
            assert _has_key(_table(art, f"export const {name}"), eyes), (name, eyes)
    for name in ("GLASSES_FRONT", "GLASSES_SIDE"):
        for glasses in characters.GLASSES[1:]:
            assert _has_key(_table(art, f"export const {name}"), glasses), (name, glasses)
    masks = _table(art, "export const PATTERN_MASKS")
    assert _has_key(masks, "spots") and _has_key(masks, "stripes")
    assert 'look.pattern === "socks"' in character_js  # 양말은 손발 색만 바꾼다
    accessory = _table(character_js, "const ACCESSORY = {")
    for hat in characters.FREE_WEAR["hat"][1:]:
        assert _has_key(accessory, hat), hat


def test_pixel_maps_keep_their_width():
    """캐릭터 지도는 16칸 너비, 책상 물건·모니터는 그림마다 줄 너비가 같다."""
    art = _read(LOOK_ART)
    character_part, desk_part = art.split(DESK_ART_MARK, 1)
    rows = re.findall(r'"([.A-Za-z]{12,})"', character_part)
    assert rows and all(len(row) == 16 for row in rows), [row for row in rows if len(row) != 16]
    pictures = re.findall(r"rows: \[(.*?)\]", desk_part, re.S)
    pictures += re.findall(
        r"^\s+\w+: \[(.*?)\],$", _table(desk_part, "export const DESK_ITEMS"), re.M | re.S
    )  # 6차(F67) 피규어처럼 여러 줄에 걸친 지도도 하나로 센다
    # 모니터 5, 책상 물건 18 (4차 F55 까지), 모니터 위 8 (5차 F62),
    # 8차 크리스마스 3(F86)·책상 옆 4(F85), 10차 신년 4(F102)·일반 12(F103)
    assert len(pictures) == 5 + 18 + 8 + 3 + 4 + 4 + 12
    for picture in pictures:
        widths = {len(row) for row in re.findall(r'"([^"]+)"', picture)}
        assert len(widths) == 1, picture


def test_effects_and_trails_respect_reduced_motion():
    """이펙트는 멈춘 한 장, 걸음 자국은 안 그림 (F37). 눈은 4차(F45)에 없앴다(round4 시험)."""
    character_css = _read(CSS_DIR / "character.css")
    reduced = character_css[character_css.rindex("@media (prefers-reduced-motion: reduce)") :]
    assert ".char-effect.fx-frame-b" in reduced and ".trail-mark {" in reduced
    assert ".char-effect.fx-frame-b {\n  opacity: 0;" in character_css  # 기본은 첫 프레임만
    walk_js = _read(JS_DIR / "walk.js")
    assert "if (!kind || reducedMotion.matches) return () => {};" in walk_js
    # 7차(F72): 0.15초마다·0.7초 동안·한 사람 10개
    assert "const TRAIL_MAX = 10;" in walk_js and "const TRAIL_LIFE_MS = 700;" in walk_js
    assert "svg.dataset.trail = look.trail" in _read(JS_DIR / "character.js")


def test_desk_items_and_new_work_moods():
    """책상 위 물건과, 가진 것이 있을 때만 뽑는 마시기·먹기·두 모니터·피규어 모션 (F38)."""
    office_js = _read(JS_DIR / "office.js")
    for mood, need in (
        ("drink", 'desk.drink !== "none"'),
        ("eat", 'desk.food !== "none"'),
        ("look2", 'desk.monitor === "monitor_two"'),
        ("figure", 'desk.figure !== "none"'),
    ):
        line = next(line for line in office_js.splitlines() if line.startswith(f"  {mood}: {{"))
        assert need in line or need in office_js[office_js.index(line) :][:200], mood
    assert "filter(([, mood]) => !mood.needs || mood.needs(desk))" in office_js
    character_css = _read(CSS_DIR / "character.css")
    assert ".desk.mood-drink .char-working .arms-drink," in character_css
    assert ".desk.mood-look2 .char-working .char-head {" in character_css
    office_css = _read(CSS_DIR / "office.css")
    assert (
        ".desk.mood-drink .desk-drink,\n.desk.mood-eat .desk-food {\n  visibility: hidden;"
        in office_css
    )
    assert ".desk.mood-figure .desk-figure {" in office_css


def test_shop_page_has_shelf_tabs_buy_dialog_and_season(app):
    """매점(F35·F39): 셔터·진열대·사기 확인 창, 시즌 리스와 장식(4차 F45).

    할인 쪽지는 5차 F58 에서 뺐다.
    """
    page = login(app.test_client(), "member").get("/shop").get_data(as_text=True)
    for piece in (
        'id="shop-shelf"',
        'id="shelf-tabs" role="tablist"',
        'id="buy-dialog"',
        'id="buy-ok"',
        ">입어 보기</a>",
        'class="shop-shutter"',
        "img/wreath.svg",
    ):
        assert piece in page, piece
    shop_js = _read(JS_DIR / "shop.js")
    tabs = shop_js[shop_js.index("const SHELF_TABS") : shop_js.index("const DESK_TAB")]
    labels = re.findall(r'\[(?:"\w+"|ROOM_TAB), "([^"]+)"\]', tabs)
    labels += re.findall(r'\[PET_SLOT, "([^"]+)"\]', tabs)
    assert sorted(labels) == sorted(["옷", "모자", "이펙트", "자국", "책상", "애완동물", "교실"])
    for piece in (
        "const body = buyBody(item)",
        "setTopbarCoins(result.coins)",
        "`내 코인 ${shop.data.coins}`",  # 6차 F68: 사면 남는 코인 대신 가진 코인만
        'seasonDecor("shop", $("shop-hall"), season)',
        '$("shop-front").classList.add("open")',
    ):
        assert piece in shop_js, piece
    assert 'seasonDecor("hall", $("doors"), hall.season, hall.page)' in _read(JS_DIR / "lobby.js")
    assert 'shape-rendering="crispEdges"' in _read(SRC / "static" / "img" / "wreath.svg")


def test_new_scripts_set_styles_through_cssom_for_csp():
    """CSP(style-src 'self')는 style 속성 글자를 막는다. 새 그림·화면 코드는 CSSOM 으로만 넣는다."""
    for name in (
        "character.js",
        "look-art.js",
        "desk-view.js",
        "shop-art.js",
        "season.js",
        "me.js",
        "shop.js",
        "room-art.js",
        "room-view.js",
        "lounge.js",
        "pets.js",
        "decor.js",
        "shop-room.js",
        "wander.js",
    ):
        code = _read(JS_DIR / name)
        assert "style: `" not in code and 'style: "' not in code, name
        assert 'setAttribute("style"' not in code, name


def test_client_desk_fallback_matches_server_default():
    """화면의 책상 기본값(NO_DESK, 캐릭터가 없을 때)은 서버 default_desk() 와 같다."""
    from src import characters

    desk_view = _read(JS_DIR / "desk-view.js")
    line = next(row for row in desk_view.splitlines() if row.startswith("export const NO_DESK"))
    pairs = dict(re.findall(r'(\w+): "(\w+)"', line))
    assert pairs == characters.default_desk()


ROOM_ART = JS_DIR / "room-art.js"


def _coat_table(art: str, kind: str) -> str:
    coats = _table(art, "export const COATS")
    block = coats[coats.index(f"  {kind}: {{") :]
    first_line = block.split("\n", 1)[0]
    if not first_line.endswith("{"):  # 한 줄짜리: hamster: { default: {...} },
        return first_line.replace(f"{kind}: {{ ", "\n  ")
    return block[: block.index("\n  },")]


def test_every_room_item_has_art():
    """교실 상품·동물(F40~F44·F54): 동물·가구는 room-art.js, 바닥·벽·러그는 room.css, 털색 COATS."""
    from src import shop

    art = _read(ROOM_ART)
    room_css = _read(CSS_DIR / "room.css")
    view = _read(JS_DIR / "room-view.js")
    pets, furniture = _table(art, "export const PETS"), _table(art, "export const FURNITURE")
    pet_of = dict(re.findall(r'(\w+): "(\w+)"', _table(view + "\n};", "export const PET_OF_ITEM")))
    for item in shop.catalog():
        if item.slot not in shop.ROOM_SLOTS and item.slot not in shop.PET_SLOTS:
            continue  # 애완동물은 4차(F54)부터 내 것이지만 그림은 그대로 room-art.js
        css_class = item.id.replace("_", "-")
        if item.slot in ("floor", "wall"):
            assert f":is(.room, .room-swatch).{css_class} {{" in room_css, item.id
        elif item.slot == "rug":
            assert f".{css_class} {{" in room_css, item.id
        elif item.id in pet_of:
            assert _has_key(pets, pet_of[item.id]), item.id
            coats = _coat_table(art, pet_of[item.id])
            for variant, _label in item.variants or (("default", ""),):
                assert _has_key(coats, variant), (item.id, variant)
        else:
            assert _has_key(furniture, item.id), item.id


def test_room_pixel_maps_keep_their_width():
    """room-art.js 의 그림(문자열 줄 목록)마다 줄 너비가 같다 (생성기에서 옮길 때 깨지지 않게)."""
    art = _read(ROOM_ART)
    pictures = re.findall(r'\[\s*((?:"[^"\n]+",?\s*){2,})\]', art)
    assert len(pictures) > 40
    for picture in pictures:
        widths = {len(row) for row in re.findall(r'"([^"]+)"', picture)}
        assert len(widths) == 1, picture[:80]


def test_room_slots_and_furniture_uses_match_server():
    """화면의 교실 칸은 서버 ROOM_SLOTS 와 같고, 사람이 쓰는 가구(USES)는 상품·그림이 있다."""
    from src import shop

    shop_room = _read(JS_DIR / "shop-room.js")
    line = next(row for row in shop_room.splitlines() if "export const ROOM_SLOTS" in row)
    assert set(re.findall(r'"(\w+)"', line)) == set(shop.ROOM_SLOTS)
    furniture_ids = {item.id for item in shop.catalog() if item.slot == "furniture"}
    furniture_art = _table(_read(ROOM_ART), "export const FURNITURE")
    wander = _read(JS_DIR / "wander.js")
    uses = re.findall(r"^  (\w+): \{ seats:", _table(wander, "const USES = {"), re.M)
    assert uses and set(uses) <= furniture_ids
    assert all(_has_key(furniture_art, use) for use in uses)
    assert "export function routeAll(from, to, geo)" in wander


def test_office_has_lounge_pets_and_decor_dialog(app):
    """교실(F40~F42): 꾸미기 단추·창, 쉼터 층과 동물 층, 매점 교실 칸으로 가는 길."""
    page = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    for piece in (
        'id="open-decor"',
        'id="lounge"',
        'class="people-layer pets" id="pets"',
        'id="decor-dialog"',
        'id="decor-list"',
        'href="/shop?tab=room"',
        "css/room.css",
    ):
        assert piece in page, piece
    shop_page = login(app.test_client(), "member").get("/shop").get_data(as_text=True)
    for piece in ('id="buy-room-select"', 'id="buy-coats"', 'id="buy-visit"'):
        assert piece in shop_page, piece
    office_js = _read(JS_DIR / "office.js")
    # 4차(F54): 동물은 보드 응답의 pets 로, 어항·케이지 속 햄스터는 쉼터가 함께 그린다
    for piece in (
        "lounge.render(withPetFurniture(data.decor, data.pets))",
        "pets.sync(data.pets)",
        "initDecor({",
    ):
        assert piece in office_js, piece


def test_room_motion_respects_reduced_motion():
    """움직임 줄이기: 가구·동물 프레임은 멈춘 한 장, 동물은 제자리에서 잔다."""
    room_css = _read(CSS_DIR / "room.css")
    reduced = room_css[room_css.rindex("@media (prefers-reduced-motion: reduce)") :]
    for piece in (".room-frame-a,", ".pet-art .pet-frame-a,", ".char-warming .char-frame-a,"):
        assert piece in reduced, piece
    assert ".pet-frame-b {\n    visibility: hidden;" in reduced
    pets_js = _read(JS_DIR / "pets.js")
    assert 'cage.mode = reduced() ? "sleep"' in pets_js
    assert "if (reduced()) {" in pets_js


def test_room_scripts_share_helpers_and_refill_buy_dialog_after_marking():
    """사람·동물 층은 walk.js 의 watchResize 하나로 다시 자리 잡고, 털색 단추는 room-view.js 하나로.
    교실 상품을 산 뒤에는 산 교실을 먼저 표시하고 확인 창을 다시 채운다(같은 교실에 또 사기 막기).
    """
    for name in ("pets.js", "wander.js"):
        code = _read(JS_DIR / name)
        assert "watchResize(layer," in code and "new ResizeObserver" not in code, name
    shop_room = _read(JS_DIR / "shop-room.js")
    assert "coatButton(" in shop_room and 'class: "coat-btn"' not in shop_room
    # 4차(F54): 동물이 교실 물건에서 빠져 꾸미기 창에는 털색 단추가 없다
    assert "coatButton(" not in _read(JS_DIR / "decor.js")
    shop_js = _read(JS_DIR / "shop.js")
    buy = shop_js[shop_js.index("async function buy()") :]
    buy = buy[: buy.index("\n}\n")]
    assert buy.index("markRoomBought(item, shop.data, result)") < buy.index("fillBuy(item);")
