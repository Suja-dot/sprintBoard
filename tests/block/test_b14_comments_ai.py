"""B14 블록 시험: 할 일 댓글·담당자가 맡기기·내 AI 키·막 적은 글 정리·검증중 없애기."""

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src import ai_keys, board, comments, sprints
from src.db import connect, init_schema
from src.errors import NotFound, PermissionDenied, ValidationError
from src.minutes import service as minutes_service
from src.models import MoveRequest, SprintPlan, TaskDraft
from tests.block.conftest import HEADERS, ids, login
from tests.conftest import TODAY

SECRET = "test-secret"  # noqa: S105 - 시험용 값


def create(conn, user, sprint, title="할 일"):
    return board.create_task(conn, user.id, sprint["id"], TaskDraft(title=title, priority=2))


# --- 댓글 -------------------------------------------------------------------------------------
def test_members_comment_and_count_shows_on_board(conn, people, sprint):
    owner, member = people["owner"], people["member"]
    task = create(conn, member, sprint)
    first = comments.add_comment(conn, member.id, task["id"], "  디자인 시안 링크 붙였어요  ")
    assert first["body"] == "디자인 시안 링크 붙였어요"
    assert first["author"]["name"] == "참여"
    assert first["mine"] is True
    comments.add_comment(conn, owner.id, task["id"], "확인했어요")
    seen = comments.list_comments(conn, member.id, task["id"])
    assert [c["body"] for c in seen] == ["디자인 시안 링크 붙였어요", "확인했어요"]
    assert [c["removable"] for c in seen] == [True, False]  # 남의 댓글은 못 지운다
    view = board.get_board(conn, member.id, sprint["id"], TODAY)
    assert view["columns"]["todo"]["2"][0]["comment_count"] == 2


def test_comment_validation_and_outsider(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    with pytest.raises(ValidationError):
        comments.add_comment(conn, people["member"].id, task["id"], "   ")
    with pytest.raises(ValidationError, match="500"):
        comments.add_comment(
            conn, people["member"].id, task["id"], "가" * (comments.MAX_COMMENT + 1)
        )
    with pytest.raises(PermissionDenied):
        comments.add_comment(conn, people["outsider"].id, task["id"], "몰래")
    with pytest.raises(PermissionDenied):
        comments.list_comments(conn, people["outsider"].id, task["id"])


def test_comment_removed_by_author_or_owner(conn, people, sprint, room):
    owner, member = people["owner"], people["member"]
    task = create(conn, member, sprint)
    mine = comments.add_comment(conn, member.id, task["id"], "내 댓글")
    theirs = comments.add_comment(conn, owner.id, task["id"], "담당자 댓글")
    with pytest.raises(PermissionDenied):
        comments.remove_comment(conn, member.id, theirs["id"])
    before = board.board_version(conn, member.id, room["id"])
    comments.remove_comment(conn, owner.id, mine["id"])  # 담당자는 남의 댓글도 지운다
    assert board.board_version(conn, member.id, room["id"]) == before + 1
    with pytest.raises(NotFound):
        comments.remove_comment(conn, owner.id, mine["id"])
    assert [c["body"] for c in comments.list_comments(conn, owner.id, task["id"])] == [
        "담당자 댓글"
    ]


def test_past_sprint_comments_are_read_only(conn, people, sprint, monkeypatch):
    member = people["member"]
    task = create(conn, member, sprint)
    comments.add_comment(conn, member.id, task["id"], "지난 이야기")
    sprints.create_sprint(
        conn,
        people["owner"].id,
        sprint["project_id"],
        SprintPlan(end_date=TODAY.replace(day=30)),
        TODAY,
    )
    # 첫 스프린트가 끝난 다음날
    monkeypatch.setattr(sprints, "_clock", lambda: TODAY.replace(day=13))
    with pytest.raises(PermissionDenied):
        comments.add_comment(conn, member.id, task["id"], "새 이야기")
    assert len(comments.list_comments(conn, member.id, task["id"])) == 1


# --- 담당자가 맡기기 -----------------------------------------------------------------------------
def test_owner_hands_task_to_member_but_member_cannot(conn, people, sprint):
    owner, member = people["owner"], people["member"]
    task = create(conn, owner, sprint)
    handed = board.move_task(
        conn, owner.id, task["id"], MoveRequest("doing", assignee_id=member.id), task["version"]
    )
    assert handed["assignee"]["id"] == member.id
    other = create(conn, member, sprint)
    with pytest.raises(PermissionDenied, match="담당자"):
        board.move_task(
            conn,
            member.id,
            other["id"],
            MoveRequest("doing", assignee_id=owner.id),
            other["version"],
        )


# --- 내 AI 키 ----------------------------------------------------------------------------------
def test_seal_round_trip_and_tamper():
    token = ai_keys.seal("sk-ant-abc-1234", SECRET)
    assert "sk-ant" not in token
    assert ai_keys.seal("sk-ant-abc-1234", SECRET) != token  # 매번 다른 nonce
    assert ai_keys.unseal(token, SECRET) == "sk-ant-abc-1234"
    assert ai_keys.unseal(token, "other-secret") is None  # 서버 비밀값이 바뀌면 못 푼다
    raw = bytearray(token.encode("ascii"))
    raw[30] = ord("A") if raw[30] != ord("A") else ord("B")
    assert ai_keys.unseal(raw.decode("ascii"), SECRET) is None
    assert ai_keys.unseal("not base64 !!", SECRET) is None
    assert ai_keys.unseal("", SECRET) is None


@pytest.mark.parametrize(
    "bad", ["", "   ", "abc", "sk-ant has space", "sk-ant-" + "x" * 400, "sk-ant-키"]
)
def test_clean_key_rejects(bad):
    with pytest.raises(ValidationError):
        ai_keys.clean_key(bad)


def test_key_saved_sealed_and_status(conn, people):
    member = people["member"]
    assert ai_keys.key_status(conn, member.id, SECRET) == {
        "registered": False,
        "hint": None,
        "broken": False,
    }
    status = ai_keys.save_key(conn, member.id, " sk-ant-api03-wxyz9876 ", SECRET)
    assert status == {"registered": True, "hint": "9876", "broken": False}
    stored = conn.execute("SELECT ai_key FROM users WHERE id = ?", (member.id,)).fetchone()[0]
    assert "sk-ant" not in stored
    assert ai_keys.user_key(conn, member.id, SECRET) == "sk-ant-api03-wxyz9876"
    assert ai_keys.key_status(conn, member.id, "changed")["broken"] is True
    assert ai_keys.user_key(conn, member.id, "changed") is None
    ai_keys.remove_key(conn, member.id)
    assert ai_keys.user_key(conn, member.id, SECRET) is None


def test_ai_key_api_never_returns_the_key(app):
    client = login(app.test_client(), "member")
    assert client.get("/api/me/ai-key").get_json() == {
        "registered": False,
        "hint": None,
        "broken": False,
        "server_key": False,
    }
    bad = client.put("/api/me/ai-key", headers=HEADERS, json={"key": "openai-key"})
    assert bad.status_code == 400
    saved = client.put("/api/me/ai-key", headers=HEADERS, json={"key": "sk-ant-secret-5678"})
    assert "secret" not in saved.get_data(as_text=True)
    assert saved.get_json()["hint"] == "5678"
    board_json = client.get(f"/api/projects/{ids(app)['project']}/board").get_json()
    assert board_json["llm_available"] is True  # 내 키가 있으면 AI 기능이 켜진다
    other = login(app.test_client(), "owner")
    assert (
        other.get(f"/api/projects/{ids(app)['project']}/board").get_json()["llm_available"] is False
    )
    assert client.delete("/api/me/ai-key", headers=HEADERS).get_json()["registered"] is False
    assert (
        client.get(f"/api/projects/{ids(app)['project']}/board").get_json()["llm_available"]
        is False
    )


def test_my_key_wins_over_server_key(app, monkeypatch):
    app.extensions["sprintboard_settings"] = replace(
        app.extensions["sprintboard_settings"], anthropic_api_key="sk-ant-server"
    )
    client = login(app.test_client(), "member")
    assert client.get("/api/me/ai-key").get_json()["server_key"] is True
    client.put("/api/me/ai-key", headers=HEADERS, json={"key": "sk-ant-mine-0001"})
    used = []

    class Broken:
        class messages:  # noqa: N801 - anthropic 모양 흉내
            @staticmethod
            def create(**_kwargs):
                raise minutes_service.ParseError("가짜")

    monkeypatch.setattr(minutes_service, "make_client", lambda key: used.append(key) or Broken())
    client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks/organize", headers=HEADERS, json={"text": "일"}
    )
    assert used == ["sk-ant-mine-0001"]
    owner = login(app.test_client(), "owner")
    owner.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks/organize", headers=HEADERS, json={"text": "일"}
    )
    assert used[-1] == "sk-ant-server"  # 내 키가 없으면 서버 키


# --- 막 적은 글을 할 일로 정리 --------------------------------------------------------------------
class _OrganizeClient:
    def __init__(self, items):
        self.calls = []
        payload = json.dumps({"items": items}, ensure_ascii=False)
        outer = self

        class Messages:
            def create(self, **kwargs):
                outer.calls.append(kwargs)
                return SimpleNamespace(
                    stop_reason="end_turn", content=[SimpleNamespace(type="text", text=payload)]
                )

        self.messages = Messages()


def test_organize_without_key_splits_lines(app):
    client = login(app.test_client(), "member")
    response = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks/organize",
        headers=HEADERS,
        json={"text": "- 로그인 버그 고치기\n\n2. 배포 문서 쓰기\n[ ] 회의 잡기"},
    ).get_json()
    assert response["used"] == "lines"
    assert "AI 키가 없어요" in response["reason"]
    assert [c["title"] for c in response["candidates"]] == [
        "로그인 버그 고치기",
        "배포 문서 쓰기",
        "회의 잡기",
    ]
    assert {c["priority"] for c in response["candidates"]} == {2}


def test_organize_with_ai_then_bulk_create(app, monkeypatch):
    client = login(app.test_client(), "member")
    client.put("/api/me/ai-key", headers=HEADERS, json={"key": "sk-ant-mine-0002"})
    fake = _OrganizeClient(
        [
            {"title": "로그인 버그 고치기", "description": "사파리에서만 남", "priority": "high"},
            {"title": "  ", "description": "", "priority": "normal"},  # 빈 제목은 버린다
            {"title": "문서 정리", "description": "", "priority": "low"},
        ]
    )
    monkeypatch.setattr(minutes_service, "make_client", lambda _key: fake)
    url = f"/api/sprints/{ids(app)['sprint']}/tasks/organize"
    response = client.post(
        url, headers=HEADERS, json={"text": "로그인 사파리 버그 급함, 문서 나중에"}
    ).get_json()
    assert response["used"] == "llm"
    assert response["reason"] is None
    assert response["candidates"] == [
        {"title": "로그인 버그 고치기", "description": "사파리에서만 남", "priority": 1},
        {"title": "문서 정리", "description": "", "priority": 3},
    ]
    assert "<notes>" in fake.calls[0]["messages"][0]["content"]
    created = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks/bulk",
        headers=HEADERS,
        json={"items": response["candidates"]},
    )
    assert created.status_code == 201
    tasks = created.get_json()["tasks"]
    assert [(t["title"], t["description"], t["priority"]) for t in tasks] == [
        ("로그인 버그 고치기", "사파리에서만 남", 1),
        ("문서 정리", "", 3),
    ]
    assert {t["requester"]["name"] for t in tasks} == {"참여"}


def test_organize_and_bulk_rules(app):
    member = login(app.test_client(), "member")
    sprint = ids(app)["sprint"]
    assert (
        member.post(
            f"/api/sprints/{sprint}/tasks/organize", headers=HEADERS, json={"text": "  "}
        ).status_code
        == 400
    )
    too_long = member.post(
        f"/api/sprints/{sprint}/tasks/organize", headers=HEADERS, json={"text": "가" * 5001}
    )
    assert too_long.status_code == 400
    assert (
        member.post(
            f"/api/sprints/{sprint}/tasks/bulk", headers=HEADERS, json={"items": []}
        ).status_code
        == 400
    )
    many = [{"title": f"일 {n}", "priority": 2} for n in range(board.MAX_BULK_TASKS + 1)]
    assert (
        member.post(
            f"/api/sprints/{sprint}/tasks/bulk", headers=HEADERS, json={"items": many}
        ).status_code
        == 400
    )
    # 하나라도 틀리면 하나도 붙이지 않는다
    mixed = [{"title": "좋은 일", "priority": 2}, {"title": "", "priority": 2}]
    assert (
        member.post(
            f"/api/sprints/{sprint}/tasks/bulk", headers=HEADERS, json={"items": mixed}
        ).status_code
        == 400
    )
    todo = member.get(f"/api/projects/{ids(app)['project']}/board").get_json()["columns"]["todo"]
    assert sum(len(tasks) for tasks in todo.values()) == 0
    outsider = login(app.test_client(), "outsider")
    denied = outsider.post(
        f"/api/sprints/{sprint}/tasks/organize", headers=HEADERS, json={"text": "일"}
    )
    assert denied.status_code == 403


def test_comments_through_api(app):
    member = login(app.test_client(), "member")
    task = member.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "댓글 달 일", "priority": 2},
    ).get_json()["task"]
    added = member.post(
        f"/api/tasks/{task['id']}/comments", headers=HEADERS, json={"body": "막혔어요"}
    )
    assert added.status_code == 201
    comment = added.get_json()["comment"]
    listed = member.get(f"/api/tasks/{task['id']}/comments").get_json()["comments"]
    assert [c["body"] for c in listed] == ["막혔어요"]
    owner = login(app.test_client(), "owner")
    assert owner.delete(f"/api/comments/{comment['id']}", headers=HEADERS).get_json() == {
        "ok": True
    }
    assert member.get(f"/api/tasks/{task['id']}/comments").get_json()["comments"] == []


# --- 보고서를 복사기 창(iframe)에
# -------------------------------------------------------------------
def test_report_embed_has_no_topbar(app):
    client = login(app.test_client(), "member")
    url = f"/p/{ids(app)['project']}/sprints/{ids(app)['sprint']}/report"
    full = client.get(url).get_data(as_text=True)
    assert 'class="topbar"' in full
    assert "방으로" in full
    embedded = client.get(url + "?embed=1")
    html = embedded.get_data(as_text=True)
    assert 'class="topbar"' not in html
    assert "방으로" not in html
    assert 'data-embed="1"' in html
    assert embedded.headers["X-Frame-Options"] == "SAMEORIGIN"


# --- 검증중 없애기(판 5) ------------------------------------------------------------------------
def test_version_4_review_tasks_move_to_doing(tmp_path):
    conn = connect(tmp_path / "v4.db")
    init_schema(conn)
    conn.executescript(
        "INSERT INTO users (login_id, password_hash, display_name, created_at) VALUES ('a', 'h',"
        " '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES ('방', 'classroom',"
        " 1, 'now');"
        "INSERT INTO sprints (project_id, number, start_date, end_date, created_by, created_at)"
        " VALUES (1, 1, '2026-12-01', '2026-12-12', 1, 'now');"
        "INSERT INTO tasks (sprint_id, title, status, priority, position, requester_kind,"
        " requester_id,"
        " created_by, created_at, assignee_id)"
        " VALUES (1, '검증 받던 일', 'review', 2, 1, 'user', 1, 1, 'now', 1);"
        "PRAGMA user_version = 4;"
    )
    init_schema(conn)
    row = conn.execute("SELECT status, assignee_id FROM tasks").fetchone()
    assert (row["status"], row["assignee_id"]) == ("doing", 1)
    assert "ai_key" in {r["name"] for r in conn.execute("PRAGMA table_info(users)")}
    assert conn.execute("SELECT COUNT(*) FROM task_comments").fetchone()[0] == 0
    conn.close()
