"""B11 memos: 화이트보드 옆 메모판.

익명 메모의 작성자는 권한 판정에만 쓰고 밖으로 내보내지 않는다.
"""

import secrets
import sqlite3

from src.db import transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import MemoDraft
from src.projects import ROLE_ADMIN, ROLE_OWNER, bump_version, require_member

MEMO_COLORS = ("yellow", "pink", "mint", "sky", "lavender")
MAX_MEMO_LEN = 200
MAX_MEMOS_PER_PROJECT = 50

MEMO_SELECT = (
    "SELECT m.id, m.project_id, m.author_id, m.anonymous, m.text, m.color, m.created_at,"
    " u.display_name AS author_name FROM memos m JOIN users u ON u.id = m.author_id"
)


def clean_memo_text(text: str | None) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValidationError("메모 내용을 적어 주세요.")
    if len(cleaned) > MAX_MEMO_LEN:
        raise ValidationError(f"메모는 {MAX_MEMO_LEN}자까지 적을 수 있어요.")
    return cleaned


def pick_color(color: str | None) -> str:
    if color is None:
        return secrets.choice(MEMO_COLORS)
    if color not in MEMO_COLORS:
        raise ValidationError("메모 색은 정해진 파스텔 색 중에서 골라 주세요.")
    return color


def memo_view(row: dict, viewer_id: int, viewer_can_manage: bool) -> dict:
    """화면에 보낼 메모. 익명이면 작성자 정보는 처음부터 넣지 않는다 (F19)."""
    mine = row["author_id"] == viewer_id
    return {
        "id": row["id"],
        "text": row["text"],
        "color": row["color"],
        "created_at": row["created_at"],
        "author": None if row["anonymous"] else {"name": row["author_name"]},
        "mine": mine,
        "removable": mine or viewer_can_manage,
    }


def _is_manager(role: str) -> bool:
    return role in (ROLE_OWNER, ROLE_ADMIN)


def _active_count(conn: sqlite3.Connection, project_id: int) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM memos WHERE project_id = ? AND removed_at IS NULL",
        (project_id,),
    ).fetchone()
    return row["n"]


def _load(conn: sqlite3.Connection, memo_id: int) -> dict:
    row = conn.execute(f"{MEMO_SELECT} WHERE m.id = ?", (memo_id,)).fetchone()  # noqa: S608
    if row is None:
        raise NotFound("메모를 찾을 수 없어요.")
    return dict(row)


def post_memo(conn: sqlite3.Connection, actor_id: int, project_id: int, draft: MemoDraft) -> dict:
    role = require_member(conn, actor_id, project_id)
    text = clean_memo_text(draft.text)
    color = pick_color(draft.color)
    with transaction(conn):
        if _active_count(conn, project_id) >= MAX_MEMOS_PER_PROJECT:
            raise ValidationError(
                f"메모판이 가득 찼어요({MAX_MEMOS_PER_PROJECT}장). 오래된 메모를 떼고 붙여 주세요."
            )
        cursor = conn.execute(
            "INSERT INTO memos (project_id, author_id, anonymous, text, color, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (project_id, actor_id, int(draft.anonymous), text, color, utc_now_iso()),
        )
        bump_version(conn, project_id)
    return memo_view(_load(conn, cursor.lastrowid), actor_id, _is_manager(role))


def remove_memo(conn: sqlite3.Connection, actor_id: int, memo_id: int) -> None:
    memo = _load(conn, memo_id)
    role = require_member(conn, actor_id, memo["project_id"])
    if memo["author_id"] != actor_id and not _is_manager(role):
        raise PermissionDenied("쓴 사람이나 담당자만 뗄 수 있어요.")
    with transaction(conn):
        updated = conn.execute(
            "UPDATE memos SET removed_by = ?, removed_at = ? WHERE id = ? AND removed_at IS NULL",
            (actor_id, utc_now_iso(), memo_id),
        ).rowcount
        if not updated:
            raise NotFound("이미 뗀 메모예요.")
        bump_version(conn, memo["project_id"])


def list_memos(conn: sqlite3.Connection, actor_id: int, project_id: int) -> list[dict]:
    role = require_member(conn, actor_id, project_id)
    rows = conn.execute(
        f"{MEMO_SELECT} WHERE m.project_id = ? AND m.removed_at IS NULL"  # noqa: S608
        " ORDER BY m.id DESC",
        (project_id,),
    ).fetchall()
    return [memo_view(dict(row), actor_id, _is_manager(role)) for row in rows]
