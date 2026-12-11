"""B6 board 블록 시험: 등록·이동·이력·충돌·완료·버리기·보드 묶음."""

from datetime import date

import pytest

from src import board, projects, sprints
from src.errors import Conflict, PermissionDenied, ValidationError
from src.models import MoveRequest, SprintPlan, TaskDraft, TaskEdit
from tests.conftest import TODAY, add_member


def create(conn, user, sprint, title="할 일", priority=2):
    return board.create_task(conn, user.id, sprint["id"], TaskDraft(title=title, priority=priority))


def test_direct_task_requester_is_creator(conn, people, sprint):
    task = create(conn, people["member"], sprint, "직접 등록")
    assert task["requester"] == {"kind": "user", "id": people["member"].id, "name": "참여"}
    assert task["status"] == "todo"


def test_title_validation(conn, people, sprint):
    with pytest.raises(ValidationError):
        create(conn, people["member"], sprint, "  ")
    with pytest.raises(ValidationError):
        create(conn, people["member"], sprint, "가" * 101)


def test_outsider_cannot_create(conn, people, sprint):
    with pytest.raises(PermissionDenied):
        create(conn, people["outsider"], sprint)


def test_every_move_recorded_with_mover(conn, people, sprint):
    owner, member = people["owner"], people["member"]
    task = create(conn, member, sprint)
    task = board.move_task(
        conn, owner.id, task["id"], MoveRequest("todo", priority=1), task["version"]
    )
    task = board.move_task(conn, member.id, task["id"], MoveRequest("doing"), task["version"])
    task = board.move_task(
        conn, owner.id, task["id"], MoveRequest("done", result="끝"), task["version"]
    )
    history = board.task_history(conn, member.id, task["id"])
    assert [(h["action"], h["actor"], h["to_status"]) for h in history] == [
        ("create", "참여", "todo"),
        ("move", "담당", "todo"),
        ("move", "참여", "doing"),
        ("move", "담당", "done"),
    ]
    assert history[1]["to_priority"] == 1
    assert history[2]["to_assignee"] == "참여"


def test_stale_version_conflicts(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    board.move_task(conn, people["owner"].id, task["id"], MoveRequest("doing"), task["version"])
    with pytest.raises(Conflict):
        board.move_task(conn, people["member"].id, task["id"], MoveRequest("todo"), task["version"])


def test_doing_shows_assignee_and_lane(conn, people, sprint):
    task = create(conn, people["owner"], sprint)
    board.move_task(
        conn,
        people["owner"].id,
        task["id"],
        MoveRequest("doing", assignee_id=people["member"].id),
        task["version"],
    )
    view = board.get_board(conn, people["owner"].id, sprint["id"], TODAY)
    lane = view["columns"]["doing"][str(people["member"].id)]
    assert lane[0]["assignee"]["name"] == "참여"
    members = {member["name"]: member for member in view["members"]}
    assert members["참여"]["working"] is True
    assert members["참여"]["doing_count"] == 1
    assert members["담당"]["working"] is False


def test_admin_outside_room_only_watches(conn, people, sprint):
    # 과제 진행은 그 방 참여자만: 참여자가 아닌 관리자는 보드를 볼 수만 있다
    admin = people["admin"]
    task = create(conn, people["member"], sprint)
    with pytest.raises(PermissionDenied, match="참여자"):
        board.move_task(conn, admin.id, task["id"], MoveRequest("doing"), task["version"])
    with pytest.raises(PermissionDenied, match="참여자"):
        create(conn, admin, sprint)
    view = board.get_board(conn, admin.id, sprint["id"], TODAY)
    assert view["me"]["role"] == "admin"
    assert view["me"]["participant"] is False
    assert admin.id not in projects.approved_member_ids(conn, sprint["project_id"])


def test_admin_works_after_joining(conn, people, sprint):
    admin = people["admin"]
    add_member(conn, admin.id, sprint["project_id"], admin.id)  # 관리자도 코드로 참여한다
    task = create(conn, people["member"], sprint)
    moved = board.move_task(conn, admin.id, task["id"], MoveRequest("doing"), task["version"])
    assert moved["assignee"]["id"] == admin.id
    view = board.get_board(conn, admin.id, sprint["id"], TODAY)
    assert view["me"]["participant"] is True
    assert projects.can_manage(conn, admin.id, sprint["project_id"])  # 관리자 권한은 그대로


def test_admin_assigning_someone_else_needs_to_join(conn, people, sprint):
    admin, member = people["admin"], people["member"]
    task = create(conn, member, sprint)
    with pytest.raises(PermissionDenied):
        board.move_task(
            conn, admin.id, task["id"], MoveRequest("doing", assignee_id=member.id), task["version"]
        )


def test_owner_creating_sprint_carries_over_without_admin_joining(conn, people, sprint):
    create(conn, people["member"], sprint)
    plan = SprintPlan(end_date=date(2026, 12, 30))
    created = sprints.create_sprint(conn, people["admin"].id, sprint["project_id"], plan, TODAY)
    view = board.get_board(conn, people["owner"].id, created["id"], TODAY)
    assert sum(len(tasks) for tasks in view["columns"]["todo"].values()) == 1


def test_non_admin_outsider_cannot_be_assignee(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    with pytest.raises(ValidationError, match="승인된 참여자"):
        board.move_task(
            conn,
            people["owner"].id,
            task["id"],
            MoveRequest("doing", assignee_id=people["outsider"].id),
            task["version"],
        )


def test_done_by_someone_else_is_credited_to_the_assignee(conn, people, sprint):
    """진행중인 일을 다른 사람이 대신 완료로 옮기면 맡아 하던 사람 이름으로 완료되고, 옮긴 사람은
    이력에 남는다 (2026-12-10 F12)."""
    task = create(conn, people["member"], sprint)
    task = board.move_task(
        conn, people["member"].id, task["id"], MoveRequest("doing"), task["version"]
    )
    done = board.move_task(
        conn,
        people["owner"].id,
        task["id"],
        MoveRequest("done", result="대신 옮김"),
        task["version"],
    )
    assert done["completed_by"]["name"] == "참여"
    last = board.task_history(conn, people["member"].id, task["id"])[-1]
    assert last["actor"] == "담당"


def test_done_needs_result_and_records_completer(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    with pytest.raises(ValidationError):
        board.move_task(conn, people["member"].id, task["id"], MoveRequest("done"), task["version"])
    done = board.move_task(
        conn,
        people["owner"].id,
        task["id"],
        MoveRequest("done", result="한 줄 결과"),
        task["version"],
    )
    assert done["result"] == "한 줄 결과"
    assert done["completed_by"]["name"] == "담당"
    assert done["completed_at"]
    history = board.task_history(conn, people["member"].id, task["id"])
    assert history[-1]["detail"] == "한 줄 결과"


def test_discard_and_restore(conn, people, sprint):
    task = create(conn, people["member"], sprint, "낡은 일")
    board.discard_task(conn, people["owner"].id, task["id"], "필요 없어짐", task["version"])
    view = board.get_board(conn, people["member"].id, sprint["id"], TODAY)
    assert view["trash_count"] == 1
    assert view["progress"]["total"] == 0
    trash = board.list_trash(conn, people["member"].id, sprint["id"])
    assert trash[0]["discarded_by"]["name"] == "담당"
    assert trash[0]["discard_reason"] == "필요 없어짐"
    with pytest.raises(ValidationError, match="쓰레기통"):
        board.move_task(conn, people["member"].id, task["id"], MoveRequest("doing"), None)
    restored = board.restore_task(conn, people["member"].id, task["id"])
    assert restored["status"] == "todo"
    assert restored["discarded_by"] is None
    actions = [h["action"] for h in board.task_history(conn, people["member"].id, task["id"])]
    assert actions == ["create", "discard", "restore"]


def test_empty_trash_is_for_managers_and_keeps_report_counts(conn, people, sprint):
    from src import report

    kept = create(conn, people["member"], sprint, "남길 일")
    for title in ("버릴 일 1", "버릴 일 2"):
        task = create(conn, people["member"], sprint, title)
        board.discard_task(conn, people["member"].id, task["id"], None, task["version"])
    with pytest.raises(PermissionDenied):
        board.empty_trash(conn, people["member"].id, sprint["id"])
    first = board.get_board(conn, people["member"].id, sprint["id"], TODAY)
    assert first["trash_emptied_at"] is None
    assert board.empty_trash(conn, people["owner"].id, sprint["id"]) == 2
    view = board.get_board(conn, people["member"].id, sprint["id"], TODAY)
    assert view["version"] > first["version"]
    assert view["trash_emptied_at"] is not None  # 청소부가 이 값이 바뀌면 걸어 온다 (F47)
    assert view["trash_count"] == 0
    assert board.list_trash(conn, people["member"].id, sprint["id"]) == []
    purged = conn.execute("SELECT id FROM tasks WHERE purged_at IS NOT NULL").fetchall()
    assert len(purged) == 2
    with pytest.raises(ValidationError, match="비운 쓰레기통"):
        board.restore_task(conn, people["owner"].id, purged[0]["id"])
    # 정리 리포트의 '버린 일' 수는 비운 뒤에도 그대로다
    stats = report.build_report(conn, people["member"].id, sprint["id"], TODAY)["stats"]
    assert next(row["now"] for row in stats if row["key"] == "discarded") == 2
    assert board.empty_trash(conn, people["owner"].id, sprint["id"]) == 0
    assert kept["id"] not in {row["id"] for row in purged}


def test_edit_task(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    edited = board.edit_task(
        conn,
        people["owner"].id,
        task["id"],
        TaskEdit(version=task["version"], title="새 제목", description="설명"),
    )
    assert edited["title"] == "새 제목"
    assert edited["description"] == "설명"
    with pytest.raises(Conflict):
        board.edit_task(
            conn, people["owner"].id, task["id"], TaskEdit(version=task["version"], title="또")
        )


def test_board_groups_columns_and_progress(conn, people, sprint):
    member = people["member"]
    high = create(conn, member, sprint, "급함", 1)
    create(conn, member, sprint, "보통", 2)
    low = create(conn, member, sprint, "천천히", 3)
    board.move_task(conn, member.id, low["id"], MoveRequest("done", result="끝"), low["version"])
    board.move_task(conn, member.id, high["id"], MoveRequest("doing"), high["version"])
    view = board.get_board(conn, member.id, sprint["id"], TODAY)
    assert [t["title"] for t in view["columns"]["todo"]["2"]] == ["보통"]
    assert view["columns"]["todo"]["1"] == []
    assert set(view["columns"]) == {"todo", "doing", "done"}  # 검증중 칸은 없다
    assert [t["title"] for t in view["columns"]["doing"][str(member.id)]] == ["급함"]
    assert [t["title"] for t in view["columns"]["done"]] == ["천천히"]
    assert view["progress"] == {
        "todo": 1,
        "doing": 1,
        "done": 1,
        "total": 3,
        "percent": 33,
    }
    assert view["sprint"]["dday"] == "D-8"
    assert view["sprint"]["editable"] is True


def test_version_bumps_on_change(conn, people, room, sprint):
    before = board.board_version(conn, people["member"].id, room["id"])
    create(conn, people["member"], sprint)
    assert board.board_version(conn, people["member"].id, room["id"]) == before + 1


def test_position_given_by_drop(conn, people, sprint):
    first = create(conn, people["member"], sprint, "첫째")
    second = create(conn, people["member"], sprint, "둘째")
    board.move_task(
        conn,
        people["member"].id,
        second["id"],
        MoveRequest("todo", position=first["position"] - 1),
        second["version"],
    )
    view = board.get_board(conn, people["member"].id, sprint["id"], TODAY)
    assert [t["title"] for t in view["columns"]["todo"]["2"]] == ["둘째", "첫째"]


def test_empty_board_for_room_without_sprint(conn, people, room):
    view = board.empty_board(conn, people["member"].id, room["id"])
    assert view["sprint"] is None
    assert view["progress"]["total"] == 0
    assert {m["name"] for m in view["members"]} == {"담당", "참여"}


def test_edit_history_names_changed_fields_only(conn, people, sprint):
    task = create(conn, people["member"], sprint, "제목")
    task = board.edit_task(
        conn,
        people["owner"].id,
        task["id"],
        TaskEdit(version=task["version"], title="제목", description="새 설명"),
    )
    with pytest.raises(ValidationError, match="바뀐 내용"):
        board.edit_task(
            conn,
            people["owner"].id,
            task["id"],
            TaskEdit(version=task["version"], title="제목", description="새 설명"),
        )
    board.edit_task(
        conn,
        people["owner"].id,
        task["id"],
        TaskEdit(version=task["version"], title="새 제목", description="또 설명"),
    )
    details = [
        h["detail"]
        for h in board.task_history(conn, people["member"].id, task["id"])
        if h["action"] == "edit"
    ]
    assert details == ["설명 수정", "제목·설명 수정"]


def test_reorder_inside_done_keeps_completion(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    done = board.move_task(
        conn,
        people["member"].id,
        task["id"],
        MoveRequest("done", result="처음 결과"),
        task["version"],
    )
    moved = board.move_task(
        conn, people["owner"].id, task["id"], MoveRequest("done", position=0.1), done["version"]
    )
    assert moved["result"] == "처음 결과"
    assert moved["completed_by"]["name"] == "참여"
    assert moved["completed_at"] == done["completed_at"]
    assert board.task_history(conn, people["member"].id, task["id"])[-1]["detail"] is None


def test_carry_over_rejects_other_room(conn, people, room, sprint):
    other = projects.create_project(conn, people["admin"].id, "옆방", (people["owner"].id,))
    other_sprint = sprints.create_sprint(
        conn, people["owner"].id, other["id"], SprintPlan(end_date=TODAY, start_date=TODAY), TODAY
    )
    with pytest.raises(ValidationError, match="같은 방"):
        board.carry_over(conn, people["owner"].id, sprint["id"], other_sprint["id"])
