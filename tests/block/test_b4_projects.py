"""B4 projects 블록 시험: 방 만들기·참여 승인·접근 권한."""

import pytest

from src import projects
from src.errors import PermissionDenied, ValidationError
from src.models import ProjectChanges


def test_anyone_creates_and_becomes_owner(conn, people):
    # 관리자가 아니면 담당자를 남으로 정해도 무시하고 만든 사람이 담당자가 된다
    made = projects.create_project(conn, people["outsider"].id, "새교실", (people["owner"].id,))
    assert made["room_theme"] == "classroom"
    assert projects.require_member(conn, people["outsider"].id, made["id"]) == "owner"
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, people["owner"].id, made["id"])


def test_room_quota_for_non_admin(conn, people):
    for number in range(projects.MAX_ROOMS_PER_USER):
        projects.create_project(conn, people["member"].id, f"방{number}")
    with pytest.raises(ValidationError, match="개까지"):
        projects.create_project(conn, people["member"].id, "하나더")
    projects.create_project(conn, people["admin"].id, "관리자방")  # 관리자는 한도 없음


def test_create_sets_owner(conn, people, room):
    assert room["room_theme"] == "classroom"
    assert projects.require_member(conn, people["owner"].id, room["id"]) == "owner"
    assert projects.require_member(conn, people["member"].id, room["id"]) == "member"
    assert projects.require_member(conn, people["admin"].id, room["id"]) == "admin"


def test_name_validated_and_admin_owns_when_no_owner_given(conn, people, room):
    with pytest.raises(ValidationError):
        projects.create_project(conn, people["admin"].id, " ")
    with pytest.raises(ValidationError, match="같은 이름"):
        projects.create_project(conn, people["owner"].id, "우리방")
    made = projects.create_project(conn, people["admin"].id, "빈방")
    assert projects.is_participant(conn, people["admin"].id, made["id"])


def test_delete_project_by_owner_or_admin_only(conn, people, room):
    with pytest.raises(PermissionDenied):
        projects.delete_project(conn, people["member"].id, room["id"], "우리방")
    with pytest.raises(ValidationError, match="이름"):
        projects.delete_project(conn, people["owner"].id, room["id"], "우리")
    projects.delete_project(conn, people["owner"].id, room["id"], "우리방")
    assert projects.list_lobby(conn, people["admin"].id) == []
    other = projects.create_project(conn, people["member"].id, "옆방")
    projects.delete_project(conn, people["admin"].id, other["id"], " 옆방 ")
    assert projects.list_lobby(conn, people["admin"].id) == []


def test_delete_project_removes_everything(conn, people, sprint):
    from src import board, memos, presence
    from src.models import MemoDraft, MoveRequest, TaskDraft

    task = board.create_task(conn, people["member"].id, sprint["id"], TaskDraft(title="일"))
    board.move_task(conn, people["member"].id, task["id"], MoveRequest("doing"), task["version"])
    memos.post_memo(
        conn, people["member"].id, sprint["project_id"], MemoDraft(text="메모", pin="1234")
    )
    presence.set_writing(conn, people["owner"].id, sprint["project_id"], "memo", True)
    presence.set_writing(conn, people["member"].id, sprint["project_id"], "task", True)
    projects.delete_project(conn, people["owner"].id, sprint["project_id"], "우리방")
    for table in (
        "projects",
        "memberships",
        "sprints",
        "tasks",
        "task_history",
        "memos",
        "writers",
        "minutes",
    ):
        assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, table  # noqa: S608


def test_admin_join_is_approved_at_once(conn, people, room):
    assert not projects.is_participant(conn, people["admin"].id, room["id"])
    projects.request_join(conn, people["admin"].id, room["id"])
    assert projects.is_participant(conn, people["admin"].id, room["id"])
    assert projects.require_member(conn, people["admin"].id, room["id"]) == "admin"


def test_outsider_blocked_until_approved(conn, people, room):
    outsider = people["outsider"].id
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, outsider, room["id"])
    projects.request_join(conn, outsider, room["id"])
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, outsider, room["id"])
    lobby = {item["id"]: item for item in projects.list_lobby(conn, outsider)}
    assert lobby[room["id"]]["my_status"] == "pending"
    assert lobby[room["id"]]["can_enter"] is False
    projects.decide_member(conn, people["owner"].id, room["id"], outsider, "approve")
    assert projects.require_member(conn, outsider, room["id"]) == "member"


def test_member_cannot_approve(conn, people, room):
    projects.request_join(conn, people["outsider"].id, room["id"])
    with pytest.raises(PermissionDenied):
        projects.decide_member(
            conn, people["member"].id, room["id"], people["outsider"].id, "approve"
        )
    with pytest.raises(PermissionDenied):
        projects.list_members(conn, people["member"].id, room["id"], "pending")


def test_admin_can_approve_any_room(conn, people, room):
    projects.request_join(conn, people["outsider"].id, room["id"])
    projects.decide_member(conn, people["admin"].id, room["id"], people["outsider"].id, "approve")
    assert projects.require_member(conn, people["outsider"].id, room["id"]) == "member"


def test_reject_and_remove_block_access(conn, people, room):
    projects.request_join(conn, people["outsider"].id, room["id"])
    projects.decide_member(conn, people["owner"].id, room["id"], people["outsider"].id, "reject")
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, people["outsider"].id, room["id"])
    projects.decide_member(conn, people["owner"].id, room["id"], people["member"].id, "remove")
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, people["member"].id, room["id"])
    # 거절된 사람은 다시 요청할 수 있다
    projects.request_join(conn, people["outsider"].id, room["id"])
    pending = projects.list_members(conn, people["owner"].id, room["id"], "pending")
    assert [member["id"] for member in pending] == [people["outsider"].id]


def test_owner_cannot_be_removed(conn, people, room):
    with pytest.raises(ValidationError, match="담당자"):
        projects.decide_member(conn, people["admin"].id, room["id"], people["owner"].id, "remove")


def test_change_owners_keeps_old_owner_as_member(conn, people, room):
    changes = ProjectChanges(owner_ids=(people["member"].id,), name="새이름")
    updated = projects.update_project(conn, people["admin"].id, room["id"], changes)
    assert updated["name"] == "새이름"
    assert projects.require_member(conn, people["owner"].id, room["id"]) == "member"
    assert projects.require_member(conn, people["member"].id, room["id"]) == "owner"


def test_shares_project(conn, people, room):
    assert projects.shares_project(conn, people["owner"].id, people["member"].id)
    assert not projects.shares_project(conn, people["owner"].id, people["outsider"].id)


def test_lobby_lists_all_rooms_with_owner_names(conn, people, room):
    rooms = projects.list_lobby(conn, people["outsider"].id)
    assert rooms[0]["name"] == "우리방"
    assert rooms[0]["owner_names"] == "담당"
    assert rooms[0]["member_count"] == 2
