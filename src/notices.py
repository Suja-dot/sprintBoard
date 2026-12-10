"""B18 notices: 공지사항(업데이트 내역) (F31, 2026-12-10).

관리자만 쓰고·고치고·내린다. 내린 공지는 지우지 않고 removed_at 만 찍어 목록에서 뺀다.
사람마다 목록을 마지막으로 연 때(users.notices_seen_at)보다 새 공지가 있으면 위 막대에 빨간 점.
"""

import sqlite3
from datetime import datetime

from src.accounts import require_admin
from src.db import iso, row_dict, transaction
from src.errors import NotFound, ValidationError

MAX_TITLE_LEN = 60
MAX_BODY_LEN = 2000
LIST_LIMIT = 50

_SELECT = (
    "SELECT n.id, n.title, n.body, n.created_at, n.updated_at, u.display_name AS author"
    " FROM notices n JOIN users u ON u.id = n.author_id"
)


def _clean(text: str | None, limit: int, label: str) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValidationError(f"{label}을 적어 주세요.")
    if len(cleaned) > limit:
        raise ValidationError(f"{label}은 {limit}자까지 쓸 수 있어요.")
    return cleaned


def _clean_notice(title: str | None, body: str | None) -> tuple[str, str]:
    return _clean(title, MAX_TITLE_LEN, "제목"), _clean(body, MAX_BODY_LEN, "내용")


def get_notice(conn: sqlite3.Connection, notice_id: int) -> dict:
    row = conn.execute(
        f"{_SELECT} WHERE n.id = ? AND n.removed_at IS NULL",  # noqa: S608
        (notice_id,),
    ).fetchone()
    if row is None:
        raise NotFound("공지를 찾을 수 없어요.")
    return row_dict(row)


def post_notice(
    conn: sqlite3.Connection, actor_id: int, title: str, body: str, now: datetime
) -> dict:
    require_admin(conn, actor_id)
    clean_title, clean_body = _clean_notice(title, body)
    with transaction(conn):
        cursor = conn.execute(
            "INSERT INTO notices (author_id, title, body, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (actor_id, clean_title, clean_body, iso(now), iso(now)),
        )
    return get_notice(conn, cursor.lastrowid)


def edit_notice(  # noqa: PLR0913, PLR0917 - 설계(B18)의 공개 인터페이스 그대로
    conn: sqlite3.Connection,
    actor_id: int,
    notice_id: int,
    title: str,
    body: str,
    now: datetime,
) -> dict:
    """고쳐도 새 공지로 치지 않는다(빨간 점은 새로 쓴 공지에만)."""
    require_admin(conn, actor_id)
    get_notice(conn, notice_id)
    clean_title, clean_body = _clean_notice(title, body)
    with transaction(conn):
        conn.execute(
            "UPDATE notices SET title = ?, body = ?, updated_at = ? WHERE id = ?",
            (clean_title, clean_body, iso(now), notice_id),
        )
    return get_notice(conn, notice_id)


def remove_notice(conn: sqlite3.Connection, actor_id: int, notice_id: int, now: datetime) -> None:
    require_admin(conn, actor_id)
    get_notice(conn, notice_id)
    with transaction(conn):
        conn.execute("UPDATE notices SET removed_at = ? WHERE id = ?", (iso(now), notice_id))


def list_notices(conn: sqlite3.Connection, user_id: int, now: datetime) -> list[dict]:
    """최신순 50개. 열었으니 이 사람의 빨간 점은 지운다."""
    rows = conn.execute(
        f"{_SELECT} WHERE n.removed_at IS NULL ORDER BY n.id DESC LIMIT ?",  # noqa: S608
        (LIST_LIMIT,),
    ).fetchall()
    with transaction(conn):
        conn.execute("UPDATE users SET notices_seen_at = ? WHERE id = ?", (iso(now), user_id))
    return [dict(row) for row in rows]


def has_unread(conn: sqlite3.Connection, user_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM notices n JOIN users u ON u.id = ?"
        " WHERE n.removed_at IS NULL AND n.created_at > COALESCE(u.notices_seen_at, '') LIMIT 1",
        (user_id,),
    ).fetchone()
    return row is not None
