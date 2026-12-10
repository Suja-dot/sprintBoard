"""B6 보드 규칙 단위 시험: 입력 다듬기와 상태 전이."""

import pytest

from src import board_rules as rules
from src.errors import PermissionDenied, ValidationError
from src.models import MoveRequest

ACTOR = 1
OTHER = 2
MEMBERS = {ACTOR, OTHER}


def task(status="todo", priority=2, assignee=None, result=None):
    return {"status": status, "priority": priority, "assignee_id": assignee, "result": result}


def test_todo_to_doing_defaults_to_mover():
    updates = rules.resolve_move(task(), MoveRequest("doing"), ACTOR, MEMBERS)
    assert updates["status"] == "doing"
    assert updates["assignee_id"] == ACTOR


def test_doing_into_other_lane_assigns_that_member():
    """담당자(can_assign)는 다른 참여자에게 일을 맡길 수 있다."""
    updates = rules.resolve_move(
        task(), MoveRequest("doing", assignee_id=OTHER), ACTOR, MEMBERS, can_assign=True
    )
    assert updates["assignee_id"] == OTHER


def test_only_owner_hands_task_to_someone_else():
    """참여자는 남의 진행중 줄에 일을 넣을 수 없다(나에게 가져오거나 이미 맡은 사람 줄에서 옮기기는
    된다).
    """
    with pytest.raises(PermissionDenied, match="담당자"):
        rules.resolve_move(task(), MoveRequest("doing", assignee_id=OTHER), ACTOR, MEMBERS)
    mine = rules.resolve_move(task(), MoveRequest("doing", assignee_id=ACTOR), ACTOR, MEMBERS)
    assert mine["assignee_id"] == ACTOR
    keep = rules.resolve_move(
        task("doing", assignee=OTHER), MoveRequest("doing", assignee_id=OTHER), ACTOR, MEMBERS
    )
    assert keep["assignee_id"] == OTHER


def test_doing_keeps_assignee_when_reordered():
    updates = rules.resolve_move(
        task("doing", assignee=OTHER), MoveRequest("doing"), ACTOR, MEMBERS
    )
    assert updates["assignee_id"] == OTHER


def test_doing_assignee_must_be_member():
    with pytest.raises(ValidationError, match="참여자"):
        rules.resolve_move(task(), MoveRequest("doing", assignee_id=99), ACTOR, MEMBERS)


def test_done_requires_result():
    with pytest.raises(ValidationError, match="결과"):
        rules.resolve_move(
            task("doing", assignee=ACTOR), MoveRequest("done", result="   "), ACTOR, MEMBERS
        )


def test_done_records_result_and_completer():
    updates = rules.resolve_move(
        task("review", assignee=OTHER), MoveRequest("done", result="  배포함 "), ACTOR, MEMBERS
    )
    assert updates["result"] == "배포함"
    # 남이 대신 완료해도 하던 사람(담당자) 이름으로 완료된다 (2026-12-10 F12)
    assert updates["completed_by"] == OTHER
    assert updates["assignee_id"] == OTHER


def test_done_without_assignee_is_credited_to_the_mover():
    updates = rules.resolve_move(task("todo"), MoveRequest("done", result="끝"), ACTOR, MEMBERS)
    assert updates["completed_by"] == ACTOR


def test_back_to_todo_clears_assignee_and_result():
    updates = rules.resolve_move(
        task("done", assignee=ACTOR, result="끝"), MoveRequest("todo", priority=1), ACTOR, MEMBERS
    )
    assert updates == {
        "status": "todo",
        "priority": 1,
        "result": None,
        "completed_by": None,
        "completed_at": None,
        "assignee_id": None,
    }


def test_review_status_is_gone():
    """검증중(review) 칸은 없앴다."""
    assert rules.STATUSES == ("todo", "doing", "done")
    with pytest.raises(ValidationError):
        rules.resolve_move(task(), MoveRequest("review"), ACTOR, MEMBERS)


@pytest.mark.parametrize("bad", [0, 4, None, "1", True])
def test_priority_range(bad):
    with pytest.raises(ValidationError):
        rules.check_priority(bad)


def test_unknown_status_rejected():
    with pytest.raises(ValidationError):
        rules.resolve_move(task(), MoveRequest("archived"), ACTOR, MEMBERS)


def test_clean_title_limits():
    assert rules.clean_title("  할 일  ") == "할 일"
    with pytest.raises(ValidationError):
        rules.clean_title("   ")
    with pytest.raises(ValidationError):
        rules.clean_title("가" * (rules.MAX_TITLE + 1))
    assert rules.clean_title("가" * rules.MAX_TITLE) == "가" * rules.MAX_TITLE


def test_result_too_long_rejected():
    with pytest.raises(ValidationError):
        rules.resolve_move(
            task(), MoveRequest("done", result="a" * (rules.MAX_RESULT + 1)), ACTOR, MEMBERS
        )


@pytest.mark.parametrize("bad", [float("inf"), float("-inf"), float("nan")])
def test_non_finite_position_rejected(bad):
    with pytest.raises(ValidationError, match="위치"):
        rules.resolve_move(task(), MoveRequest("todo", position=bad), ACTOR, MEMBERS)


def test_reorder_inside_done_keeps_result_and_completer():
    done = {
        **task("done", assignee=OTHER, result="끝냄"),
        "completed_by": OTHER,
        "completed_at": "2026-12-03T10:00:00+00:00",
    }
    updates = rules.resolve_move(done, MoveRequest("done", position=0.5), ACTOR, MEMBERS)
    assert updates["result"] == "끝냄"
    assert updates["completed_by"] == OTHER
    assert updates["completed_at"] == "2026-12-03T10:00:00+00:00"


def test_new_completion_leaves_time_for_caller():
    updates = rules.resolve_move(
        task("review", assignee=OTHER), MoveRequest("done", result="r"), ACTOR, MEMBERS
    )
    assert updates["completed_at"] is None
