"""B9 web 블록 시험: Flask test client 로 로그인 흐름·권한·CSRF·오류 응답을 본다."""

import io
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src import report
from src.minutes import service as minutes_service
from tests.block.conftest import HEADERS, ids, login
from tests.conftest import PASSWORD, image_bytes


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
    assert response.status_code == 201
    assert client.get("/api/me").get_json()["user"]["name"] == "새내기"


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
    assert board["sprint"]["dday"] == "D-16"
    member = next(m for m in board["members"] if m["name"] == "참여")
    assert member["working"] is True
    assert member["character"]["species"]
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


def test_anonymous_memo_api(app):
    client = login(app.test_client(), "member")
    project_id = ids(app)["project"]
    client.post(f"/api/projects/{project_id}/memos", headers=HEADERS, json={"text": "익명!"})
    owner = login(app.test_client(), "owner")
    memos = owner.get(f"/api/projects/{project_id}/board").get_json()["memos"]
    assert memos[0]["author"] is None
    assert "참여" not in str(memos)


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
        json={"name": "교실방", "room_theme": "classroom", "owner_ids": [owner_id]},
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
    assert page.headers["X-Frame-Options"] == "DENY"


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
        f"/api/projects/{ids(app)['project']}/memos", headers=HEADERS, json={"text": "남의 방 메모"}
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


def test_sprint_of_other_room_rejected(app):
    admin = login(app.test_client(), "admin")
    users = admin.get("/api/admin/users").get_json()["users"]
    owner_id = next(user["id"] for user in users if user["login_id"] == "owner")
    other = admin.post(
        "/api/admin/projects",
        headers=HEADERS,
        json={"name": "옆방", "room_theme": "office", "owner_ids": [owner_id]},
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
    assert "첫 스프린트라 비교 없음" in html
    assert "AI 총평 넣기" not in html  # 키가 없으면 단추를 보이지 않는다
    assert login(app.test_client(), "outsider").get(url).status_code == 403


def test_report_ai_without_key_shows_reason(app):
    url = f"/p/{ids(app)['project']}/sprints/{ids(app)['sprint']}/report?ai=1"
    html = login(app.test_client(), "member").get(url).get_data(as_text=True)
    assert "LLM 키가 없어요" in html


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
