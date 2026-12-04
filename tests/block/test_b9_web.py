"""B9 web 블록 시험: Flask test client 로 로그인 흐름·권한·CSRF·오류 응답을 본다."""

import io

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
