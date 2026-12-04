"""B4 projects 블록 시험: 방 만들기·참여 승인·접근 권한."""

import pytest

from src import projects
from src.errors import PermissionDenied, ValidationError
from src.models import ProjectChanges


def test_only_admin_creates(conn, people):
    with pytest.raises(PermissionDenied):
        projects.create_project(conn, people["owner"].id, "몰래방", "office", (people["owner"].id,))


def test_create_sets_owner(conn, people, room):
    assert room["room_theme"] == "office"
    assert projects.require_member(conn, people["owner"].id, room["id"]) == "owner"
    assert projects.require_member(conn, people["member"].id, room["id"]) == "member"
    assert projects.require_member(conn, people["admin"].id, room["id"]) == "admin"


def test_theme_and_name_validated(conn, people):
    with pytest.raises(ValidationError):
        projects.create_project(conn, people["admin"].id, "방", "castle", (people["owner"].id,))
    with pytest.raises(ValidationError):
        projects.create_project(conn, people["admin"].id, " ", "office", (people["owner"].id,))
    with pytest.raises(ValidationError, match="담당자"):
        projects.create_project(conn, people["admin"].id, "빈방", "office", ())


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
    changes = ProjectChanges(owner_ids=(people["member"].id,), room_theme="classroom")
    updated = projects.update_project(conn, people["admin"].id, room["id"], changes)
    assert updated["room_theme"] == "classroom"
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
