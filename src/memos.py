"""B11 memos: 화이트보드 옆 메모판.

메모는 언제나 익명이다. 누가 썼는지는 화면·API 어디에도 내보내지 않고, 권한 판정에도 쓰지 않는다.
붙일 때 정한 4자리 비밀번호를 아는 사람이 뗄 수 있고, 담당자·관리자는 비밀번호 없이 뗀다.
메모는 메모판 위 자리(0~1)에 작은 포스트잇으로 붙고(참여자 누구나 끌어 옮길 수 있다),
쓰는 동안은 그 사람이 메모판 앞에서 쓰는 모습으로 보인다 (presence).
"""

import re
import secrets
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from src import presence
from src.db import transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import MemoDraft
from src.projects import ROLE_ADMIN, ROLE_OWNER, bump_version, require_member

MEMO_COLORS = ("yellow", "pink", "mint", "sky", "lavender")
MAX_MEMO_LEN = 200
MAX_MEMOS_PER_PROJECT = 50
PIN_PATTERN = re.compile(r"\d{4}")
# 이만큼 틀리면 그 메모는 담당자·관리자만 뗀다 (4자리 숫자를 하나씩 대 보는 것을 막는다)
MAX_PIN_FAILURES = 5
PIN_LOCKED_MSG = "비밀번호를 여러 번 틀려서 이제 담당자만 뗄 수 있어요."

MEMO_SELECT = (
    "SELECT m.id, m.project_id, m.text, m.color, m.created_at, m.pos_x, m.pos_y,"
    " m.pin_hash, m.pin_failures, m.removed_at FROM memos m"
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


def clean_position(value: float | None, label: str) -> float | None:
    """메모판 위 자리. 0(왼쪽·위)~1(오른쪽·아래) 사이만 받는다."""
    if value is None:
        return None
    if not 0 <= value <= 1:
        raise ValidationError(f"메모 자리({label})는 0~1 사이여야 해요.")
    return value


def clean_pin(pin: str | None) -> str:
    if pin is None or not PIN_PATTERN.fullmatch(pin):
        raise ValidationError("메모 비밀번호는 숫자 4자리로 적어 주세요.")
    return pin


def _pin_usable(row: dict) -> bool:
    return bool(row["pin_hash"]) and row["pin_failures"] < MAX_PIN_FAILURES


def memo_view(row: dict, viewer_can_manage: bool) -> dict:
    """화면에 보낼 메모. 쓴 사람이 누구인지(나인지도)는 넣지 않는다 (F19).

    removable: 비밀번호 없이 뗄 수 있음(담당자·관리자). pin: 비밀번호로 뗄 수 있음.
    """
    return {
        "id": row["id"],
        "text": row["text"],
        "color": row["color"],
        "created_at": row["created_at"],
        "x": row["pos_x"],
        "y": row["pos_y"],
        "removable": viewer_can_manage,
        "pin": _pin_usable(row),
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
    pin_hash = generate_password_hash(clean_pin(draft.pin))
    color = pick_color(draft.color)
    pos_x = clean_position(draft.pos_x, "가로")
    pos_y = clean_position(draft.pos_y, "세로")
    with transaction(conn):
        if _active_count(conn, project_id) >= MAX_MEMOS_PER_PROJECT:
            raise ValidationError(
                f"메모판이 가득 찼어요({MAX_MEMOS_PER_PROJECT}장). 오래된 메모를 떼고 붙여 주세요."
            )
        # author_id 는 예전 표 모양(NOT NULL) 때문에 남지만 어디에도 읽지 않는다
        cursor = conn.execute(
            "INSERT INTO memos (project_id, author_id, anonymous, text, color, created_at,"
            " pos_x, pos_y, pin_hash, stack) VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?, ?)",
            (
                project_id,
                actor_id,
                text,
                color,
                utc_now_iso(),
                pos_x,
                pos_y,
                pin_hash,
                _top_stack(conn, project_id),
            ),
        )
        # 다 붙였으니 쓰는 모습도 거둔다
        presence.stop_writing(conn, actor_id, project_id, presence.SPOT_MEMO)
        bump_version(conn, project_id)
    return memo_view(_load(conn, cursor.lastrowid), _is_manager(role))


def _check_pin(conn: sqlite3.Connection, memo: dict, pin: str | None) -> None:
    """비밀번호로 떼기. 틀리면 횟수를 남기고(되돌리지 않음), 한도를 넘으면 담당자만 뗀다."""
    if not memo["pin_hash"]:
        raise PermissionDenied("비밀번호 없이 붙은 메모라 담당자만 뗄 수 있어요.")
    if memo["pin_failures"] >= MAX_PIN_FAILURES:
        raise PermissionDenied(PIN_LOCKED_MSG)
    if not pin:
        raise ValidationError("메모를 붙일 때 정한 비밀번호 4자리를 적어 주세요.")
    if check_password_hash(memo["pin_hash"], pin):
        return
    with transaction(conn):
        conn.execute("UPDATE memos SET pin_failures = pin_failures + 1 WHERE id = ?", (memo["id"],))
    failures = _load(conn, memo["id"])["pin_failures"]
    left = MAX_PIN_FAILURES - failures
    if left <= 0:
        raise PermissionDenied(PIN_LOCKED_MSG)
    raise PermissionDenied(f"비밀번호가 맞지 않아요. {left}번 더 틀리면 담당자만 뗄 수 있어요.")


def remove_memo(
    conn: sqlite3.Connection, actor_id: int, memo_id: int, pin: str | None = None
) -> None:
    """담당자·관리자는 비밀번호 없이, 다른 참여자는 붙일 때 정한 비밀번호로 뗀다."""
    memo = _load(conn, memo_id)
    role = require_member(conn, actor_id, memo["project_id"])
    if memo["removed_at"]:
        raise NotFound("이미 뗀 메모예요.")
    if not _is_manager(role):
        _check_pin(conn, memo, pin)
    with transaction(conn):
        updated = conn.execute(
            "UPDATE memos SET removed_by = ?, removed_at = ? WHERE id = ? AND removed_at IS NULL",
            (actor_id, utc_now_iso(), memo_id),
        ).rowcount
        if not updated:
            raise NotFound("이미 뗀 메모예요.")
        bump_version(conn, memo["project_id"])


def move_memo(
    conn: sqlite3.Connection, actor_id: int, memo_id: int, pos_x: float | None, pos_y: float | None
) -> dict:
    """메모판 위 자리만 옮긴다. 참여자면 누구나 끌어 옮길 수 있고, 메모가 익명이듯 누가 옮겼는지도
    남기지 않는다.
    """
    memo = _load(conn, memo_id)
    role = require_member(conn, actor_id, memo["project_id"])
    x = clean_position(pos_x, "가로")
    y = clean_position(pos_y, "세로")
    if x is None or y is None:
        raise ValidationError("메모를 옮길 자리(x·y)를 알려 주세요.")
    with transaction(conn):
        # 옮긴 메모는 맨 위로: 겹쳐 놓아도 방금 옮긴 것을 다시 잡을 수 있다 (9차 F97)
        moved = conn.execute(
            "UPDATE memos SET pos_x = ?, pos_y = ?, stack = ? WHERE id = ? AND removed_at IS NULL",
            (x, y, _top_stack(conn, memo["project_id"]), memo_id),
        ).rowcount
        if not moved:
            raise NotFound("이미 뗀 메모예요.")
        bump_version(conn, memo["project_id"])
    return memo_view(_load(conn, memo_id), _is_manager(role))


def _top_stack(conn: sqlite3.Connection, project_id: int) -> int:
    """지금 붙은 메모보다 위에 오는 쌓는 순서."""
    row = conn.execute(
        "SELECT COALESCE(MAX(stack), 0) + 1 AS top FROM memos"
        " WHERE project_id = ? AND removed_at IS NULL",
        (project_id,),
    ).fetchone()
    return int(row["top"])


def list_memos(conn: sqlite3.Connection, actor_id: int, project_id: int) -> list[dict]:
    """쌓인 순서대로(아래 → 위). 화면은 받은 순서대로 그려 뒤에 오는 것이 위에 보인다 (9차 F97)."""
    role = require_member(conn, actor_id, project_id)
    rows = conn.execute(
        f"{MEMO_SELECT} WHERE m.project_id = ? AND m.removed_at IS NULL"  # noqa: S608
        " ORDER BY m.stack, m.id",
        (project_id,),
    ).fetchall()
    return [memo_view(dict(row), _is_manager(role)) for row in rows]
