"""B6 보드의 순수 규칙: 입력 다듬기, 상태 전이, 진행률."""

import math
from collections.abc import Iterable

from src.errors import PermissionDenied, ValidationError
from src.models import PRIORITY_HIGH, PRIORITY_LOW, MoveRequest

STATUS_TODO = "todo"
STATUS_DOING = "doing"
STATUS_DONE = "done"
# 해야할일 → 진행중 → 완료 (예전 판의 검증중(review)은 없앴고, 남아 있던 일은 진행중으로 옮겼다)
STATUSES = (STATUS_TODO, STATUS_DOING, STATUS_DONE)
MAX_TITLE = 100
MAX_DESCRIPTION = 1000
MAX_RESULT = 500
MAX_DISCARD_REASON = 200
PERCENT = 100


def clean_title(title: str | None) -> str:
    cleaned = (title or "").strip()
    if not cleaned:
        raise ValidationError("할 일 제목을 적어 주세요.")
    if len(cleaned) > MAX_TITLE:
        raise ValidationError(f"제목은 {MAX_TITLE}자까지 적을 수 있어요.")
    return cleaned


def clean_optional_text(text: str | None, limit: int, label: str) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) > limit:
        raise ValidationError(f"{label}은(는) {limit}자까지 적을 수 있어요.")
    return cleaned


def check_priority(priority: int | None) -> int:
    # bool 은 int 의 하위형이라 True 가 1(높음)로 들어오지 않게 따로 막는다.
    if (
        not isinstance(priority, int)
        or isinstance(priority, bool)
        or not PRIORITY_HIGH <= priority <= PRIORITY_LOW
    ):
        raise ValidationError("우선순위는 1(높음)·2(보통)·3(낮음) 중 하나예요.")
    return priority


def check_status(status: str | None) -> str:
    if status not in STATUSES:
        raise ValidationError("todo·doing·done 중 하나로 옮겨 주세요.")
    return status


ASSIGN_OTHERS_MSG = "다른 사람에게 일을 맡기는 건 교실 담당자만 할 수 있어요."


def _doing_assignee(
    task: dict, req: MoveRequest, actor_id: int, member_ids: set[int], can_assign: bool
) -> int:
    if req.assignee_id is not None:
        assignee = req.assignee_id
    elif task["status"] == STATUS_DOING and task["assignee_id"]:
        assignee = task["assignee_id"]
    else:
        assignee = actor_id  # 기본은 가져간 사람이 맡는다 (F11)
    if assignee not in member_ids:
        raise ValidationError("담당자는 이 방의 승인된 참여자여야 해요.")
    # 내가 가져가거나 지금 맡은 사람 줄 안에서 옮기는 건 누구나, 다른 사람에게 맡기는 건 담당자만
    if assignee not in (actor_id, task["assignee_id"]) and not can_assign:
        raise PermissionDenied(ASSIGN_OTHERS_MSG)
    return assignee


def check_position(position: float | None) -> float | None:
    """놓은 자리 값. 무한대·NaN 이 들어가면 그 방 보드 응답이 깨지므로 막는다."""
    if position is not None and not math.isfinite(position):
        raise ValidationError("놓은 위치 값이 올바르지 않아요.")
    return position


def _done_fields(task: dict, req: MoveRequest, actor_id: int) -> dict:
    result = clean_optional_text(req.result, MAX_RESULT, "결과")
    if task["status"] == STATUS_DONE and not result:
        # 완료 칸 안에서 순서만 바꾸면 결과·완료자·완료 시각을 그대로 둔다.
        return {
            "result": task["result"],
            "completed_by": task["completed_by"],
            "completed_at": task["completed_at"],
        }
    if not result:
        raise ValidationError("완료하려면 결과를 한 줄이라도 적어 주세요.")
    # 완료한 사람은 그 일을 맡아 하던 사람이다. 다른 사람이 대신 완료 칸에 옮겨도 맡은 사람
    # 이름으로 남고(옮긴 사람은 이력에), 맡은 사람 없이 바로 완료하면 옮긴 사람 (2026-12-10 F12)
    return {
        "result": result,
        "completed_by": task["assignee_id"] or actor_id,
        "completed_at": None,
    }


def resolve_move(
    task: dict, req: MoveRequest, actor_id: int, member_ids: set[int], can_assign: bool = False
) -> dict:
    """옮긴 뒤 바뀔 열 값들. 완료 결과·담당자 같은 규칙을 여기서 강제한다.

    can_assign: 교실 담당자(관리자)라 다른 참여자에게 일을 맡길 수 있다.
    completed_at 이 None 이면 호출한 쪽이 지금 시각을 넣는다(새로 완료한 경우).
    """
    to_status = check_status(req.to_status)
    check_position(req.position)
    priority = check_priority(req.priority if req.priority is not None else task["priority"])
    updates: dict = {
        "status": to_status,
        "priority": priority,
        "result": None,
        "completed_by": None,
        "completed_at": None,
    }
    if to_status == STATUS_TODO:
        updates["assignee_id"] = None
    elif to_status == STATUS_DOING:
        updates["assignee_id"] = _doing_assignee(task, req, actor_id, member_ids, can_assign)
    else:
        updates["assignee_id"] = task["assignee_id"] or actor_id
    if to_status == STATUS_DONE:
        updates.update(_done_fields(task, req, actor_id))
    return updates


def is_counted(task: dict) -> bool:
    """진행률에 넣는 일: 버리지 않았고 다음 스프린트로 넘기지 않은 것."""
    return not task.get("discarded_at") and not task.get("carried_to_id")


def progress(tasks: Iterable[dict]) -> dict:
    counts = dict.fromkeys(STATUSES, 0)
    for task in tasks:
        if is_counted(task):
            counts[task["status"]] += 1
    total = sum(counts.values())
    percent = round(counts[STATUS_DONE] * PERCENT / total) if total else 0
    return {**counts, "total": total, "percent": percent}
