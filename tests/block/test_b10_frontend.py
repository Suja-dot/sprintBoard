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
    assert "theme-office" in html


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
        "img/printer.svg",
        "css/report.css",
        "js/report.js",
        "img/trash.svg",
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


def test_office_has_printer(app):
    html = (
        login(app.test_client(), "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    )
    assert 'id="printer-template"' in html
    assert 'id="printer"' in html
    assert "img/printer.svg" in html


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
