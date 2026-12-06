"""B13 presence 블록 시험: 쓰는 중(메모판 앞 메모·화이트보드 앞 할 일)의 표시·거두기·보드 버전."""

import pytest

from src import board, memos, presence
from src.errors import PermissionDenied, ValidationError
from src.models import MemoDraft, TaskDraft
from tests.block.conftest import HEADERS, ids, login

PIN = "1234"


def test_memo_writing_shows_until_closed_or_posted(conn, people, room):
    member = people["member"]
    before = board.board_version(conn, member.id, room["id"])
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    assert presence.writer_spots(conn, room["id"]) == {member.id: "memo"}
    after_start = board.board_version(conn, member.id, room["id"])
    assert after_start > before
    # 쓰는 동안 되풀이해 알려도 모습은 그대로라 보드 버전은 그대로
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    assert board.board_version(conn, member.id, room["id"]) == after_start
    memos.post_memo(conn, member.id, room["id"], MemoDraft(text="다 썼어요", pin=PIN))
    assert presence.writer_spots(conn, room["id"]) == {}
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    presence.set_writing(conn, member.id, room["id"], "memo", False)
    assert presence.writer_spots(conn, room["id"]) == {}


def test_task_writing_shows_at_whiteboard_until_task_posted(conn, people, room, sprint):
    member = people["member"]
    presence.set_writing(conn, member.id, room["id"], "task", True)
    assert presence.writer_spots(conn, room["id"]) == {member.id: "task"}
    board.create_task(conn, member.id, sprint["id"], TaskDraft(title="새 할 일"))
    assert presence.writer_spots(conn, room["id"]) == {}


def test_closing_one_spot_keeps_the_other(conn, people, room, sprint):
    """늦게 닿은 '메모 창 닫힘'이 화이트보드 앞에서 쓰는 모습을 지우지 않는다. 자리를 바꾸면 보드
    버전이 오른다.
    """
    member = people["member"]
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    before = board.board_version(conn, member.id, room["id"])
    presence.set_writing(conn, member.id, room["id"], "task", True)
    assert board.board_version(conn, member.id, room["id"]) > before
    presence.set_writing(conn, member.id, room["id"], "memo", False)
    memos.post_memo(conn, member.id, room["id"], MemoDraft(text="메모", pin=PIN))
    assert presence.writer_spots(conn, room["id"]) == {member.id: "task"}


def test_stale_writing_expires_and_bumps_version(conn, people, room):
    member = people["member"]
    presence.set_writing(conn, member.id, room["id"], "task", True)
    conn.execute("UPDATE writers SET seen_at = '2000-01-01T00:00:00+00:00'")
    assert presence.writer_spots(conn, room["id"]) == {}
    before = board.board_version(conn, member.id, room["id"])
    assert presence.expire_writers(conn, room["id"]) is True
    assert board.board_version(conn, member.id, room["id"]) == before + 1
    assert presence.expire_writers(conn, room["id"]) is False


def test_writing_rules(conn, people, room):
    with pytest.raises(PermissionDenied):
        presence.set_writing(conn, people["outsider"].id, room["id"], "task", True)
    with pytest.raises(ValidationError):
        presence.set_writing(conn, people["member"].id, room["id"], "desk", True)


def test_writing_api_puts_member_at_whiteboard(app):
    project_id = ids(app)["project"]
    member_id = ids(app)["member"]
    member = login(app.test_client(), "member")
    url = f"/api/projects/{project_id}/writing"
    assert (
        member.post(url, headers=HEADERS, json={"spot": "task", "writing": True}).status_code == 200
    )
    owner = login(app.test_client(), "owner")
    people = owner.get(f"/api/projects/{project_id}/board").get_json()["members"]
    writing = {person["id"]: person["writing"] for person in people}
    assert writing[member_id] == "task"
    assert [spot for person_id, spot in writing.items() if person_id != member_id] == [None] * (
        len(writing) - 1
    )
    # 할 일을 붙이면 화이트보드 앞에서 내려온다
    created = member.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "붙였어요", "priority": 2},
    )
    assert created.status_code == 201
    people = owner.get(f"/api/projects/{project_id}/board").get_json()["members"]
    assert {person["id"]: person["writing"] for person in people}[member_id] is None
    assert (
        member.post(url, headers=HEADERS, json={"spot": "wall", "writing": True}).status_code == 400
    )
    outsider = login(app.test_client(), "outsider")
    assert (
        outsider.post(url, headers=HEADERS, json={"spot": "task", "writing": True}).status_code
        == 403
    )
    # CSRF 머리말 없음
    assert member.post(url, json={"spot": "task", "writing": True}).status_code == 403
