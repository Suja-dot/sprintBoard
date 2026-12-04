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
        "fonts/Jua-Regular.woff2",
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
