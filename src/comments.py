"""B14 comments: 할 일 댓글.

진행 중에 함께 알아야 할 내용(링크·막힌 점·정한 것)을 할 일마다 남긴다.
그 교실 사람은 누구나 읽고, 참여자는 지금 스프린트의 할 일에 쓴다(지난 스프린트는 읽기만).
쓴 사람이나 교실 담당자·관리자가 지운다. 댓글이 늘거나 줄면 보드 버전을 올려 포스트잇의 댓글 수가
바로 바뀐다.
"""

import sqlite3

from src.board import load_task, require_editable_sprint
from src.db import transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.projects import bump_version, can_manage, require_member

MAX_COMMENT = 500
COMMENT_SELECT = (
    "SELECT c.id, c.task_id, c.author_id, c.body, c.created_at, u.display_name AS author_name"
    " FROM task_comments c JOIN users u ON u.id = c.author_id"
)


def clean_body(body: str | None) -> str:
    cleaned = (body or "").strip()
    if not cleaned:
        raise ValidationError("댓글 내용을 적어 주세요.")
    if len(cleaned) > MAX_COMMENT:
        raise ValidationError(f"댓글은 {MAX_COMMENT}자까지 적을 수 있어요.")
    return cleaned


def _view(row: sqlite3.Row | dict, actor_id: int, manager: bool) -> dict:
    mine = row["author_id"] == actor_id
    return {
        "id": row["id"],
        "author": {"id": row["author_id"], "name": row["author_name"]},
        "body": row["body"],
        "created_at": row["created_at"],
        "mine": mine,
        "removable": mine or manager,
    }


def list_comments(conn: sqlite3.Connection, actor_id: int, task_id: int) -> list[dict]:
    task = load_task(conn, task_id)
    require_member(conn, actor_id, task["project_id"])
    manager = can_manage(conn, actor_id, task["project_id"])
    rows = conn.execute(
        f"{COMMENT_SELECT} WHERE c.task_id = ? ORDER BY c.id",  # noqa: S608
        (task_id,),
    ).fetchall()
    return [_view(row, actor_id, manager) for row in rows]


def add_comment(conn: sqlite3.Connection, actor_id: int, task_id: int, body: str | None) -> dict:
    text = clean_body(body)
    with transaction(conn):
        task = load_task(conn, task_id)
        require_editable_sprint(conn, actor_id, task["sprint_id"])
        if task["discarded_at"]:
            raise ValidationError("쓰레기통에 있는 일이에요. 먼저 되살려 주세요.")
        cursor = conn.execute(
            "INSERT INTO task_comments (task_id, author_id, body, created_at) VALUES (?, ?, ?, ?)",
            (task_id, actor_id, text, utc_now_iso()),
        )
        bump_version(conn, task["project_id"])
        # noqa: S608
        row = conn.execute(f"{COMMENT_SELECT} WHERE c.id = ?", (cursor.lastrowid,)).fetchone()
    return _view(row, actor_id, can_manage(conn, actor_id, task["project_id"]))


def remove_comment(conn: sqlite3.Connection, actor_id: int, comment_id: int) -> None:
    with transaction(conn):
        # noqa: S608
        row = conn.execute(f"{COMMENT_SELECT} WHERE c.id = ?", (comment_id,)).fetchone()
        if row is None:
            raise NotFound("이미 지운 댓글이에요.")
        task = load_task(conn, row["task_id"])
        require_member(conn, actor_id, task["project_id"])
        if row["author_id"] != actor_id and not can_manage(conn, actor_id, task["project_id"]):
            raise PermissionDenied("댓글은 쓴 사람이나 교실 담당자만 지울 수 있어요.")
        conn.execute("DELETE FROM task_comments WHERE id = ?", (comment_id,))
        bump_version(conn, task["project_id"])
