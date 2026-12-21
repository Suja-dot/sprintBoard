"""B9 web 블록 시험: Flask test client 로 로그인 흐름·권한·CSRF·오류 응답을 본다."""

import io
import json
import logging
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src import report
from src.minutes import service as minutes_service
from src.sprints import dday_label
from tests.block.conftest import HEADERS, ids, login
from tests.conftest import PASSWORD, TODAY, give_coins, image_bytes


def test_pages_require_login(app):
    client = app.test_client()
    assert client.get("/").status_code == 302
    assert client.get("/api/lobby").status_code == 401
    assert client.get("/login").status_code == 200


def test_signup_logs_in(app):
    client = app.test_client()
    response = client.post(
        "/api/signup",
        headers=HEADERS,
        json={"login_id": "newbie", "password": PASSWORD, "name": "새내기"},
    )
    assert response.status_code == 201  # 이메일은 선택 (2026-12-10)
    me_now = client.get("/api/me").get_json()
    assert me_now["user"]["name"] == "새내기" and me_now["email"] is None


def test_signup_email_checked_when_given(app):
    client = app.test_client()
    signup = {"login_id": "mailer", "password": PASSWORD, "name": "메일"}
    bad = client.post("/api/signup", headers=HEADERS, json={**signup, "email": "not-mail"})
    assert bad.status_code == 400
    good = client.post("/api/signup", headers=HEADERS, json={**signup, "email": " A@Example.com "})
    assert good.status_code == 201
    assert client.get("/api/me").get_json()["email"] == "a@example.com"


def test_wrong_password_400(app):
    client = app.test_client()
    response = client.post(
        "/api/login", headers=HEADERS, json={"login_id": "member", "password": "nope-nope"}
    )
    assert response.status_code == 400
    assert "맞지 않" in response.get_json()["error"]


def test_csrf_header_required(app):
    client = app.test_client()
    response = client.post("/api/login", json={"login_id": "member", "password": PASSWORD})
    assert response.status_code == 403


def test_form_posts_rejected(app):
    client = login(app.test_client(), "member")
    response = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        data="title=x",
        content_type="text/plain",
    )
    assert response.status_code == 415


def test_unapproved_user_gets_403(app):
    client = login(app.test_client(), "outsider")
    board_url = f"/api/projects/{ids(app)['project']}/board"
    assert client.get(board_url).status_code == 403
    page = client.get(f"/p/{ids(app)['project']}")
    assert page.status_code == 302
    assert "denied" in page.headers["Location"]


def test_board_flow_through_api(app):
    client = login(app.test_client(), "member")
    created = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "웹으로 붙임", "priority": 1},
    ).get_json()["task"]
    assert created["requester"]["name"] == "참여"
    moved = client.post(
        f"/api/tasks/{created['id']}/move",
        headers=HEADERS,
        json={"to_status": "doing", "version": created["version"]},
    )
    assert moved.status_code == 200
    stale = client.post(
        f"/api/tasks/{created['id']}/move",
        headers=HEADERS,
        json={"to_status": "review", "version": created["version"]},
    )
    assert stale.status_code == 409
    board = client.get(f"/api/projects/{ids(app)['project']}/board").get_json()
    # 스프린트 끝은 TODAY 의 20일, D-day 는 앱이 보는 실제 오늘 기준 (날짜가 바뀌어도 맞게)
    today = app.extensions["sprintboard_settings"].today()
    assert board["sprint"]["dday"] == dday_label(TODAY.replace(day=20), today)
    member = next(m for m in board["members"] if m["name"] == "참여")
    assert member["working"] is True
    assert member["character"]["look"]["base"]
    assert board["llm_available"] is False


def test_done_without_result_400(app):
    client = login(app.test_client(), "member")
    task = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "결과 필요", "priority": 2},
    ).get_json()["task"]
    response = client.post(
        f"/api/tasks/{task['id']}/move",
        headers=HEADERS,
        json={"to_status": "done", "version": task["version"]},
    )
    assert response.status_code == 400


def test_minutes_upload_and_commit(app):
    client = login(app.test_client(), "member")
    sprint_id = ids(app)["sprint"]
    data = {
        "file": (io.BytesIO("- [ ] 파일에서 뽑힘\n".encode("cp949")), "m.txt"),
        "use_llm": "true",
    }
    parsed = client.post(
        f"/api/sprints/{sprint_id}/minutes/parse",
        headers=HEADERS,
        data=data,
        content_type="multipart/form-data",
    ).get_json()
    assert parsed["candidates"][0]["title"] == "파일에서 뽑힘"
    assert parsed["parser_used"] == "rule"
    committed = client.post(
        f"/api/sprints/{sprint_id}/minutes/commit",
        headers=HEADERS,
        json={
            "filename": parsed["filename"],
            "text": parsed["text"],
            "parser": "rule",
            "items": [{"title": "파일에서 뽑힘", "priority": 2}],
        },
    )
    assert committed.status_code == 201
    assert committed.get_json()["tasks"][0]["requester"]["name"] == "ALL"


def test_anonymous_memo_api_with_pin(app):
    client = login(app.test_client(), "member")
    project_id = ids(app)["project"]
    url = f"/api/projects/{project_id}/memos"
    assert client.post(url, headers=HEADERS, json={"text": "익명!"}).status_code == 400
    memo = client.post(url, headers=HEADERS, json={"text": "익명!", "pin": "4321"}).get_json()[
        "memo"
    ]
    owner = login(app.test_client(), "owner")
    memos = owner.get(f"/api/projects/{project_id}/board").get_json()["memos"]
    assert "author" not in memos[0]
    assert "참여" not in str(memos)
    wrong = client.delete(f"/api/memos/{memo['id']}", headers=HEADERS, json={"pin": "0000"})
    assert wrong.status_code == 403
    right = client.delete(f"/api/memos/{memo['id']}", headers=HEADERS, json={"pin": "4321"})
    assert right.status_code == 200


def test_manager_removes_memo_without_pin(app):
    member = login(app.test_client(), "member")
    memo = member.post(
        f"/api/projects/{ids(app)['project']}/memos",
        headers=HEADERS,
        json={"text": "떼어 주세요", "pin": "1111"},
    ).get_json()["memo"]
    owner = login(app.test_client(), "owner")
    assert owner.delete(f"/api/memos/{memo['id']}", headers=HEADERS).status_code == 200


def test_any_member_drags_memo_to_new_spot(app):
    owner = login(app.test_client(), "owner")
    project_id = ids(app)["project"]
    memo = owner.post(
        f"/api/projects/{project_id}/memos",
        headers=HEADERS,
        json={"text": "여기로", "pin": "2222", "x": 0, "y": 0},
    ).get_json()["memo"]
    member = login(app.test_client(), "member")
    moved = member.patch(f"/api/memos/{memo['id']}", headers=HEADERS, json={"x": 0.75, "y": 0.5})
    assert moved.status_code == 200
    assert (moved.get_json()["memo"]["x"], moved.get_json()["memo"]["y"]) == (0.75, 0.5)
    assert (
        member.patch(f"/api/memos/{memo['id']}", headers=HEADERS, json={"x": 2, "y": 0}).status_code
        == 400
    )
    outsider = login(app.test_client(), "outsider")
    assert (
        outsider.patch(
            f"/api/memos/{memo['id']}", headers=HEADERS, json={"x": 0.1, "y": 0.1}
        ).status_code
        == 403
    )
    # CSRF 머리말 없이는 옮기지 못한다
    assert member.patch(f"/api/memos/{memo['id']}", json={"x": 0.1, "y": 0.1}).status_code == 403


def test_account_page_holds_password_change_and_name_links_there(app):
    """비밀번호 바꾸기는 내 캐릭터가 아니라 내 정보(/account)에 있고, 위 막대의 내 이름을 누르면
    간다.
    """
    client = login(app.test_client(), "member")
    account = client.get("/account")
    assert account.status_code == 200
    html = account.get_data(as_text=True)
    assert 'id="password-form"' in html and ">member<" in html
    me_page = client.get("/me").get_data(as_text=True)
    assert 'id="password-form"' not in me_page
    assert 'class="btn btn-ghost name-link" href="/account"' in me_page  # 내 캐릭터처럼 밑줄 링크
    assert app.test_client().get("/account").status_code == 302


def test_anyone_creates_room_and_owner_deletes_it(app):
    outsider = login(app.test_client(), "outsider")
    created = outsider.post("/api/projects", headers=HEADERS, json={"name": "바깥 교실"})
    assert created.status_code == 201
    room_id = created.get_json()["project"]["id"]
    assert outsider.get(f"/p/{room_id}").status_code == 200
    assert outsider.get(f"/p/{room_id}/manage").status_code == 200
    member = login(app.test_client(), "member")
    denied = member.delete(
        f"/api/projects/{room_id}", headers=HEADERS, json={"confirm_name": "바깥 교실"}
    )
    assert denied.status_code == 403
    mismatch = outsider.delete(
        f"/api/projects/{room_id}", headers=HEADERS, json={"confirm_name": "x"}
    )
    assert mismatch.status_code == 400
    gone = outsider.delete(
        f"/api/projects/{room_id}", headers=HEADERS, json={"confirm_name": "바깥 교실"}
    )
    assert gone.status_code == 200
    assert outsider.get(f"/p/{room_id}").status_code == 404


def test_admin_deletes_any_room(app):
    admin = login(app.test_client(), "admin")
    response = admin.delete(
        f"/api/projects/{ids(app)['project']}", headers=HEADERS, json={"confirm_name": "우리방"}
    )
    assert response.status_code == 200
    assert admin.get("/api/lobby").get_json()["rooms"] == []


def test_outside_admin_board_is_read_only(app):
    admin = login(app.test_client(), "admin")
    board = admin.get(f"/api/projects/{ids(app)['project']}/board").get_json()
    assert board["me"]["participant"] is False
    response = admin.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "관리자가 몰래", "priority": 2},
    )
    assert response.status_code == 403
    # 관리자도 초대 코드로 참여해야 할 일을 붙인다 (관리자는 코드를 만들 수 있다)
    code = admin.post(
        f"/api/projects/{ids(app)['project']}/invite", headers=HEADERS, json={}
    ).get_json()["code"]
    joined = admin.post("/api/join", headers=HEADERS, json={"code": code})
    assert joined.get_json() == {"project_id": ids(app)["project"]}
    board = admin.get(f"/api/projects/{ids(app)['project']}/board").get_json()
    assert board["me"]["participant"] is True


def test_minutes_ai_with_personal_key_falls_back_politely(app, monkeypatch):
    from src.minutes import service

    used = {}

    class FakeMessages:
        def create(self, **kwargs):
            raise service.ParseError("가짜 응답")

    class FakeClient:
        messages = FakeMessages()

    def fake_client(api_key):
        used["key"] = api_key
        return FakeClient()

    monkeypatch.setattr(service, "make_client", fake_client)
    client = login(app.test_client(), "member")
    url = f"/api/sprints/{ids(app)['sprint']}/minutes/parse"
    no_key = client.post(
        url, headers=HEADERS, json={"text": "- [ ] 일", "use_llm": True}
    ).get_json()
    assert "key" not in used  # 내 키도 서버 키도 없으면 AI 를 부르지 않는다
    assert "AI 키가 없어요" in no_key["fallback_reason"]
    saved = client.put("/api/me/ai-key", headers=HEADERS, json={"key": " sk-ant-test-1234 "})
    assert saved.get_json() == {
        "registered": True,
        "hint": "1234",
        "broken": False,
        "server_key": False,
    }
    # 요청에 키를 실어 보내도 쓰지 않는다: 내 정보에 등록한 키만 쓴다
    parsed = client.post(
        url,
        headers=HEADERS,
        json={"text": "- [ ] 규칙으로도 뽑힘", "use_llm": True, "api_key": "sk-ant-other"},
    ).get_json()
    assert used["key"] == "sk-ant-test-1234"
    assert parsed["parser_used"] == "rule"
    assert "규칙으로 대신" in parsed["fallback_reason"]


def test_avatar_permissions(app):
    member = login(app.test_client(), "member")
    upload = member.post(
        "/api/me/character/image",
        headers=HEADERS,
        data={"image": (io.BytesIO(image_bytes()), "me.png")},
        content_type="multipart/form-data",
    )
    assert upload.status_code == 200
    url = f"/avatars/{ids(app)['member']}.png"
    assert member.get(url).status_code == 200
    assert login(app.test_client(), "owner").get(url).status_code == 200
    assert login(app.test_client(), "outsider").get(url).status_code == 403


def test_upload_too_large_413(app):
    member = login(app.test_client(), "member")
    big = io.BytesIO(b"0" * (4 * 1024 * 1024))
    response = member.post(
        "/api/me/character/image",
        headers=HEADERS,
        data={"image": (big, "big.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 413


def test_admin_api_and_pages(app):
    admin = login(app.test_client(), "admin")
    users = admin.get("/api/admin/users").get_json()["users"]
    owner_id = next(user["id"] for user in users if user["login_id"] == "owner")
    created = admin.post(
        "/api/admin/projects",
        headers=HEADERS,
        json={"name": "교실방", "owner_ids": [owner_id]},
    )
    assert created.status_code == 201
    assert admin.get("/admin").status_code == 200
    member = login(app.test_client(), "member")
    assert member.get("/admin").status_code == 403
    assert member.get("/api/admin/users").status_code == 403


def test_security_headers_and_cookie_flags(app):
    client = app.test_client()
    response = client.post(
        "/api/login", headers=HEADERS, json={"login_id": "member", "password": PASSWORD}
    )
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie
    page = client.get("/")
    assert "script-src 'self'" in page.headers["Content-Security-Policy"]
    # 보고서를 교실의 복사기 창(같은 사이트 iframe)에 띄우므로 같은 사이트만 넣을 수 있다
    assert page.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert "frame-ancestors 'self'" in page.headers["Content-Security-Policy"]


def test_owner_creates_next_sprint_via_api(app):
    owner = login(app.test_client(), "owner")
    response = owner.post(
        f"/api/projects/{ids(app)['project']}/sprints",
        headers=HEADERS,
        json={"end_date": "2026-12-31", "carry_over": True},
    )
    assert response.status_code == 201
    assert response.get_json()["sprint"]["start_date"] == "2026-12-21"
    member = login(app.test_client(), "member")
    denied = member.post(
        f"/api/projects/{ids(app)['project']}/sprints",
        headers=HEADERS,
        json={"end_date": "2027-01-31"},
    )
    assert denied.status_code == 403


def _other_room_task(app):
    """member 가 자기 방에 만든 할 일 하나와 메모 하나."""
    client = login(app.test_client(), "member")
    task = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "남의 방 일", "priority": 2},
    ).get_json()["task"]
    memo = client.post(
        f"/api/projects/{ids(app)['project']}/memos",
        headers=HEADERS,
        json={"text": "남의 방 메모", "pin": "1234"},
    ).get_json()["memo"]
    return task, memo


def test_outsider_blocked_on_every_task_route(app):
    task, memo = _other_room_task(app)
    outsider = login(app.test_client(), "outsider")
    body = {"to_status": "doing", "version": task["version"]}
    attempts = [
        outsider.post(f"/api/tasks/{task['id']}/move", headers=HEADERS, json=body),
        outsider.post(
            f"/api/tasks/{task['id']}/discard", headers=HEADERS, json={"version": task["version"]}
        ),
        outsider.post(f"/api/tasks/{task['id']}/restore", headers=HEADERS, json={}),
        outsider.patch(
            f"/api/tasks/{task['id']}",
            headers=HEADERS,
            json={"title": "x", "version": task["version"]},
        ),
        outsider.get(f"/api/tasks/{task['id']}/history"),
        outsider.get(f"/api/sprints/{ids(app)['sprint']}/trash"),
        outsider.delete(f"/api/memos/{memo['id']}", headers=HEADERS),
        outsider.post(
            f"/api/sprints/{ids(app)['sprint']}/minutes/parse",
            headers=HEADERS,
            json={"text": "- [ ] 몰래"},
        ),
        outsider.get(f"/api/projects/{ids(app)['project']}/board/version"),
    ]
    assert [response.status_code for response in attempts] == [403] * len(attempts)


def test_empty_trash_route_only_for_managers(app):
    sprint_id = ids(app)["sprint"]
    member = login(app.test_client(), "member")
    created = member.post(
        f"/api/sprints/{sprint_id}/tasks", headers=HEADERS, json={"title": "버릴 일", "priority": 2}
    ).get_json()["task"]
    member.post(
        f"/api/tasks/{created['id']}/discard", headers=HEADERS, json={"version": created["version"]}
    )
    assert (
        member.post(f"/api/sprints/{sprint_id}/trash/empty", headers=HEADERS, json={}).status_code
        == 403
    )
    owner = login(app.test_client(), "owner")
    emptied = owner.post(f"/api/sprints/{sprint_id}/trash/empty", headers=HEADERS, json={})
    assert emptied.status_code == 200
    assert emptied.get_json() == {"emptied": 1}
    assert member.get(f"/api/sprints/{sprint_id}/trash").get_json()["tasks"] == []


def test_sprint_of_other_room_rejected(app):
    admin = login(app.test_client(), "admin")
    users = admin.get("/api/admin/users").get_json()["users"]
    owner_id = next(user["id"] for user in users if user["login_id"] == "owner")
    other = admin.post(
        "/api/admin/projects",
        headers=HEADERS,
        json={"name": "옆방", "owner_ids": [owner_id]},
    ).get_json()["project"]
    response = admin.get(f"/api/projects/{other['id']}/board?sprint={ids(app)['sprint']}")
    assert response.status_code == 400


def test_non_finite_position_rejected(app):
    client = login(app.test_client(), "member")
    task = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "위치", "priority": 2},
    ).get_json()["task"]
    raw = f'{{"to_status": "todo", "position": 1e400, "version": {task["version"]}}}'
    response = client.post(
        f"/api/tasks/{task['id']}/move", headers=HEADERS, data=raw, content_type="application/json"
    )
    assert response.status_code == 400
    board = client.get(f"/api/projects/{ids(app)['project']}/board")
    assert "Infinity" not in board.get_data(as_text=True)


def test_admin_password_reset_ends_old_sessions(app):
    member = login(app.test_client(), "member")
    assert member.get("/api/me").status_code == 200
    admin = login(app.test_client(), "admin")
    users = admin.get("/api/admin/users").get_json()["users"]
    member_id = next(user["id"] for user in users if user["login_id"] == "member")
    admin.patch(
        f"/api/admin/users/{member_id}", headers=HEADERS, json={"new_password": "reset-pass-9"}
    )
    assert member.get("/api/me").status_code == 401


def test_own_password_change_keeps_current_session(app):
    member = login(app.test_client(), "member")
    response = member.put(
        "/api/me/password", headers=HEADERS, json={"old": PASSWORD, "new": "changed-pass-1"}
    )
    assert response.status_code == 200
    assert member.get("/api/me").status_code == 200


def test_remove_photo(app):
    member = login(app.test_client(), "member")
    member.post(
        "/api/me/character/image",
        headers=HEADERS,
        data={"image": (io.BytesIO(image_bytes()), "me.png")},
        content_type="multipart/form-data",
    )
    removed = member.delete("/api/me/character/image", headers=HEADERS)
    assert removed.get_json()["character"]["has_photo"] is False
    assert member.get(f"/avatars/{ids(app)['member']}.png").status_code == 403


def test_hsts_only_when_cookie_secure(app, secure_app):
    assert "Strict-Transport-Security" not in app.test_client().get("/login").headers
    assert "max-age" in secure_app.test_client().get("/login").headers["Strict-Transport-Security"]


def test_report_page_for_member_only(app):
    url = f"/p/{ids(app)['project']}/sprints/{ids(app)['sprint']}/report"
    member = login(app.test_client(), "member")
    member.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "보고서에 나올 일", "priority": 2},
    )
    html = member.get(url).get_data(as_text=True)
    assert "스프린트 1 정리" in html
    assert "보고서에 나올 일" in html
    # 날짜는 종이 오른쪽 위·왼쪽 아래에 날짜만
    assert "첫 스프린트라 비교 없음" not in html and "뽑은 날" not in html
    today = app.extensions["sprintboard_settings"].today().isoformat()
    assert html.count('<time class="sheet-stamp') == 2 and f">{today}</time>" in html
    actions = html[html.index('class="report-actions"') : html.index('<article class="sheet"')]
    assert (
        'id="print-report"' in actions
        and 'id="save-report"' in actions
        and 'class="report-tools"' in actions
    )
    assert "인쇄 · PDF 저장" not in html
    assert "AI 총평 넣기" not in html  # 키가 없으면 단추를 보이지 않는다
    assert login(app.test_client(), "outsider").get(url).status_code == 403


def test_report_ai_without_key_shows_reason(app):
    url = f"/p/{ids(app)['project']}/sprints/{ids(app)['sprint']}/report?ai=1"
    html = login(app.test_client(), "member").get(url).get_data(as_text=True)
    assert "AI 키가 없어요" in html


def test_report_sprint_must_belong_to_room(app):
    response = login(app.test_client(), "member").get(f"/p/999/sprints/{ids(app)['sprint']}/report")
    assert response.status_code == 404


class _SummaryClient:
    """보고서 AI 총평용 가짜 Anthropic client (구조화 출력 한 번)."""

    def __init__(self, payload: dict) -> None:
        block = SimpleNamespace(type="text", text=json.dumps(payload, ensure_ascii=False))
        response = SimpleNamespace(stop_reason="end_turn", content=[block])
        self.messages = SimpleNamespace(create=lambda **_kwargs: response)


def _report_url(app, query=""):
    return f"/p/{ids(app)['project']}/sprints/{ids(app)['sprint']}/report{query}"


def test_report_ai_summary_rendered(app, monkeypatch):
    app.extensions["sprintboard_settings"] = replace(
        app.extensions["sprintboard_settings"], anthropic_api_key="test-key"
    )
    summary = {
        "headline": "결제 흐름을 새로 만들었어요",
        "highlights": ["핵심 하나"],
        "categories": [],
    }
    monkeypatch.setattr(minutes_service, "make_client", lambda _key: _SummaryClient(summary))
    client = login(app.test_client(), "member")
    assert "AI 총평 넣기" in client.get(_report_url(app)).get_data(as_text=True)
    html = client.get(_report_url(app, "?ai=1"), headers={"Sec-Fetch-Site": "same-origin"})
    text = html.get_data(as_text=True)
    assert "결제 흐름을 새로 만들었어요" in text
    assert "핵심 하나" in text


def test_report_ai_ignored_from_other_site(app, monkeypatch):
    app.extensions["sprintboard_settings"] = replace(
        app.extensions["sprintboard_settings"], anthropic_api_key="test-key"
    )
    monkeypatch.setattr(
        minutes_service,
        "make_client",
        lambda _key: pytest.fail("다른 사이트에서 온 이동으로 LLM 을 부르면 안 됨"),
    )
    client = login(app.test_client(), "member")
    response = client.get(_report_url(app, "?ai=1"), headers={"Sec-Fetch-Site": "cross-site"})
    assert response.status_code == 200


def test_report_shows_more_counts(app):
    client = login(app.test_client(), "member")
    for index in range(report.GROUP_LIMIT + 2):
        task = client.post(
            f"/api/sprints/{ids(app)['sprint']}/tasks",
            headers=HEADERS,
            json={"title": f"기능 추가 {index}", "priority": 2},
        ).get_json()["task"]
        client.post(
            f"/api/tasks/{task['id']}/move",
            headers=HEADERS,
            json={"to_status": "done", "result": "끝", "version": task["version"]},
        )
    text = client.get(_report_url(app)).get_data(as_text=True)
    assert "외 2건" in text
    assert "함께한 사람" in text  # 마지막 구역까지 그려진다(잘리지 않음)


def test_lobby_includes_my_character_for_the_hallway(app):
    """복도에 서 있을 내 캐릭터와 이름이 로비 응답에 함께 온다."""
    client = login(app.test_client(), "member")
    body = client.get("/api/lobby").get_json()
    assert body["me"]["name"]
    assert "colors" in body["me"]["character"]["look"]


def test_lobby_api_shows_only_my_rooms_but_admin_sees_all(app):
    outsider = login(app.test_client(), "outsider")
    made = outsider.post("/api/projects", headers=HEADERS, json={"name": "바깥방"}).get_json()
    member_rooms = login(app.test_client(), "member").get("/api/lobby").get_json()["rooms"]
    assert [room["id"] for room in member_rooms] == [ids(app)["project"]]
    assert "바깥방" not in json.dumps(member_rooms, ensure_ascii=False)
    assert [room["name"] for room in outsider.get("/api/lobby").get_json()["rooms"]] == ["바깥방"]
    admin = login(app.test_client(), "admin")
    admin_rooms = admin.get("/api/lobby").get_json()["rooms"]
    assert {room["id"] for room in admin_rooms} == {ids(app)["project"], made["project"]["id"]}
    # 관리 화면의 교실 목록은 참여 여부와 상관없이 이름 순
    listed = admin.get("/api/admin/projects").get_json()["projects"]
    assert [project["name"] for project in listed] == ["바깥방", "우리방"]


def test_invite_routes_only_for_owner_and_admin(app):
    url = f"/api/projects/{ids(app)['project']}/invite"
    owner = login(app.test_client(), "owner")
    member = login(app.test_client(), "member")
    assert owner.get(url).get_json() == {"code": None}
    assert owner.post(url, json={}).status_code == 403  # CSRF 머리말 없음
    made = owner.post(url, headers=HEADERS, json={})
    assert made.status_code == 201
    code = made.get_json()["code"]
    assert owner.get(url).get_json() == {"code": code}
    assert login(app.test_client(), "admin").get(url).get_json() == {"code": code}
    for method in ("get", "post", "delete"):
        assert getattr(member, method)(url, headers=HEADERS, json={}).status_code == 403
    assert owner.delete(url, headers=HEADERS, json={}).get_json() == {"code": None}
    assert owner.get(url).get_json() == {"code": None}


def test_join_by_code_route(app):
    owner = login(app.test_client(), "owner")
    code = owner.post(
        f"/api/projects/{ids(app)['project']}/invite", headers=HEADERS, json={}
    ).get_json()["code"]
    guest = app.test_client().post("/api/join", headers=HEADERS, json={"code": code})
    assert guest.status_code == 401
    outsider = login(app.test_client(), "outsider")
    assert outsider.post("/api/join", json={"code": code}).status_code == 403  # CSRF
    wrong = outsider.post("/api/join", headers=HEADERS, json={"code": "AAAA-BBBB"})
    assert wrong.status_code == 400 and wrong.get_json()["error"] == "초대 코드가 맞지 않아요"
    assert outsider.post("/api/join", headers=HEADERS, json={}).status_code == 400
    joined = outsider.post("/api/join", headers=HEADERS, json={"code": code.lower()})
    assert joined.get_json() == {"project_id": ids(app)["project"]}
    assert outsider.get(f"/api/projects/{ids(app)['project']}/board").status_code == 200
    lobby = outsider.get("/api/lobby").get_json()["rooms"]
    assert [room["id"] for room in lobby] == [ids(app)["project"]]


def test_join_route_locks_after_five_wrong_codes(app):
    outsider = login(app.test_client(), "outsider")
    statuses = [
        outsider.post("/api/join", headers=HEADERS, json={"code": "AAAA-BBBB"}).status_code
        for _ in range(6)
    ]
    assert statuses == [400, 400, 400, 400, 403, 403]
    locked = outsider.post("/api/join", headers=HEADERS, json={"code": "AAAA-BBBB"}).get_json()
    assert "분 뒤에 다시" in locked["error"]


def test_old_request_and_approve_routes_are_gone(app):
    project_id = ids(app)["project"]
    owner = login(app.test_client(), "owner")
    outsider = login(app.test_client(), "outsider")
    old_join = outsider.post(f"/api/projects/{project_id}/join", headers=HEADERS, json={})
    assert old_join.status_code in (404, 405)
    decide = owner.post(
        f"/api/projects/{project_id}/members",
        headers=HEADERS,
        json={"user_id": ids(app)["member"], "decision": "approve"},
    )
    assert decide.status_code in (404, 405)


def test_owner_removes_member_via_route(app):
    project_id = ids(app)["project"]
    url = f"/api/projects/{project_id}/members/{ids(app)['member']}/remove"
    member = login(app.test_client(), "member")
    assert member.post(url, headers=HEADERS, json={}).status_code == 403
    owner = login(app.test_client(), "owner")
    assert owner.post(url, json={}).status_code == 403  # CSRF
    assert owner.post(url, headers=HEADERS, json={}).status_code == 200
    assert member.get(f"/api/projects/{project_id}/board").status_code == 403
    assert member.get("/api/lobby").get_json()["rooms"] == []


def test_account_name_change_refreshes_room_boards(app):
    """내 정보에서 이름을 바꾸면 함께하는 교실 보드가 새로 받아 새 이름을 보여 준다."""
    member = login(app.test_client(), "member")
    project_id = ids(app)["project"]
    version_url = f"/api/projects/{project_id}/board/version"
    before = member.get(version_url).get_json()["version"]
    response = member.put("/api/me/name", headers=HEADERS, json={"name": "새이름"})
    assert response.status_code == 200 and response.get_json()["user"]["name"] == "새이름"
    assert member.get(version_url).get_json()["version"] > before
    members = member.get(f"/api/projects/{project_id}/board").get_json()["members"]
    assert "새이름" in [person["name"] for person in members]
    assert 'value="새이름"' in member.get("/account").get_data(as_text=True)
    assert member.put("/api/me/name", headers=HEADERS, json={"name": " "}).status_code == 400
    assert member.put("/api/me/name", json={"name": "몰래"}).status_code == 403  # CSRF 머리말 없음
    assert (
        app.test_client().put("/api/me/name", headers=HEADERS, json={"name": "누구"}).status_code
        == 401
    )


def test_minutes_accepts_video_call_subtitles(app):
    """음성 녹음 대신 화상회의 자막 파일(.vtt)을 올리면 말한 줄만 회의록으로 쓰고, 창에 녹음 안내가
    있다.
    """
    client = login(app.test_client(), "member")
    vtt = "WEBVTT\n\n1\n00:00:01.000 --> 00:00:03.000\n<v 민지>- [ ] 자막에서 뽑힘\n"
    parsed = client.post(
        f"/api/sprints/{ids(app)['sprint']}/minutes/parse",
        headers=HEADERS,
        data={"file": (io.BytesIO(vtt.encode("utf-8")), "zoom.vtt"), "use_llm": "false"},
        content_type="multipart/form-data",
    ).get_json()
    assert "-->" not in parsed["text"] and "WEBVTT" not in parsed["text"]
    page = client.get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    assert 'accept=".txt,.md,.vtt,.srt' in page
    assert (
        "클로바노트" not in page
        and "회의에서 나온 할 일 등록하기" in page
        and ">AI로 할 일 뽑기</button>" in page
    )


# --- 1단계 (2026-12-10): 비밀번호 찾기·가입 뒤 꾸미기·초대 링크·쪽지·공지 ----------
def _mail_app(tmp_path, monkeypatch):
    """메일 설정이 있는 앱. 메일은 실제로 보내지 않고 sent 에 모은다(백그라운드 대신 바로 실행)."""
    from src import mailer
    from src.app import create_app
    from src.config import SmtpSettings
    from src.routes import account_api
    from tests.conftest import make_settings

    smtp = SmtpSettings("smtp.example.com", 587, "bot", "pw", "bot@example.com")
    settings = replace(make_settings(tmp_path), smtp=smtp, public_url="https://school.example")
    sent = []
    monkeypatch.setattr(mailer, "RESET_BY_MAIL_OPEN", True)
    monkeypatch.setattr(account_api, "run_in_background", lambda task: task())
    monkeypatch.setattr(mailer, "send", lambda _settings, message: sent.append(message))
    application = create_app(settings)
    client = application.test_client()
    client.post(
        "/api/signup",
        headers=HEADERS,
        json={"login_id": "kimkim", "password": PASSWORD, "name": "김", "email": "kim@example.com"},
    )
    client.post("/api/logout", headers=HEADERS)
    return client, sent


def test_forgot_gives_same_answer_and_mails_link(tmp_path, monkeypatch):
    client, sent = _mail_app(tmp_path, monkeypatch)
    known = client.post("/api/password/forgot", headers=HEADERS, json={"email": "KIM@example.com"})
    unknown = client.post("/api/password/forgot", headers=HEADERS, json={"email": "no@example.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.get_json() == unknown.get_json() == {"ok": True, "mail": True}
    assert len(sent) == 1
    body = sent[0].get_content()
    assert "https://school.example/reset?token=" in body
    token = body.split("token=")[1].split()[0]
    assert client.post("/api/password/forgot", json={"email": "kim@example.com"}).status_code == 403
    reset = client.post(
        "/api/password/reset", headers=HEADERS, json={"token": token, "password": "brand-new-pw"}
    )
    assert reset.status_code == 200
    login_again = client.post(
        "/api/login", headers=HEADERS, json={"login_id": "kimkim", "password": "brand-new-pw"}
    )
    assert login_again.status_code == 200
    again = client.post(
        "/api/password/reset", headers=HEADERS, json={"token": token, "password": "other-pw-123"}
    )
    assert again.status_code == 400


def test_reset_by_mail_closed_by_default(app):
    """2026-12-10 사용자 결정: 메일로 비밀번호 찾기는 임시로 닫혀 있다."""
    client = app.test_client()
    assert "비밀번호를 잊었어요" not in client.get("/login").get_data(as_text=True)
    assert client.get("/forgot").status_code == 404
    assert client.get("/reset?token=x").status_code == 404
    forgot = client.post("/api/password/forgot", headers=HEADERS, json={"email": "a@b.co"})
    reset = client.post(
        "/api/password/reset", headers=HEADERS, json={"token": "x", "password": "brand-new-pw"}
    )
    assert forgot.status_code == reset.status_code == 404
    assert "관리자에게" in forgot.get_json()["error"]


def test_forgot_without_mail_settings_says_ask_admin(app, monkeypatch):
    from src import mailer

    monkeypatch.setattr(mailer, "RESET_BY_MAIL_OPEN", True)
    client = app.test_client()
    response = client.post("/api/password/forgot", headers=HEADERS, json={"email": "a@b.co"})
    assert response.get_json() == {"ok": True, "mail": False}
    page = client.get("/forgot").get_data(as_text=True)
    assert "관리자에게" in page and "forgot-form" not in page
    assert client.get("/reset?token=x").status_code == 200
    logged_in = login(app.test_client(), "member")  # 다른 기기에서 로그인된 채 메일 링크를 열어도
    assert "reset-form" in logged_in.get("/reset?token=x").get_data(as_text=True)
    assert "비밀번호를 잊었어요" in client.get("/login").get_data(as_text=True)


def test_my_email_in_me_and_change(app):
    client = login(app.test_client(), "member")
    assert client.get("/api/me").get_json()["email"] == "member@example.com"
    wrong = client.put(
        "/api/me/email", headers=HEADERS, json={"password": "nope-nope", "email": "m2@example.com"}
    )
    assert wrong.status_code == 400
    changed = client.put(
        "/api/me/email", headers=HEADERS, json={"password": PASSWORD, "email": "M2@example.com"}
    )
    assert changed.get_json() == {"email": "m2@example.com"}
    blank = {"password": PASSWORD, "email": " "}
    cleared = client.put("/api/me/email", headers=HEADERS, json=blank)
    assert cleared.get_json() == {"email": None}


def _invite_code(app):
    owner = login(app.test_client(), "owner")
    url = f"/api/projects/{ids(app)['project']}/invite"
    return owner.post(url, headers=HEADERS, json={}).get_json()["code"]


def test_join_link_asks_login_then_confirms(app):
    code = _invite_code(app)
    guest = app.test_client()
    response = guest.get(f"/join/{code}")
    assert response.status_code == 302
    assert response.headers["Location"].endswith(f"/login?next=/join/{code}")
    login_page = guest.get(f"/login?next=/join/{code}").get_data(as_text=True)
    assert f'data-next="/join/{code}"' in login_page
    outsider = login(guest, "outsider")
    page = outsider.get(f"/join/{code}").get_data(as_text=True)
    assert "우리방" in page and 'id="join-accept"' in page
    lobby = outsider.get("/api/lobby").get_json()
    assert all(room["id"] != ids(app)["project"] for room in lobby["rooms"])


def test_join_link_wrong_code_shows_problem(app):
    page = login(app.test_client(), "outsider").get("/join/ZZZZZZZZ").get_data(as_text=True)
    assert 'id="join-problem"' in page and "우리방" not in page


@pytest.mark.parametrize("bad", ["//evil.example", "/\\evil.example", "https://evil.example"])
def test_next_ignores_outside_addresses(app, bad):
    page = app.test_client().get("/login", query_string={"next": bad}).get_data(as_text=True)
    assert "data-next" not in page
    client = login(app.test_client(), "member")
    response = client.get("/login", query_string={"next": bad})
    assert response.headers["Location"] == "/"


def test_logged_in_login_goes_to_safe_next(app):
    client = login(app.test_client(), "member")
    assert client.get("/login?next=/shop").headers["Location"] == "/shop"


def test_welcome_note_after_signup(app):
    client = login(app.test_client(), "member")
    page = client.get("/me?welcome=1&next=/join/ABCD").get_data(as_text=True)
    assert 'id="welcome-note"' in page and 'href="/join/ABCD"' in page
    assert 'id="welcome-note"' not in client.get("/me").get_data(as_text=True)
    evil = client.get("/me?welcome=1&next=//evil.example").get_data(as_text=True)
    assert "evil.example" not in evil


def test_notes_api(app):
    owner = login(app.test_client(), "owner")
    member = login(app.test_client(), "member")
    outsider = login(app.test_client(), "outsider")
    sent = owner.post(
        "/api/notes", headers=HEADERS, json={"to": ids(app)["member"], "body": "안녕"}
    )
    assert sent.status_code == 201
    note_id = sent.get_json()["note"]["id"]
    assert member.get("/api/notes/unread").get_json() == {"unread": 1, "notices": False}
    inbox = member.get("/api/notes?box=inbox").get_json()["notes"]
    assert [n["body"] for n in inbox] == ["안녕"]
    assert member.post(f"/api/notes/{note_id}/read", headers=HEADERS).get_json()["note"]["read"]
    assert outsider.post(f"/api/notes/{note_id}/read", headers=HEADERS).status_code == 404
    blocked = outsider.post(
        "/api/notes", headers=HEADERS, json={"to": ids(app)["member"], "body": "누구"}
    )
    assert blocked.status_code == 403
    assert member.get("/api/notes?box=nope").status_code == 400
    assert member.get("/api/notes?before=abc").status_code == 400
    for odd in ("²", "9" * 30):  # 아스키 숫자가 아니거나 SQLite 정수보다 크면 500 대신 400
        assert member.get(f"/api/notes?before={odd}").status_code == 400
    assert [r["name"] for r in member.get("/api/notes/recipients").get_json()["recipients"]] == [
        "담당"
    ]
    assert member.delete(f"/api/notes/{note_id}").status_code == 403  # CSRF 헤더 없음
    assert member.delete(f"/api/notes/{note_id}", headers=HEADERS).status_code == 200
    assert member.get("/api/notes?box=inbox").get_json()["notes"] == []


def test_notices_api(app):
    admin = login(app.test_client(), "admin")
    member = login(app.test_client(), "member")
    denied = member.post("/api/admin/notices", headers=HEADERS, json={"title": "a", "body": "b"})
    assert denied.status_code == 403
    made = admin.post(
        "/api/admin/notices", headers=HEADERS, json={"title": "업데이트", "body": "쪽지 생김"}
    )
    assert made.status_code == 201
    notice_id = made.get_json()["notice"]["id"]
    assert member.get("/api/notes/unread").get_json()["notices"] is True
    assert [n["title"] for n in member.get("/api/notices").get_json()["notices"]] == ["업데이트"]
    assert member.get("/api/notes/unread").get_json()["notices"] is False
    edited = admin.patch(
        f"/api/admin/notices/{notice_id}", headers=HEADERS, json={"title": "고침", "body": "본문"}
    )
    assert edited.get_json()["notice"]["title"] == "고침"
    assert admin.delete(f"/api/admin/notices/{notice_id}", headers=HEADERS).status_code == 200
    assert member.get("/api/notices").get_json()["notices"] == []


def test_join_link_for_member_goes_straight_in(app):
    code = _invite_code(app)
    response = login(app.test_client(), "member").get(f"/join/{code}")
    assert response.status_code == 302
    assert response.headers["Location"].endswith(f"/p/{ids(app)['project']}")


# --- 2단계 (2026-12-10): 매점·바탕·옷장·책상 -----------------------------------------------
def _give_coins(app, user_id, amount):
    from src.db import connect

    conn = connect(app.extensions["sprintboard_settings"].db_path)
    give_coins(conn, user_id, amount)
    conn.close()


def _full_price_hat(app):
    from src import shop

    today = app.extensions["sprintboard_settings"].today()
    sales = shop.daily_sales(today)
    return next(
        entry for entry in shop.on_shelf(today) if entry.slot == "hat" and entry.id not in sales
    )


def test_shop_shelf_and_buy_then_wear(app):
    client = login(app.test_client(), "member")
    assert app.test_client().get("/api/shop").status_code == 401
    hat = _full_price_hat(app)
    _give_coins(app, ids(app)["member"], hat.price)
    shelf = client.get("/api/shop").get_json()
    assert shelf["coins"] == hat.price and any(view["id"] == hat.id for view in shelf["items"])
    assert client.post("/api/shop/buy", json={"item_id": hat.id}).status_code == 403  # CSRF
    bought = client.post("/api/shop/buy", headers=HEADERS, json={"item_id": hat.id})
    assert bought.get_json() == {"coins": 0, "item_id": hat.id, "paid": hat.price}
    again = client.post("/api/shop/buy", headers=HEADERS, json={"item_id": hat.id})
    assert again.status_code == 409
    missing = client.post("/api/shop/buy", headers=HEADERS, json={"item_id": "cape"})
    assert missing.status_code == 404
    me_now = client.get("/api/me").get_json()
    assert me_now["owned"] == [hat.id] and me_now["look_catalog"]["quick"]
    look = {**me_now["character"]["look"], "hat": hat.id}
    worn = client.put("/api/me/character", headers=HEADERS, json={"look": look})
    assert worn.get_json()["character"]["look"]["hat"] == hat.id
    board = client.get(f"/api/projects/{ids(app)['project']}/board").get_json()
    mine = next(member for member in board["members"] if member["id"] == ids(app)["member"])
    assert mine["character"]["look"]["hat"] == hat.id and mine["character"]["desk"]


def test_wear_or_place_unowned_is_400(app):
    client = login(app.test_client(), "member")
    look = client.get("/api/me").get_json()["character"]["look"]
    assert (
        client.put(
            "/api/me/character", headers=HEADERS, json={"look": {**look, "outfit": "hoodie"}}
        ).status_code
        == 400
    )
    assert (
        client.put(
            "/api/me/desk", headers=HEADERS, json={"desk": {"monitor": "monitor_two"}}
        ).status_code
        == 400
    )
    placed = client.put("/api/me/desk", headers=HEADERS, json={"desk": {"color": "wood"}})
    assert placed.get_json()["desk"]["color"] == "wood"


def test_not_enough_coins_is_400(app):
    client = login(app.test_client(), "member")
    hat = _full_price_hat(app)
    poor = client.post("/api/shop/buy", headers=HEADERS, json={"item_id": hat.id})
    assert poor.status_code == 400 and "더 필요해요" in poor.get_json()["error"]


# --- 3단계 (2026-12-10): 교실 상품·교실 꾸미기 창 ---------------------------------------------
def _room_buy(client, project_id, item_id="sofa", variant=None):
    body = {"item_id": item_id, "project_id": project_id}
    if variant is not None:
        body["variant"] = variant
    return client.post("/api/shop/buy", headers=HEADERS, json=body)


def test_buy_room_item_for_a_classroom(app):
    project_id = ids(app)["project"]
    member = login(app.test_client(), "member")
    _give_coins(app, ids(app)["member"], 500)
    shelf = member.get("/api/shop").get_json()
    assert shelf["rooms"] == [{"id": project_id, "name": "우리방"}] and shelf["in_rooms"] == {}
    no_room = member.post("/api/shop/buy", headers=HEADERS, json={"item_id": "sofa"})
    assert no_room.status_code == 400 and "교실을 골라" in no_room.get_json()["error"]
    assert _room_buy(member, project_id, "cat", "calico").status_code == 400  # 동물은 내 것
    bought = _room_buy(member, project_id, "sofa").get_json()
    assert bought["placed"] is True and bought["project_id"] == project_id
    assert _room_buy(member, project_id, "sofa").status_code == 409
    assert member.get("/api/shop").get_json()["in_rooms"] == {"sofa": [project_id]}
    board = member.get(f"/api/projects/{project_id}/board").get_json()
    assert board["decor"] == [
        {"item_id": "sofa", "slot": "furniture", "variant": None, "x": 0, "y": 0, "w": 7, "d": 3}
        | {"facing": "front"}
    ]
    outsider = login(app.test_client(), "outsider")
    assert _room_buy(outsider, project_id).status_code == 403  # 코인보다 참여 여부가 먼저


def test_my_pet_is_bought_recoloured_and_follows_me_to_my_room(app):
    project_id = ids(app)["project"]
    member = login(app.test_client(), "member")
    _give_coins(app, ids(app)["member"], 500)
    buy = {"item_id": "cat", "variant": "cheese"}
    assert member.post("/api/shop/buy", headers=HEADERS, json=buy).status_code == 200
    assert member.get("/api/me").get_json()["pets"] == [{"item_id": "cat", "variant": "cheese"}]
    url = "/api/me/pets/cat"
    assert member.patch(url, json={"variant": "black"}).status_code == 403  # CSRF 머리말 없음
    assert member.patch(url, headers=HEADERS, json={"variant": "pink"}).status_code == 400
    missing = member.patch("/api/me/pets/dog", headers=HEADERS, json={"variant": "white"})
    assert missing.status_code == 404
    changed = member.patch(url, headers=HEADERS, json={"variant": "black"})
    assert changed.get_json() == {"item_id": "cat", "variant": "black"}
    owner = login(app.test_client(), "owner")
    board = owner.get(f"/api/projects/{project_id}/board").get_json()
    assert board["pets"] == [{"owner_id": ids(app)["member"], "item_id": "cat", "variant": "black"}]
    assert board["decor"] == []


def test_room_dialog_api_permissions(app):
    project_id = ids(app)["project"]
    url = f"/api/projects/{project_id}/room"
    member = login(app.test_client(), "member")
    _give_coins(app, ids(app)["member"], 500)
    _room_buy(member, project_id, "sofa")
    assert app.test_client().get(url).status_code == 401
    assert login(app.test_client(), "outsider").get(url).status_code == 403
    view = login(app.test_client(), "admin").get(url).get_json()
    assert view["can_buy"] is False and view["items"][0]["can_manage"] is True
    assert member.patch(f"{url}/sofa", json={"placed": False}).status_code == 403  # CSRF
    stored = member.patch(f"{url}/sofa", headers=HEADERS, json={"placed": False})
    assert stored.get_json()["placed"] is False
    assert member.get(f"/api/projects/{project_id}/board").get_json()["decor"] == []
    owner = login(app.test_client(), "owner")
    assert owner.patch(f"{url}/sofa", headers=HEADERS, json={"placed": True}).status_code == 200
    assert owner.patch(f"{url}/sofa", headers=HEADERS, json={"placed": "yes"}).status_code == 400
    assert owner.patch(f"{url}/sofa", headers=HEADERS, json={}).status_code == 400
    assert owner.patch(f"{url}/tv", headers=HEADERS, json={"placed": True}).status_code == 404


def test_my_room_items_api(app):
    """6차 F71: 내가 산 교실 물건을 교실별로. 로그인이 필요하다."""
    project_id = ids(app)["project"]
    url = "/api/me/room-items"
    assert app.test_client().get(url).status_code == 401
    member = login(app.test_client(), "member")
    assert member.get(url).get_json() == {"rooms": []}
    _give_coins(app, ids(app)["member"], 500)
    _room_buy(member, project_id, "sofa")
    rooms = member.get(url).get_json()["rooms"]
    assert [(entry["project_id"], entry["project_name"]) for entry in rooms] == [
        (project_id, "우리방")
    ]
    item = rooms[0]["items"][0]
    assert item["item_id"] == "sofa" and item["placed"] is True and item["can_manage"] is True
    assert login(app.test_client(), "owner").get(url).get_json() == {"rooms": []}  # 남이 산 것 X


def test_move_room_furniture_api(app):
    # 8차 2단계(F87): PUT /room/layout — 로그인·CSRF·정수 자리·응답 decor
    project_id = ids(app)["project"]
    url = f"/api/projects/{project_id}/room/layout"
    body = {"moves": [{"item_id": "sofa", "x": 20, "y": 4}]}
    assert app.test_client().put(url, headers=HEADERS, json=body).status_code == 401
    member = login(app.test_client(), "member")
    _give_coins(app, ids(app)["member"], 500)
    assert _room_buy(member, project_id).status_code == 200
    assert member.put(url, json=body).status_code == 403  # CSRF 머리말 없음
    bad = {"moves": [{"item_id": "sofa", "x": "20", "y": 4}]}
    assert member.put(url, headers=HEADERS, json=bad).status_code == 400
    assert member.put(url, headers=HEADERS, json={"moves": "sofa"}).status_code == 400
    moved = member.put(url, headers=HEADERS, json=body)
    assert moved.status_code == 200
    sofa = {"item_id": "sofa", "slot": "furniture", "variant": None}
    sofa.update(x=20, y=4, w=7, d=3, facing="front")
    assert moved.get_json() == {"decor": [sofa]}
    board = member.get(f"/api/projects/{project_id}/board").get_json()
    assert board["decor"] == [sofa]


def test_turn_room_furniture_api(app):
    # 8차 3단계(F92): moves 줄의 facing — 글자가 아니면 400, 돌린 decor 가 보드에도
    project_id = ids(app)["project"]
    url = f"/api/projects/{project_id}/room/layout"
    member = login(app.test_client(), "member")
    _give_coins(app, ids(app)["member"], 500)
    assert _room_buy(member, project_id).status_code == 200
    bad = {"moves": [{"item_id": "sofa", "x": 20, "y": 2, "facing": 1}]}
    assert member.put(url, headers=HEADERS, json=bad).status_code == 400
    odd = {"moves": [{"item_id": "sofa", "x": 20, "y": 2, "facing": "back"}]}
    assert member.put(url, headers=HEADERS, json=odd).status_code == 400
    body = {"moves": [{"item_id": "sofa", "x": 20, "y": 2, "facing": "right"}]}
    turned = member.put(url, headers=HEADERS, json=body)
    assert turned.status_code == 200
    sofa = {"item_id": "sofa", "slot": "furniture", "variant": None}
    sofa.update(x=20, y=2, w=3, d=7, facing="right")
    assert turned.get_json() == {"decor": [sofa]}
    assert member.get(f"/api/projects/{project_id}/board").get_json()["decor"] == [sofa]


def test_failed_api_requests_are_logged_without_body(app, caplog):
    """9차 고침 4: 사용자가 본 오류가 서버까지 왔는지 가리려고 실패한 API 를 한 줄 남긴다."""
    client = login(app.test_client(), "member")
    caplog.set_level(logging.WARNING, logger="src.app")
    body_text = "본문-글자"
    response = client.patch("/api/sprints/999999", json={"end_date": body_text}, headers=HEADERS)
    assert response.status_code == 400  # 날짜 형식이 틀림
    failed = [record.getMessage() for record in caplog.records if "API 실패" in record.getMessage()]
    assert failed == ["API 실패 PATCH /api/sprints/999999 → 400"]
    assert body_text not in caplog.text
    caplog.clear()
    assert client.get("/api/me").status_code == 200
    assert "API 실패" not in caplog.text


OVERRIDE = "X-HTTP-Method-Override"


def test_post_with_method_override_reaches_patch_and_delete_routes(app):
    """9차 고침 5: PATCH·DELETE 를 막는 네트워크용 — POST 로 보내고 원래 방식은 헤더로."""
    owner = login(app.test_client(), "owner")
    sprint_url = f"/api/sprints/{ids(app)['sprint']}"
    as_patch = {**HEADERS, OVERRIDE: "PATCH"}
    saved = owner.post(sprint_url, json={"end_date": "2026-12-27"}, headers=as_patch)
    assert saved.status_code == 200
    assert saved.get_json()["sprint"]["end_date"] == "2026-12-27"
    plain = owner.patch(sprint_url, json={"end_date": "2026-12-28"}, headers=HEADERS)
    assert plain.status_code == 200  # 원래 방식도 그대로 받는다
    # CSRF 헤더가 없으면 바꾼 방식에서도 지금처럼 막힌다
    no_csrf = owner.post(sprint_url, json={"end_date": "2026-12-29"}, headers={OVERRIDE: "PATCH"})
    assert no_csrf.status_code == 403
    # GET 으로는 바꾸지 않아 POST 로 남고, 그 길에는 POST 가 없어 405
    as_get = owner.post(
        sprint_url, json={"end_date": "2026-12-30"}, headers={**HEADERS, OVERRIDE: "GET"}
    )
    assert as_get.status_code == 405
    member = login(app.test_client(), "member")
    sent = owner.post(
        "/api/notes", headers=HEADERS, json={"to": ids(app)["member"], "body": "안녕"}
    )
    note_url = f"/api/notes/{sent.get_json()['note']['id']}"
    assert member.post(note_url, headers={**HEADERS, OVERRIDE: "DELETE"}).status_code == 200
    assert member.get("/api/notes?box=inbox").get_json()["notes"] == []
