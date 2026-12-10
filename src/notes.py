"""B17 notes: 쪽지 (F27, 2026-12-10).

채팅 대신 쪽지. 같은 교실 참여자에게만 보낼 수 있고(관리자는 누구에게나), 지우면 지운 사람
목록에서만 빠진다(상대 목록은 그대로, DB 에서도 지우지 않음). 받은 사람만 읽음으로 바뀐다.
"""

import sqlite3
from datetime import datetime, timedelta

from src import characters
from src.accounts import get_user, is_admin
from src.db import iso, transaction
from src.errors import NotFound, PermissionDenied, ValidationError
from src.projects import shares_project

MAX_NOTE_LEN = 200
PAGE_SIZE = 30
NEWEST = 2**62  # before_id 가 없을 때: 어떤 쪽지 번호보다 큰 값 (SQLite 정수 안)
SEND_LIMIT = 30  # 10분에 보낼 수 있는 쪽지 수 (같은 사람에게 마구 보내지 못하게)
SEND_WINDOW_MINUTES = 10
BOX_INBOX = "inbox"
BOX_SENT = "sent"
BOXES = (BOX_INBOX, BOX_SENT)

_SELECT = (
    "SELECT n.id, n.sender_id, n.recipient_id, n.body, n.created_at, n.read_at,"
    " s.display_name AS sender_name, r.display_name AS recipient_name"
    " FROM notes n JOIN users s ON s.id = n.sender_id JOIN users r ON r.id = n.recipient_id"
)


def clean_body(body: str | None) -> str:
    cleaned = (body or "").strip()
    if not cleaned:
        raise ValidationError("쪽지 내용을 적어 주세요.")
    if len(cleaned) > MAX_NOTE_LEN:
        raise ValidationError(f"쪽지는 {MAX_NOTE_LEN}자까지 쓸 수 있어요.")
    return cleaned


def can_write_to(conn: sqlite3.Connection, sender_id: int, recipient_id: int) -> bool:
    return is_admin(conn, sender_id) or shares_project(conn, sender_id, recipient_id)


def _note_view(row: sqlite3.Row, viewer_id: int) -> dict:
    return {
        "id": row["id"],
        "body": row["body"],
        "created_at": row["created_at"],
        "read": row["read_at"] is not None,
        "from": {"id": row["sender_id"], "name": row["sender_name"]},
        "to": {"id": row["recipient_id"], "name": row["recipient_name"]},
        "mine": row["sender_id"] == viewer_id,
    }


def _check_recipient(conn: sqlite3.Connection, sender_id: int, recipient_id: int) -> None:
    if recipient_id == sender_id:
        raise ValidationError("나에게는 쪽지를 보낼 수 없어요.")
    recipient = get_user(conn, recipient_id)
    if not recipient.is_active:
        raise ValidationError("사용이 중지된 계정에는 쪽지를 보낼 수 없어요.")
    if not can_write_to(conn, sender_id, recipient_id):
        raise PermissionDenied("같은 교실 참여자에게만 쪽지를 보낼 수 있어요.")


def send_note(
    conn: sqlite3.Connection, sender_id: int, recipient_id: int, body: str, now: datetime
) -> dict:
    text = clean_body(body)
    _check_recipient(conn, sender_id, recipient_id)
    since = iso(now - timedelta(minutes=SEND_WINDOW_MINUTES))
    with transaction(conn):
        sent = conn.execute(
            "SELECT COUNT(*) FROM notes WHERE sender_id = ? AND created_at > ?",
            (sender_id, since),
        ).fetchone()[0]
        if sent >= SEND_LIMIT:
            raise ValidationError(
                f"쪽지를 너무 많이 보냈어요. {SEND_WINDOW_MINUTES}분 뒤에 다시 보내 주세요."
            )
        cursor = conn.execute(
            "INSERT INTO notes (sender_id, recipient_id, body, created_at) VALUES (?, ?, ?, ?)",
            (sender_id, recipient_id, text, iso(now)),
        )
    return _load_view(conn, sender_id, cursor.lastrowid)


def _load(conn: sqlite3.Connection, user_id: int, note_id: int) -> sqlite3.Row:
    """내가 보냈거나 받았고 내 목록에서 지우지 않은 쪽지. 아니면 NotFound (남의 쪽지는 있는지도
    알리지 않는다)."""
    row = conn.execute(
        f"{_SELECT} WHERE n.id = ? AND ((n.sender_id = ? AND n.sender_hidden = 0)"  # noqa: S608
        " OR (n.recipient_id = ? AND n.recipient_hidden = 0))",
        (note_id, user_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFound("쪽지를 찾을 수 없어요.")
    return row


def _load_view(conn: sqlite3.Connection, user_id: int, note_id: int) -> dict:
    return _note_view(_load(conn, user_id, note_id), user_id)


def list_notes(
    conn: sqlite3.Connection, user_id: int, box: str, before_id: int | None = None
) -> list[dict]:
    """받은(inbox)·보낸(sent) 쪽지, 최신순 30개씩. before_id 를 주면 그보다 앞의 것."""
    if box not in BOXES:
        raise ValidationError("쪽지함은 받은 쪽지(inbox) 또는 보낸 쪽지(sent)예요.")
    owner_column, hidden_column = (
        ("n.recipient_id", "n.recipient_hidden")
        if box == BOX_INBOX
        else ("n.sender_id", "n.sender_hidden")
    )
    rows = conn.execute(
        # 칸 이름은 위의 두 쌍 중 하나라 SQL 에 직접 넣어도 안전하다
        f"{_SELECT} WHERE {owner_column} = ? AND {hidden_column} = 0"  # noqa: S608
        " AND n.id < ? ORDER BY n.id DESC LIMIT ?",
        (user_id, before_id or NEWEST, PAGE_SIZE),
    ).fetchall()
    return [_note_view(row, user_id) for row in rows]


def read_note(conn: sqlite3.Connection, user_id: int, note_id: int, now: datetime) -> dict:
    """받은 사람이 열면 읽음. 보낸 사람이 열어도 바뀌지 않는다."""
    row = _load(conn, user_id, note_id)
    if row["recipient_id"] == user_id and row["read_at"] is None:
        with transaction(conn):
            conn.execute(
                "UPDATE notes SET read_at = ? WHERE id = ?",
                (iso(now), note_id),
            )
    return _load_view(conn, user_id, note_id)


def hide_note(conn: sqlite3.Connection, user_id: int, note_id: int) -> None:
    """내 목록에서만 지운다."""
    row = _load(conn, user_id, note_id)
    with transaction(conn):
        if row["sender_id"] == user_id:
            conn.execute("UPDATE notes SET sender_hidden = 1 WHERE id = ?", (note_id,))
        if row["recipient_id"] == user_id:
            conn.execute("UPDATE notes SET recipient_hidden = 1 WHERE id = ?", (note_id,))


def unread_count(conn: sqlite3.Connection, user_id: int) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM notes WHERE recipient_id = ? AND recipient_hidden = 0"
        " AND read_at IS NULL",
        (user_id,),
    ).fetchone()[0]


def recipients(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    """쓰기 창의 받는 사람: 나와 같은 교실 참여자(관리자는 활성 사용자 모두), 이름 순."""
    if is_admin(conn, user_id):
        rows = conn.execute(
            "SELECT id, display_name FROM users WHERE is_active = 1 AND id != ?"
            " ORDER BY display_name, id",
            (user_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT DISTINCT u.id, u.display_name FROM memberships a"
            " JOIN memberships b ON b.project_id = a.project_id AND b.status = 'approved'"
            " JOIN users u ON u.id = b.user_id"
            " WHERE a.user_id = ? AND a.status = 'approved' AND u.id != ? AND u.is_active = 1"
            " ORDER BY u.display_name, u.id",
            (user_id, user_id),
        ).fetchall()
    # 받는 사람은 같은 교실 사람(또는 보는 사람이 관리자)이라 사진 얼굴도 보여도 된다
    return [
        {
            "id": row["id"],
            "name": row["display_name"],
            "character": characters.with_photo_url(
                characters.get_character(conn, row["id"]), row["id"]
            ),
        }
        for row in rows
    ]
