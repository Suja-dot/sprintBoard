"""B6 board 블록 시험: 등록·이동·이력·충돌·완료·버리기·보드 묶음."""

import pytest

from src import board, projects, sprints
from src.errors import Conflict, PermissionDenied, ValidationError
from src.models import MoveRequest, SprintPlan, TaskDraft, TaskEdit
from tests.conftest import TODAY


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
    task = board.move_task(conn, owner.id, task["id"], MoveRequest("review"), task["version"])
    history = board.task_history(conn, member.id, task["id"])
    assert [(h["action"], h["actor"], h["to_status"]) for h in history] == [
        ("create", "참여", "todo"),
        ("move", "담당", "todo"),
        ("move", "참여", "doing"),
        ("move", "담당", "review"),
    ]
    assert history[1]["to_priority"] == 1
    assert history[2]["to_assignee"] == "참여"


def test_stale_version_conflicts(conn, people, sprint):
    task = create(conn, people["member"], sprint)
    board.move_task(conn, people["owner"].id, task["id"], MoveRequest("doing"), task["version"])
    with pytest.raises(Conflict):
        board.move_task(
            conn, people["member"].id, task["id"], MoveRequest("review"), task["version"]
        )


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
    board.move_task(conn, member.id, high["id"], MoveRequest("review"), high["version"])
    view = board.get_board(conn, member.id, sprint["id"], TODAY)
    assert [t["title"] for t in view["columns"]["todo"]["2"]] == ["보통"]
    assert view["columns"]["todo"]["1"] == []
    assert [t["title"] for t in view["columns"]["review"]] == ["급함"]
    assert [t["title"] for t in view["columns"]["done"]] == ["천천히"]
    assert view["progress"] == {
        "todo": 1,
        "doing": 0,
        "review": 1,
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
    other = projects.create_project(
        conn, people["admin"].id, "옆방", "office", (people["owner"].id,)
    )
    other_sprint = sprints.create_sprint(
        conn, people["owner"].id, other["id"], SprintPlan(end_date=TODAY, start_date=TODAY), TODAY
    )
    with pytest.raises(ValidationError, match="같은 방"):
        board.carry_over(conn, people["owner"].id, sprint["id"], other_sprint["id"])
