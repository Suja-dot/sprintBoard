"""B5 sprints 블록 시험: 시작일 규칙·종료일 수정·이월."""

from datetime import date

import pytest

from src import board, sprints
from src.errors import PermissionDenied, ValidationError
from src.models import MoveRequest, SprintPlan, TaskDraft
from tests.conftest import TODAY


def test_first_sprint_needs_start_date(conn, people, room):
    with pytest.raises(ValidationError, match="첫 스프린트"):
        sprints.create_sprint(
            conn, people["owner"].id, room["id"], SprintPlan(end_date=date(2026, 12, 20)), TODAY
        )


def test_next_sprint_starts_after_previous(conn, people, room, sprint):
    second = sprints.create_sprint(
        conn, people["owner"].id, room["id"], SprintPlan(end_date=date(2026, 12, 26)), TODAY
    )
    assert second["number"] == 2
    assert second["start_date"] == date(2026, 12, 13)
    assert sprints.current_sprint(conn, room["id"])["id"] == second["id"]


def test_only_owner_creates(conn, people, room):
    with pytest.raises(PermissionDenied):
        sprints.create_sprint(
            conn,
            people["member"].id,
            room["id"],
            SprintPlan(end_date=date(2026, 12, 20), start_date=TODAY),
            TODAY,
        )


def test_end_in_past_rejected(conn, people, room):
    with pytest.raises(ValidationError, match="오늘"):
        sprints.create_sprint(
            conn,
            people["owner"].id,
            room["id"],
            SprintPlan(end_date=date(2026, 12, 1), start_date=date(2026, 11, 20)),
            TODAY,
        )


def test_only_last_sprint_end_date_editable(conn, people, room, sprint):
    updated = sprints.update_end_date(conn, people["owner"].id, sprint["id"], date(2026, 12, 15))
    assert updated["end_date"] == date(2026, 12, 15)
    with pytest.raises(ValidationError):
        sprints.update_end_date(conn, people["owner"].id, sprint["id"], date(2026, 11, 30))
    sprints.create_sprint(
        conn, people["owner"].id, room["id"], SprintPlan(end_date=date(2026, 12, 30)), TODAY
    )
    with pytest.raises(PermissionDenied, match="다음 스프린트"):
        sprints.update_end_date(conn, people["owner"].id, sprint["id"], date(2026, 12, 16))


def _task(conn, people, sprint, title):
    return board.create_task(conn, people["member"].id, sprint["id"], TaskDraft(title=title))


def test_carry_over_unfinished(conn, people, room, sprint):
    member = people["member"].id
    todo = _task(conn, people, sprint, "남은 일")
    doing = _task(conn, people, sprint, "하던 일")
    doing = board.move_task(conn, member, doing["id"], MoveRequest("doing"), doing["version"])
    done = _task(conn, people, sprint, "끝난 일")
    board.move_task(conn, member, done["id"], MoveRequest("done", result="끝"), done["version"])
    trashed = _task(conn, people, sprint, "버린 일")
    board.discard_task(conn, member, trashed["id"], None, trashed["version"])

    second = sprints.create_sprint(
        conn, people["owner"].id, room["id"], SprintPlan(end_date=date(2026, 12, 26)), TODAY
    )
    new_board = board.get_board(conn, member, second["id"], TODAY)
    carried = [task["title"] for task in new_board["columns"]["todo"]["2"]]
    carried_doing = new_board["columns"]["doing"][str(member)]
    assert carried == ["남은 일"]
    assert [task["title"] for task in carried_doing] == ["하던 일"]
    assert carried_doing[0]["carried_from"] is True

    # 첫 스프린트가 끝난 다음날
    old_board = board.get_board(conn, member, sprint["id"], date(2026, 12, 13))
    assert old_board["sprint"]["editable"] is False
    assert old_board["sprint"]["past"] is True
    old_todo = old_board["columns"]["todo"]["2"]
    assert old_todo[0]["id"] == todo["id"]
    assert old_todo[0]["carried_to"] is True
    assert old_board["progress"]["total"] == 1  # 넘긴 일은 지난 진행률에서 빠진다
    history = board.task_history(conn, member, todo["id"])
    assert history[-1]["action"] == "carry"


def test_no_carry_when_turned_off(conn, people, room, sprint):
    _task(conn, people, sprint, "남은 일")
    second = sprints.create_sprint(
        conn,
        people["owner"].id,
        room["id"],
        SprintPlan(end_date=date(2026, 12, 26), carry_over=False),
        TODAY,
    )
    new_board = board.get_board(conn, people["member"].id, second["id"], TODAY)
    assert new_board["progress"]["total"] == 0


def test_running_sprint_stays_editable_until_its_end_date(conn, people, room, sprint, monkeypatch):
    """다음 스프린트를 미리 만들어 둬도, 오늘 날짜로 아직 끝나지 않은 스프린트는 지난 스프린트가
    아니다.
    """
    monkeypatch.setattr(sprints, "_clock", lambda: TODAY)
    task = _task(conn, people, sprint, "하던 일")
    sprints.create_sprint(
        conn,
        people["owner"].id,
        room["id"],
        SprintPlan(end_date=date(2026, 12, 26), carry_over=False),
        TODAY,
    )
    view = board.get_board(conn, people["member"].id, sprint["id"], TODAY)
    assert view["sprint"]["past"] is False and view["sprint"]["editable"] is True
    board.move_task(conn, people["member"].id, task["id"], MoveRequest("doing"), task["version"])


def test_past_sprint_is_read_only(conn, people, room, sprint, monkeypatch):
    # 첫 스프린트(12/1~12/12)가 끝난 다음날
    monkeypatch.setattr(sprints, "_clock", lambda: date(2026, 12, 13))
    task = _task(conn, people, sprint, "옛 일")
    sprints.create_sprint(
        conn,
        people["owner"].id,
        room["id"],
        SprintPlan(end_date=date(2026, 12, 26), carry_over=False),
        TODAY,
    )
    with pytest.raises(PermissionDenied, match="지난 스프린트"):
        board.move_task(
            conn, people["member"].id, task["id"], MoveRequest("doing"), task["version"]
        )
    with pytest.raises(PermissionDenied):
        _task(conn, people, sprint, "새 일")


def test_only_the_last_sprint_shows_end_date_field(conn, people, room, sprint, monkeypatch):
    """9차 F98: 다음 스프린트를 미리 만들면 앞 스프린트는 보드는 쓰지만 종료일은 못 바꾼다."""
    monkeypatch.setattr(sprints, "_clock", lambda: TODAY)
    second = sprints.create_sprint(
        conn,
        people["owner"].id,
        room["id"],
        SprintPlan(end_date=date(2026, 12, 26), carry_over=False),
        TODAY,
    )
    listed = board.get_board(conn, people["owner"].id, sprint["id"], TODAY)["sprints"]
    by_id = {item["id"]: item for item in listed}
    assert by_id[sprint["id"]]["editable"] is True
    assert by_id[sprint["id"]]["end_editable"] is False
    assert by_id[second["id"]]["end_editable"] is True
    with pytest.raises(PermissionDenied):
        sprints.update_end_date(conn, people["owner"].id, sprint["id"], date(2026, 12, 11))
