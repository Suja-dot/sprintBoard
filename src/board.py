"""B6 board: 포스트잇 등록·수정·이동·버리기·되살리기·이월, 이력, 보드 묶음."""

import sqlite3
from datetime import date

from src import board_rules as rules
from src import coins, presence
from src.accounts import get_user
from src.db import transaction, utc_now_iso
from src.errors import Conflict, NotFound, PermissionDenied, ValidationError
from src.models import PRIORITY_HIGH, PRIORITY_LOW, MoveRequest, TaskDraft, TaskEdit
from src.projects import (
    approved_member_ids,
    bump_version,
    can_manage,
    get_project,
    is_participant,
    mark_board_seen,
    require_member,
    require_owner,
    require_participant,
)
from src.sprints import get_sprint, is_editable, list_sprints, sprint_json
from src.sprints import today as sprint_today

POSITION_STEP = 1.0
MAX_BULK_TASKS = 50
CONFLICT_MSG = "다른 분이 먼저 바꿨어요. 보드를 새로 불러올게요."
PAST_SPRINT_MSG = "지난 스프린트는 볼 수만 있어요."
REQUESTER_ALL = "all"
REQUESTER_USER = "user"

TASK_SELECT = (
    "SELECT t.*, s.project_id,"
    " ru.display_name AS requester_name, au.display_name AS assignee_name,"
    " cu.display_name AS completed_by_name, du.display_name AS discarded_by_name,"
    " mu.display_name AS created_by_name,"
    " (SELECT COUNT(*) FROM task_comments c WHERE c.task_id = t.id) AS comment_count"
    " FROM tasks t JOIN sprints s ON s.id = t.sprint_id"
    " LEFT JOIN users ru ON ru.id = t.requester_id"
    " LEFT JOIN users au ON au.id = t.assignee_id"
    " LEFT JOIN users cu ON cu.id = t.completed_by"
    " LEFT JOIN users du ON du.id = t.discarded_by"
    " LEFT JOIN users mu ON mu.id = t.created_by"
)


def _person(user_id: int | None, name: str | None) -> dict | None:
    return {"id": user_id, "name": name} if user_id else None


def task_view(row: dict) -> dict:
    if row["requester_kind"] == REQUESTER_ALL:
        requester = {"kind": REQUESTER_ALL, "name": "ALL"}
    else:
        requester = {
            "kind": REQUESTER_USER,
            "id": row["requester_id"],
            "name": row["requester_name"],
        }
    return {
        "id": row["id"],
        "sprint_id": row["sprint_id"],
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "priority": row["priority"],
        "position": row["position"],
        "requester": requester,
        "assignee": _person(row["assignee_id"], row["assignee_name"]),
        "result": row["result"],
        "completed_by": _person(row["completed_by"], row["completed_by_name"]),
        "completed_at": row["completed_at"],
        "created_at": row["created_at"],
        "created_by": _person(row["created_by"], row["created_by_name"]),
        "discarded_by": _person(row["discarded_by"], row["discarded_by_name"]),
        "discarded_at": row["discarded_at"],
        "discard_reason": row["discard_reason"],
        "carried_to": bool(row["carried_to_id"]),
        "carried_from": bool(row["carried_from_id"]),
        "from_minutes": bool(row["minutes_id"]),
        "comment_count": row["comment_count"],
        "version": row["version"],
    }


def _load_task(conn: sqlite3.Connection, task_id: int) -> dict:
    row = conn.execute(f"{TASK_SELECT} WHERE t.id = ?", (task_id,)).fetchone()  # noqa: S608
    if row is None:
        raise NotFound("할 일을 찾을 수 없어요.")
    return dict(row)


def _require_editable_sprint(
    conn: sqlite3.Connection, actor_id: int, sprint_id: int, *, participant: bool = True
) -> dict:
    """할 일을 바꿀 수 있는 스프린트. 할 일을 붙이고 옮기는 건 그 방 참여자만 한다(participant).
    새 스프린트로 일을 넘기는 이월은 스프린트를 만든 담당자·관리자 권한으로 이미 검사했다."""
    sprint = get_sprint(conn, sprint_id)
    if participant:
        require_participant(conn, actor_id, sprint["project_id"])
    else:
        require_member(conn, actor_id, sprint["project_id"])
    if not is_editable(sprint, list_sprints(conn, sprint["project_id"]), sprint_today()):
        raise PermissionDenied(PAST_SPRINT_MSG)
    return sprint


# 다른 블록(댓글 B14)이 쓰는 이름
load_task = _load_task
require_editable_sprint = _require_editable_sprint


def _require_live_task(
    conn: sqlite3.Connection, actor_id: int, task_id: int, version: int | None
) -> dict:
    """옮기거나 고칠 수 있는 일: 지금 스프린트에 있고, 버리지 않았고, 이월되지 않았고, 최신 버전."""
    task = _load_task(conn, task_id)
    _require_editable_sprint(conn, actor_id, task["sprint_id"])
    if task["discarded_at"]:
        raise ValidationError("쓰레기통에 있는 일이에요. 먼저 되살려 주세요.")
    if task["carried_to_id"]:
        raise ValidationError("다음 스프린트로 넘어간 일이에요.")
    if version is not None and version != task["version"]:
        raise Conflict(CONFLICT_MSG)
    return task


def _next_position(conn: sqlite3.Connection, sprint_id: int) -> float:
    row = conn.execute(
        "SELECT MAX(position) AS top FROM tasks WHERE sprint_id = ?", (sprint_id,)
    ).fetchone()
    return (row["top"] or 0.0) + POSITION_STEP


def _record(
    conn: sqlite3.Connection, task_id: int, actor_id: int, action: str, change: dict
) -> None:
    conn.execute(
        "INSERT INTO task_history (task_id, actor_id, action, from_status, to_status,"
        " from_priority, to_priority, from_assignee, to_assignee, detail, at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            task_id,
            actor_id,
            action,
            change.get("from_status"),
            change.get("to_status"),
            change.get("from_priority"),
            change.get("to_priority"),
            change.get("from_assignee"),
            change.get("to_assignee"),
            change.get("detail"),
            utc_now_iso(),
        ),
    )


def _insert_task(conn: sqlite3.Connection, sprint_id: int, actor_id: int, fields: dict) -> int:
    columns = ("sprint_id", "created_by", "created_at", "position", *fields.keys())
    values = (sprint_id, actor_id, utc_now_iso(), _next_position(conn, sprint_id), *fields.values())
    placeholders = ", ".join("?" for _ in columns)
    # 열 이름은 이 모듈이 정한 키뿐이다(사용자 입력 아님).
    cursor = conn.execute(
        f"INSERT INTO tasks ({', '.join(columns)}) VALUES ({placeholders})",  # noqa: S608
        values,
    )
    return cursor.lastrowid


def create_task(conn: sqlite3.Connection, actor_id: int, sprint_id: int, draft: TaskDraft) -> dict:
    if draft.requester not in (REQUESTER_USER, REQUESTER_ALL):
        raise ValidationError("요청자 종류가 올바르지 않아요.")
    fields = {
        "title": rules.clean_title(draft.title),
        "description": rules.clean_optional_text(draft.description, rules.MAX_DESCRIPTION, "설명"),
        "priority": rules.check_priority(draft.priority),
        "status": rules.STATUS_TODO,
        "requester_kind": draft.requester,
        "requester_id": actor_id if draft.requester == REQUESTER_USER else None,
        "minutes_id": draft.minutes_id,
    }
    with transaction(conn):
        sprint = _require_editable_sprint(conn, actor_id, sprint_id)
        task_id = _insert_task(conn, sprint_id, actor_id, fields)
        _record(
            conn,
            task_id,
            actor_id,
            "create",
            {
                "to_status": rules.STATUS_TODO,
                "to_priority": fields["priority"],
                "detail": "회의록에서 등록" if draft.minutes_id else None,
            },
        )
        # 다 붙였으니 화이트보드 앞에서 쓰던 모습도 거둔다
        presence.stop_writing(conn, actor_id, sprint["project_id"], presence.SPOT_TASK)
        bump_version(conn, sprint["project_id"])
    return task_view(_load_task(conn, task_id))


def create_tasks(
    conn: sqlite3.Connection, actor_id: int, sprint_id: int, drafts: list[TaskDraft]
) -> list[dict]:
    """여러 할 일을 한꺼번에 붙인다 (막 적은 글을 AI 로 정리한 목록). 하나라도 틀리면 하나도 붙이지
    않는다.
    """
    if not drafts:
        raise ValidationError("붙일 할 일을 하나 이상 골라 주세요.")
    if len(drafts) > MAX_BULK_TASKS:
        raise ValidationError(f"한 번에 {MAX_BULK_TASKS}개까지 붙일 수 있어요.")
    with transaction(conn):
        return [create_task(conn, actor_id, sprint_id, draft) for draft in drafts]


def _update_task(conn: sqlite3.Connection, task_id: int, updates: dict) -> None:
    assignments = ", ".join(f"{column} = ?" for column in updates)
    conn.execute(
        f"UPDATE tasks SET {assignments}, version = version + 1 WHERE id = ?",  # noqa: S608
        (*updates.values(), task_id),
    )


EDIT_LABELS = {"title": "제목", "description": "설명"}


def _changed_text(task: dict, edit: TaskEdit) -> dict:
    """실제로 바뀐 글만. 화면은 저장할 때 제목·설명을 함께 보내므로 같은 값은 뺀다."""
    candidates = {}
    if edit.title is not None:
        candidates["title"] = rules.clean_title(edit.title)
    if edit.description is not None:
        candidates["description"] = rules.clean_optional_text(
            edit.description, rules.MAX_DESCRIPTION, "설명"
        )
    return {field: value for field, value in candidates.items() if value != task[field]}


def edit_task(conn: sqlite3.Connection, actor_id: int, task_id: int, edit: TaskEdit) -> dict:
    with transaction(conn):
        task = _require_live_task(conn, actor_id, task_id, edit.version)
        updates = _changed_text(task, edit)
        if not updates:
            raise ValidationError("바뀐 내용이 없어요.")
        _update_task(conn, task_id, updates)
        detail = "·".join(EDIT_LABELS[field] for field in updates) + " 수정"
        _record(conn, task_id, actor_id, "edit", {"detail": detail})
        bump_version(conn, task["project_id"])
    return task_view(_load_task(conn, task_id))


def _move_detail(task: dict, updates: dict) -> str | None:
    if updates["status"] == rules.STATUS_DONE:
        # 완료 칸 안에서 순서만 바꾼 경우는 결과를 다시 적지 않는다.
        return None if updates["result"] == task["result"] else updates["result"]
    if task["status"] == rules.STATUS_DONE and task["result"]:
        return f"이전 결과: {task['result']}"
    return None


def move_task(
    conn: sqlite3.Connection, actor_id: int, task_id: int, req: MoveRequest, version: int
) -> dict:
    with transaction(conn):
        task = _require_live_task(conn, actor_id, task_id, version)
        member_ids = approved_member_ids(conn, task["project_id"])
        updates = rules.resolve_move(
            task,
            req,
            actor_id,
            member_ids,
            can_assign=can_manage(conn, actor_id, task["project_id"]),
        )
        if updates["status"] == rules.STATUS_DONE and updates["completed_at"] is None:
            updates["completed_at"] = utc_now_iso()
        updates["position"] = (
            req.position if req.position is not None else _next_position(conn, task["sprint_id"])
        )
        _update_task(conn, task_id, updates)
        if updates["status"] == rules.STATUS_DONE and task["status"] != rules.STATUS_DONE:
            # 새로 완료했으면 완료한 사람(맡아 하던 사람)에게 우선순위별 코인 (이 일로 이미 받았으면
            # 주지 않는다)
            coins.award_task_done(
                conn,
                updates["completed_by"],
                task_id,
                coins.task_done_amount(updates["priority"]),
            )
        _record(
            conn,
            task_id,
            actor_id,
            "move",
            {
                "from_status": task["status"],
                "to_status": updates["status"],
                "from_priority": task["priority"],
                "to_priority": updates["priority"],
                "from_assignee": task["assignee_id"],
                "to_assignee": updates["assignee_id"],
                "detail": _move_detail(task, updates),
            },
        )
        bump_version(conn, task["project_id"])
    return task_view(_load_task(conn, task_id))


def discard_task(
    conn: sqlite3.Connection, actor_id: int, task_id: int, reason: str | None, version: int
) -> dict:
    cleaned = rules.clean_optional_text(reason, rules.MAX_DISCARD_REASON, "버리는 이유")
    with transaction(conn):
        task = _require_live_task(conn, actor_id, task_id, version)
        _update_task(
            conn,
            task_id,
            {
                "discarded_by": actor_id,
                "discarded_at": utc_now_iso(),
                "discard_reason": cleaned or None,
            },
        )
        _record(
            conn,
            task_id,
            actor_id,
            "discard",
            {"from_status": task["status"], "detail": cleaned or None},
        )
        bump_version(conn, task["project_id"])
    return task_view(_load_task(conn, task_id))


def restore_task(conn: sqlite3.Connection, actor_id: int, task_id: int) -> dict:
    with transaction(conn):
        task = _load_task(conn, task_id)
        _require_editable_sprint(conn, actor_id, task["sprint_id"])
        if not task["discarded_at"]:
            raise ValidationError("쓰레기통에 있는 일이 아니에요.")
        if task["purged_at"]:
            raise ValidationError("비운 쓰레기통의 일은 되살릴 수 없어요.")
        _update_task(
            conn,
            task_id,
            {
                "discarded_by": None,
                "discarded_at": None,
                "discard_reason": None,
                "status": rules.STATUS_TODO,
                "assignee_id": None,
                "result": None,
                "completed_by": None,
                "completed_at": None,
                "position": _next_position(conn, task["sprint_id"]),
            },
        )
        _record(
            conn,
            task_id,
            actor_id,
            "restore",
            {"from_status": task["status"], "to_status": rules.STATUS_TODO},
        )
        bump_version(conn, task["project_id"])
    return task_view(_load_task(conn, task_id))


def _copy_for_carry(task: dict) -> dict:
    return {
        key: task[key]
        for key in (
            "title",
            "description",
            "status",
            "priority",
            "requester_kind",
            "requester_id",
            "assignee_id",
            "minutes_id",
        )
    }


def carry_over(
    conn: sqlite3.Connection, actor_id: int, from_sprint_id: int, to_sprint_id: int
) -> int:
    """끝나지 않은 일을 새 스프린트에 복사하고 원래 일에 이어진 곳을 남긴다. 옮긴 수를 돌려준다."""
    with transaction(conn):
        target = _require_editable_sprint(conn, actor_id, to_sprint_id, participant=False)
        if get_sprint(conn, from_sprint_id)["project_id"] != target["project_id"]:
            raise ValidationError("같은 방의 스프린트끼리만 넘길 수 있어요.")
        rows = conn.execute(
            "SELECT * FROM tasks WHERE sprint_id = ? AND status != ? AND discarded_at IS NULL"
            " AND carried_to_id IS NULL ORDER BY position",
            (from_sprint_id, rules.STATUS_DONE),
        ).fetchall()
        to_number = target["number"]
        for row in rows:
            task = dict(row)
            new_id = _insert_task(
                conn,
                to_sprint_id,
                task["created_by"],
                {**_copy_for_carry(task), "carried_from_id": task["id"]},
            )
            conn.execute("UPDATE tasks SET carried_to_id = ? WHERE id = ?", (new_id, task["id"]))
            _record(
                conn, task["id"], actor_id, "carry", {"detail": f"스프린트 {to_number}(으)로 넘김"}
            )
            _record(
                conn,
                new_id,
                actor_id,
                "carry",
                {"to_status": task["status"], "detail": "지난 스프린트에서 넘어옴"},
            )
    return len(rows)


HISTORY_SELECT = (
    "SELECT h.*, a.display_name AS actor_name, fa.display_name AS from_assignee_name,"
    " ta.display_name AS to_assignee_name FROM task_history h"
    " JOIN users a ON a.id = h.actor_id"
    " LEFT JOIN users fa ON fa.id = h.from_assignee"
    " LEFT JOIN users ta ON ta.id = h.to_assignee"
)


def task_history(conn: sqlite3.Connection, actor_id: int, task_id: int) -> list[dict]:
    task = _load_task(conn, task_id)
    require_member(conn, actor_id, task["project_id"])
    rows = conn.execute(
        f"{HISTORY_SELECT} WHERE h.task_id = ? ORDER BY h.id",  # noqa: S608
        (task_id,),
    ).fetchall()
    return [
        {
            "action": row["action"],
            "actor": row["actor_name"],
            "at": row["at"],
            "from_status": row["from_status"],
            "to_status": row["to_status"],
            "from_priority": row["from_priority"],
            "to_priority": row["to_priority"],
            "from_assignee": row["from_assignee_name"],
            "to_assignee": row["to_assignee_name"],
            "detail": row["detail"],
        }
        for row in rows
    ]


def sprint_tasks(conn: sqlite3.Connection, sprint_id: int) -> list[dict]:
    rows = conn.execute(
        f"{TASK_SELECT} WHERE t.sprint_id = ? ORDER BY t.position",  # noqa: S608
        (sprint_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def group_columns(tasks: list[dict], member_ids: list[int]) -> dict:
    """칸·줄별 묶음. 해야할일은 우선순위 줄, 진행중은 담당자 줄 (F7, F11), 완료는 한 줄."""
    todo = {str(priority): [] for priority in range(PRIORITY_HIGH, PRIORITY_LOW + 1)}
    doing = {str(member_id): [] for member_id in member_ids}
    columns = {"todo": todo, "doing": doing, "done": []}
    for task in tasks:
        view = task_view(task)
        if task["status"] == rules.STATUS_TODO:
            todo[str(task["priority"])].append(view)
        elif task["status"] == rules.STATUS_DOING:
            doing.setdefault(str(task["assignee_id"]), []).append(view)
        else:
            columns[task["status"]].append(view)
    return columns


def _members(conn: sqlite3.Connection, project_id: int, tasks: list[dict]) -> list[dict]:
    rows = conn.execute(
        "SELECT u.id, u.display_name AS name, m.role FROM memberships m"
        " JOIN users u ON u.id = m.user_id WHERE m.project_id = ? AND m.status = 'approved'"
        " AND u.is_active = 1 ORDER BY m.role DESC, u.display_name",
        (project_id,),
    ).fetchall()
    doing_counts: dict[int, int] = {}
    for task in tasks:
        if task["status"] == rules.STATUS_DOING and rules.is_counted(task):
            doing_counts[task["assignee_id"]] = doing_counts.get(task["assignee_id"], 0) + 1
    return [
        {
            "id": row["id"],
            "name": row["name"],
            "role": row["role"],
            "doing_count": doing_counts.get(row["id"], 0),
            "working": doing_counts.get(row["id"], 0) > 0,
        }
        for row in rows
    ]


def _board_payload(
    conn: sqlite3.Connection, actor_id: int, project_id: int, all_tasks: list[dict]
) -> dict:
    """보드 응답의 공통 부분. 스프린트가 있으면 get_board 가 sprint 정보를 덧붙인다."""
    role = require_member(conn, actor_id, project_id)
    # 보드를 받았으니 복도 문의 '새 일' 쪽지는 지운다 (F28)
    mark_board_seen(conn, actor_id, project_id, utc_now_iso())
    project = get_project(conn, project_id)
    live = [task for task in all_tasks if not task["discarded_at"]]
    members = _members(conn, project_id, live)
    return {
        "project": {
            "id": project["id"],
            "name": project["name"],
            "room_theme": project["room_theme"],
        },
        "sprint": None,
        "sprints": [],
        "version": project["board_version"],
        "me": {
            "id": actor_id,
            "role": role,
            "name": get_user(conn, actor_id).display_name,
            "participant": is_participant(conn, actor_id, project_id),
        },
        "members": members,
        "columns": group_columns(live, [member["id"] for member in members]),
        "progress": rules.progress(live),
        "trash_count": sum(
            1 for task in all_tasks if task["discarded_at"] and not task["purged_at"]
        ),
        # 4차(F47): 마지막으로 쓰레기통을 비운 때. 화면은 이 값이 새로 바뀌면 청소부를 부른다
        "trash_emptied_at": max(
            (task["purged_at"] for task in all_tasks if task["purged_at"]), default=None
        ),
    }


def get_board(conn: sqlite3.Connection, actor_id: int, sprint_id: int, today: date) -> dict:
    sprint = get_sprint(conn, sprint_id)
    require_member(conn, actor_id, sprint["project_id"])
    payload = _board_payload(conn, actor_id, sprint["project_id"], sprint_tasks(conn, sprint_id))
    sprints = list_sprints(conn, sprint["project_id"])
    payload["sprint"] = sprint_json(sprint, sprints, today)
    payload["sprints"] = [sprint_json(item, sprints, today) for item in sprints]
    return payload


def board_version(conn: sqlite3.Connection, actor_id: int, project_id: int) -> int:
    require_member(conn, actor_id, project_id)
    return get_project(conn, project_id)["board_version"]


def list_trash(conn: sqlite3.Connection, actor_id: int, sprint_id: int) -> list[dict]:
    sprint = get_sprint(conn, sprint_id)
    require_member(conn, actor_id, sprint["project_id"])
    rows = conn.execute(
        f"{TASK_SELECT} WHERE t.sprint_id = ? AND t.discarded_at IS NOT NULL"  # noqa: S608
        " AND t.purged_at IS NULL ORDER BY t.discarded_at DESC",
        (sprint_id,),
    ).fetchall()
    return [task_view(dict(row)) for row in rows]


def empty_trash(conn: sqlite3.Connection, actor_id: int, sprint_id: int) -> int:
    """쓰레기통 비우기 (교실 담당자·관리자, 바꿀 수 있는 스프린트). 비운 일은 쓰레기통에서 빠지고
    되살릴 수 없다.
    지우지는 않아서 스프린트 정리의 '버린 일' 수와 다른 일의 이월 기록은 그대로 남는다. 비운 수를
    돌려준다."""
    with transaction(conn):
        sprint = _require_editable_sprint(conn, actor_id, sprint_id, participant=False)
        require_owner(conn, actor_id, sprint["project_id"])
        cursor = conn.execute(
            "UPDATE tasks SET purged_at = ? WHERE sprint_id = ? AND discarded_at IS NOT NULL"
            " AND purged_at IS NULL",
            (utc_now_iso(), sprint_id),
        )
        if cursor.rowcount:
            bump_version(conn, sprint["project_id"])
    return cursor.rowcount


def empty_board(conn: sqlite3.Connection, actor_id: int, project_id: int) -> dict:
    """아직 스프린트가 없는 방. 캐릭터와 메모판은 보이고 화이트보드는 비어 있다."""
    return _board_payload(conn, actor_id, project_id, [])
