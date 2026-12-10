"""B4 projects 블록 시험: 방 만들기·초대 코드 참여·내보내기·접근 권한·복도의 교실 목록."""

from datetime import timedelta

import pytest

from src import accounts, board, projects
from src.db import init_schema, utc_now
from src.errors import PermissionDenied, ValidationError
from src.models import MoveRequest, ProjectChanges, TaskDraft
from tests.conftest import TODAY, add_member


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


def test_admin_joins_by_code_like_anyone(conn, people, room):
    assert not projects.is_participant(conn, people["admin"].id, room["id"])
    add_member(conn, people["admin"].id, room["id"], people["admin"].id)
    assert projects.is_participant(conn, people["admin"].id, room["id"])
    assert projects.require_member(conn, people["admin"].id, room["id"]) == "admin"


def test_only_owner_or_admin_makes_sees_and_clears_code(conn, people, room):
    owner, member = people["owner"].id, people["member"].id
    assert projects.invite_of(conn, owner, room["id"]) is None
    code = projects.make_invite(conn, owner, room["id"])
    assert len(code) == 9 and code[4] == "-"
    assert projects.invite_of(conn, owner, room["id"]) == code
    assert projects.invite_of(conn, people["admin"].id, room["id"]) == code
    for action in (projects.make_invite, projects.invite_of, projects.clear_invite):
        with pytest.raises(PermissionDenied):
            action(conn, member, room["id"])  # 일반 참여자는 코드를 못 본다
        with pytest.raises(PermissionDenied):
            action(conn, people["outsider"].id, room["id"])
    projects.clear_invite(conn, people["admin"].id, room["id"])
    assert projects.invite_of(conn, owner, room["id"]) is None
    with pytest.raises(ValidationError, match="맞지 않아요"):
        projects.join_by_code(conn, people["outsider"].id, code, utc_now())


def test_new_code_replaces_old_one(conn, people, room):
    old = projects.make_invite(conn, people["owner"].id, room["id"])
    new = projects.make_invite(conn, people["owner"].id, room["id"])
    assert new != old
    with pytest.raises(ValidationError, match="초대 코드가 맞지 않아요"):
        projects.join_by_code(conn, people["outsider"].id, old, utc_now())
    assert projects.join_by_code(conn, people["outsider"].id, new, utc_now()) == room["id"]


def test_join_by_code_makes_member_and_bumps_board(conn, people, room):
    outsider = people["outsider"].id
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, outsider, room["id"])
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    before = board.board_version(conn, people["owner"].id, room["id"])
    # 소문자·하이픈 없음·공백도 같은 코드로 본다
    typed = f" {code.replace('-', '').lower()} "
    assert projects.join_by_code(conn, outsider, typed, utc_now()) == room["id"]
    assert projects.require_member(conn, outsider, room["id"]) == "member"
    assert board.board_version(conn, people["owner"].id, room["id"]) == before + 1
    assert outsider in projects.approved_member_ids(conn, room["id"])


def test_already_member_gets_same_room_without_change(conn, people, room):
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    before = board.board_version(conn, people["owner"].id, room["id"])
    assert projects.join_by_code(conn, people["owner"].id, code, utc_now()) == room["id"]
    assert projects.join_by_code(conn, people["member"].id, code, utc_now()) == room["id"]
    assert projects.require_member(conn, people["owner"].id, room["id"]) == "owner"  # 그대로
    assert board.board_version(conn, people["owner"].id, room["id"]) == before


def test_removed_member_can_come_back_with_code(conn, people, room):
    member = people["member"].id
    projects.remove_member(conn, people["owner"].id, room["id"], member)
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, member, room["id"])
    removed = projects.list_members(conn, people["owner"].id, room["id"], "rejected")
    assert [person["id"] for person in removed] == [member]
    with pytest.raises(ValidationError, match="참여 중인 사람만"):
        projects.remove_member(conn, people["owner"].id, room["id"], member)
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    projects.join_by_code(conn, member, code, utc_now())
    assert projects.require_member(conn, member, room["id"]) == "member"


def test_wrong_codes_lock_for_ten_minutes(conn, people, room):
    outsider = people["outsider"].id
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    now = utc_now()
    for _ in range(4):
        with pytest.raises(ValidationError, match="맞지 않아요"):
            projects.join_by_code(conn, outsider, "AAAA-BBBB", now)
    with pytest.raises(PermissionDenied, match="10분 뒤"):
        projects.join_by_code(conn, outsider, "AAAA-BBBB", now)
    # 잠긴 동안은 맞는 코드도 안 된다
    with pytest.raises(PermissionDenied, match="여러 번 틀렸어요"):
        projects.join_by_code(conn, outsider, code, now + timedelta(minutes=9))
    assert projects.join_by_code(conn, outsider, code, now + timedelta(minutes=11)) == room["id"]
    # 다른 사람은 잠기지 않는다
    with pytest.raises(ValidationError, match="맞지 않아요"):
        projects.join_by_code(conn, people["member"].id, "AAAA-BBBB", now)


def test_stale_read_cannot_clear_an_active_lock(conn, people, room, monkeypatch):
    """두 요청이 동시에 들어와 한 요청이 잠기기 전의 값을 읽었더라도(잠금 검사를 지나침),
    틀린 코드를 남길 때 트랜잭션 안에서 다시 읽으므로 걸린 잠금은 그대로 남는다."""
    outsider = people["outsider"].id
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    now = utc_now()
    for _ in range(4):
        with pytest.raises(ValidationError):
            projects.join_by_code(conn, outsider, "AAAA-BBBB", now)
    with pytest.raises(PermissionDenied):
        projects.join_by_code(conn, outsider, "AAAA-BBBB", now)  # 다른 요청이 잠갔다
    locked = conn.execute("SELECT * FROM join_failures WHERE user_id = ?", (outsider,)).fetchone()
    # 잠기기 전에 잠금 검사를 지나친 늦은 요청을 흉내 낸다
    monkeypatch.setattr(projects, "_check_join_lock", lambda *_args: None)
    with pytest.raises(PermissionDenied, match="여러 번 틀렸어요"):
        projects.join_by_code(conn, outsider, "CCCC-DDDD", now + timedelta(seconds=1))
    after = conn.execute("SELECT * FROM join_failures WHERE user_id = ?", (outsider,)).fetchone()
    assert tuple(after) == tuple(locked)
    monkeypatch.undo()
    with pytest.raises(PermissionDenied):
        projects.join_by_code(conn, outsider, code, now + timedelta(minutes=5))


def test_wrong_codes_spread_over_time_do_not_lock(conn, people, room):
    outsider = people["outsider"].id
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    start = utc_now()
    for minute in (0, 3, 6, 9, 12, 15):  # 처음 틀린 때부터 10분이 지나면 새로 센다
        with pytest.raises(ValidationError):
            projects.join_by_code(conn, outsider, "AAAA-BBBB", start + timedelta(minutes=minute))
    assert projects.join_by_code(conn, outsider, code, start + timedelta(minutes=16)) == room["id"]


def test_badly_formed_code_rejected_without_counting(conn, people, room):
    for typed in ("", "ABC", "ABCD-EFGH-J", "0000-0000"):
        with pytest.raises(ValidationError, match="8자"):
            projects.join_by_code(conn, people["outsider"].id, typed, utc_now())
    assert conn.execute("SELECT COUNT(*) FROM join_failures").fetchone()[0] == 0


def test_member_cannot_remove_and_removal_blocks_access(conn, people, room):
    with pytest.raises(PermissionDenied):
        projects.remove_member(conn, people["member"].id, room["id"], people["owner"].id)
    projects.remove_member(conn, people["admin"].id, room["id"], people["member"].id)
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, people["member"].id, room["id"])


def test_owner_cannot_be_removed(conn, people, room):
    with pytest.raises(ValidationError, match="담당자"):
        projects.remove_member(conn, people["admin"].id, room["id"], people["owner"].id)


def test_upgrade_to_version_10_drops_pending_requests(conn, people, room):
    conn.execute(
        "INSERT INTO memberships (project_id, user_id, role, status, requested_at)"
        " VALUES (?, ?, 'member', 'pending', 'now')",
        (room["id"], people["outsider"].id),
    )
    projects.remove_member(conn, people["owner"].id, room["id"], people["member"].id)
    conn.execute("PRAGMA user_version = 9")
    init_schema(conn)
    statuses = dict(
        conn.execute(
            "SELECT user_id, status FROM memberships WHERE project_id = ?", (room["id"],)
        ).fetchall()
    )
    assert people["outsider"].id not in statuses  # 기다리던 요청은 지운다
    assert statuses[people["member"].id] == "rejected"  # 내보낸 기록은 남는다
    assert statuses[people["owner"].id] == "approved"


def test_change_owners_keeps_old_owner_as_member(conn, people, room):
    changes = ProjectChanges(owner_ids=(people["member"].id,), name="새이름")
    updated = projects.update_project(conn, people["admin"].id, room["id"], changes)
    assert updated["name"] == "새이름"
    assert projects.require_member(conn, people["owner"].id, room["id"]) == "member"
    assert projects.require_member(conn, people["member"].id, room["id"]) == "owner"


def test_shares_project(conn, people, room):
    assert projects.shares_project(conn, people["owner"].id, people["member"].id)
    assert not projects.shares_project(conn, people["owner"].id, people["outsider"].id)


def test_lobby_lists_only_my_rooms(conn, people, room):
    other = projects.create_project(conn, people["outsider"].id, "남의방")
    rooms = projects.list_lobby(conn, people["member"].id)
    assert [item["id"] for item in rooms] == [room["id"]]
    assert "남의방" not in str(rooms) and other["id"] not in [item["id"] for item in rooms]
    assert rooms[0]["owner_names"] == "담당"
    assert rooms[0]["member_count"] == 2
    assert rooms[0]["joined"] is True and rooms[0]["is_owner"] is False
    assert projects.list_lobby(conn, people["owner"].id)[0]["is_owner"] is True
    outsider_rooms = projects.list_lobby(conn, people["outsider"].id)
    assert [item["name"] for item in outsider_rooms] == ["남의방"]
    # 내보내지면 복도에서도 빠진다
    projects.remove_member(conn, people["owner"].id, room["id"], people["member"].id)
    assert projects.list_lobby(conn, people["member"].id) == []


def test_admin_lobby_shows_all_rooms_joined_first(conn, people, room):
    projects.create_project(conn, people["outsider"].id, "가나다방")
    projects.create_project(conn, people["admin"].id, "하하방")
    rooms = projects.list_lobby(conn, people["admin"].id)
    assert [(item["name"], item["joined"]) for item in rooms] == [
        ("하하방", True),
        ("가나다방", False),
        ("우리방", False),
    ]


# --- 새 일 알림 (F28) · 초대 링크 미리보기 (F33) -------------------------------------------------
def _new_for(conn, user, project_id):
    rooms = {room["id"]: room for room in projects.list_lobby(conn, user.id)}
    return rooms[project_id]["new_for_me"]


def _give(conn, actor, task, assignee):
    return board.move_task(
        conn, actor.id, task["id"], MoveRequest("doing", assignee_id=assignee.id), task["version"]
    )


def test_new_for_me_counts_tasks_others_gave_me(conn, people, room, sprint):
    owner, member = people["owner"], people["member"]
    task = board.create_task(conn, owner.id, sprint["id"], TaskDraft(title="맡겨요"))
    assert _new_for(conn, member, room["id"]) == 0
    _give(conn, owner, task, member)
    assert _new_for(conn, member, room["id"]) == 1
    assert _new_for(conn, owner, room["id"]) == 0
    # 보드를 받으면(교실에 들어가면) 지워진다
    board.get_board(conn, member.id, sprint["id"], TODAY)
    assert _new_for(conn, member, room["id"]) == 0


def test_new_for_me_ignores_my_own_and_finished(conn, people, room, sprint):
    owner, member = people["owner"], people["member"]
    mine = board.create_task(conn, member.id, sprint["id"], TaskDraft(title="스스로"))
    _give(conn, member, mine, member)
    given = board.create_task(conn, owner.id, sprint["id"], TaskDraft(title="받았다 끝냄"))
    given = _give(conn, owner, given, member)
    board.move_task(
        conn, member.id, given["id"], MoveRequest("done", result="끝"), given["version"]
    )
    assert _new_for(conn, member, room["id"]) == 0


def test_invite_preview_shows_name_without_joining(conn, people, room):
    code = projects.make_invite(conn, people["owner"].id, room["id"])
    preview = projects.invite_preview(conn, people["outsider"].id, code, utc_now())
    assert preview == {"project_id": room["id"], "name": "우리방", "already_member": False}
    with pytest.raises(PermissionDenied):
        projects.require_member(conn, people["outsider"].id, room["id"])
    member_view = projects.invite_preview(conn, people["member"].id, code.lower(), utc_now())
    assert member_view["already_member"] is True


def test_invite_preview_wrong_code_counts_toward_lock(conn, people, room):
    now = utc_now()
    for _ in range(accounts.MAX_FAILURES - 1):
        with pytest.raises(ValidationError):
            projects.invite_preview(conn, people["outsider"].id, "ZZZZ-ZZZZ", now)
    with pytest.raises(PermissionDenied):
        projects.invite_preview(conn, people["outsider"].id, "ZZZZ-ZZZZ", now)
