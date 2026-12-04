"""B4 projects: 프로젝트(방)·담당자·참여 승인, 그리고 접근 권한 판정."""

import sqlite3

from src.accounts import get_user, is_admin, require_admin
from src.db import row_dict, transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import ProjectChanges

ROOM_THEMES = ("office", "classroom")
MAX_PROJECT_NAME = 30
DECISIONS = ("approve", "reject", "remove")
ROLE_ADMIN = "admin"
ROLE_OWNER = "owner"
ROLE_MEMBER = "member"
NOT_MEMBER_MSG = "이 방의 담당자 승인을 받아야 볼 수 있어요."


def get_project(conn: sqlite3.Connection, project_id: int) -> dict:
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if row is None:
        raise NotFound("프로젝트를 찾을 수 없어요.")
    return dict(row)


def _clean_name(name: str) -> str:
    cleaned = (name or "").strip()
    if not cleaned or len(cleaned) > MAX_PROJECT_NAME:
        raise ValidationError(f"프로젝트 이름은 1~{MAX_PROJECT_NAME}자로 적어 주세요.")
    return cleaned


def _check_theme(room_theme: str) -> str:
    if room_theme not in ROOM_THEMES:
        raise ValidationError("방 테마는 사무실(office) 또는 교실(classroom) 중에서 골라 주세요.")
    return room_theme


def _set_owners(
    conn: sqlite3.Connection, project_id: int, owner_ids: tuple[int, ...], actor_id: int
) -> None:
    if not owner_ids:
        raise ValidationError("담당자를 한 명 이상 정해 주세요.")
    for owner_id in owner_ids:
        get_user(conn, owner_id)
    now = utc_now_iso()
    # 빠진 담당자는 내보내지 않고 일반 참여자로 남긴다.
    conn.execute(
        "UPDATE memberships SET role = ? WHERE project_id = ? AND role = ?",
        (ROLE_MEMBER, project_id, ROLE_OWNER),
    )
    for owner_id in owner_ids:
        conn.execute(
            "INSERT INTO memberships (project_id, user_id, role, status, requested_at,"
            " decided_by, decided_at) VALUES (?, ?, ?, 'approved', ?, ?, ?)"
            " ON CONFLICT(project_id, user_id) DO UPDATE SET role = excluded.role,"
            " status = 'approved', decided_by = excluded.decided_by,"
            " decided_at = excluded.decided_at",
            (project_id, owner_id, ROLE_OWNER, now, actor_id, now),
        )


def _check_name_free(conn: sqlite3.Connection, name: str, project_id: int | None) -> None:
    row = conn.execute("SELECT id FROM projects WHERE name = ?", (name,)).fetchone()
    if row and row["id"] != project_id:
        raise ValidationError("같은 이름의 프로젝트가 이미 있어요.")


def create_project(
    conn: sqlite3.Connection, actor_id: int, name: str, room_theme: str, owner_ids: tuple[int, ...]
) -> dict:
    require_admin(conn, actor_id)
    cleaned = _clean_name(name)
    _check_theme(room_theme)
    with transaction(conn):
        _check_name_free(conn, cleaned, None)
        cursor = conn.execute(
            "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES (?, ?, ?, ?)",
            (cleaned, room_theme, actor_id, utc_now_iso()),
        )
        _set_owners(conn, cursor.lastrowid, tuple(owner_ids), actor_id)
    return get_project(conn, cursor.lastrowid)


def update_project(
    conn: sqlite3.Connection, actor_id: int, project_id: int, changes: ProjectChanges
) -> dict:
    require_admin(conn, actor_id)
    get_project(conn, project_id)
    with transaction(conn):
        if changes.name is not None:
            cleaned = _clean_name(changes.name)
            _check_name_free(conn, cleaned, project_id)
            conn.execute("UPDATE projects SET name = ? WHERE id = ?", (cleaned, project_id))
        if changes.room_theme is not None:
            conn.execute(
                "UPDATE projects SET room_theme = ? WHERE id = ?",
                (_check_theme(changes.room_theme), project_id),
            )
        if changes.owner_ids is not None:
            _set_owners(conn, project_id, tuple(changes.owner_ids), actor_id)
        bump_version(conn, project_id)
    return get_project(conn, project_id)


def _membership(conn: sqlite3.Connection, user_id: int, project_id: int) -> dict | None:
    return row_dict(
        conn.execute(
            "SELECT * FROM memberships WHERE project_id = ? AND user_id = ?",
            (project_id, user_id),
        ).fetchone()
    )


def require_member(conn: sqlite3.Connection, user_id: int, project_id: int) -> str:
    """승인된 참여자·담당자·관리자면 역할 이름을, 아니면 PermissionDenied."""
    get_project(conn, project_id)
    membership = _membership(conn, user_id, project_id)
    if membership and membership["status"] == "approved":
        return membership["role"]
    if is_admin(conn, user_id):
        return ROLE_ADMIN
    raise PermissionDenied(NOT_MEMBER_MSG)


def require_owner(conn: sqlite3.Connection, user_id: int, project_id: int) -> None:
    if require_member(conn, user_id, project_id) not in (ROLE_OWNER, ROLE_ADMIN):
        raise PermissionDenied("이 방의 담당자만 할 수 있어요.")


def can_manage(conn: sqlite3.Connection, user_id: int, project_id: int) -> bool:
    try:
        require_owner(conn, user_id, project_id)
    except PermissionDenied:
        return False
    return True


def list_lobby(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT p.id, p.name, p.room_theme, m.status AS my_status, m.role AS my_role,"
        " (SELECT COUNT(*) FROM memberships x WHERE x.project_id = p.id"
        "  AND x.status = 'approved') AS member_count,"
        " (SELECT GROUP_CONCAT(u.display_name, ', ') FROM memberships o"
        "  JOIN users u ON u.id = o.user_id WHERE o.project_id = p.id"
        "  AND o.role = 'owner') AS owner_names"
        " FROM projects p LEFT JOIN memberships m ON m.project_id = p.id AND m.user_id = ?"
        " ORDER BY p.name",
        (user_id,),
    ).fetchall()
    admin = is_admin(conn, user_id)
    return [_lobby_room(dict(row), admin) for row in rows]


def _lobby_room(row: dict, admin: bool) -> dict:
    status = row.pop("my_status") or "none"
    role = row.pop("my_role")
    row["my_status"] = status
    row["is_owner"] = role == ROLE_OWNER and status == "approved"
    row["can_enter"] = status == "approved" or admin
    row["owner_names"] = row["owner_names"] or ""
    return row


def request_join(conn: sqlite3.Connection, user_id: int, project_id: int) -> None:
    get_project(conn, project_id)
    membership = _membership(conn, user_id, project_id)
    if membership and membership["status"] == "approved":
        raise ValidationError("이미 이 방의 참여자예요.")
    if membership and membership["status"] == "pending":
        return
    with transaction(conn):
        conn.execute(
            "INSERT INTO memberships (project_id, user_id, role, status, requested_at)"
            " VALUES (?, ?, 'member', 'pending', ?)"
            " ON CONFLICT(project_id, user_id) DO UPDATE SET status = 'pending',"
            " requested_at = excluded.requested_at, decided_by = NULL, decided_at = NULL",
            (project_id, user_id, utc_now_iso()),
        )


def _next_status(membership: dict | None, decision: str) -> str:
    if decision not in DECISIONS:
        raise ValidationError("approve·reject·remove 중 하나를 골라 주세요.")
    if membership is None:
        raise NotFound("참여 요청을 찾을 수 없어요.")
    if decision == "remove":
        if membership["role"] == ROLE_OWNER:
            raise ValidationError("담당자는 내보낼 수 없어요. 관리자가 담당자를 먼저 바꿔 주세요.")
        if membership["status"] != "approved":
            raise ValidationError("참여 중인 사람만 내보낼 수 있어요.")
        return "rejected"
    if membership["status"] != "pending":
        raise ValidationError("기다리는 참여 요청이 아니에요.")
    return "approved" if decision == "approve" else "rejected"


def decide_member(
    conn: sqlite3.Connection, actor_id: int, project_id: int, user_id: int, decision: str
) -> None:
    require_owner(conn, actor_id, project_id)
    status = _next_status(_membership(conn, user_id, project_id), decision)
    with transaction(conn):
        conn.execute(
            "UPDATE memberships SET status = ?, decided_by = ?, decided_at = ?"
            " WHERE project_id = ? AND user_id = ?",
            (status, actor_id, utc_now_iso(), project_id, user_id),
        )
        bump_version(conn, project_id)


def list_members(
    conn: sqlite3.Connection, actor_id: int, project_id: int, status: str | None = None
) -> list[dict]:
    """status 가 없으면 승인된 참여자. 기다리는·거절된 목록은 담당자만 본다."""
    wanted = status or "approved"
    if wanted == "approved":
        require_member(conn, actor_id, project_id)
    else:
        require_owner(conn, actor_id, project_id)
    rows = conn.execute(
        "SELECT u.id, u.display_name AS name, m.role, m.status, m.requested_at"
        " FROM memberships m JOIN users u ON u.id = m.user_id"
        " WHERE m.project_id = ? AND m.status = ? AND u.is_active = 1"
        " ORDER BY m.role DESC, u.display_name",
        (project_id, wanted),
    ).fetchall()
    return [dict(row) for row in rows]


def approved_member_ids(conn: sqlite3.Connection, project_id: int) -> set[int]:
    rows = conn.execute(
        "SELECT m.user_id FROM memberships m JOIN users u ON u.id = m.user_id"
        " WHERE m.project_id = ? AND m.status = 'approved' AND u.is_active = 1",
        (project_id,),
    ).fetchall()
    return {row["user_id"] for row in rows}


def bump_version(conn: sqlite3.Connection, project_id: int) -> None:
    """보드에 보이는 것이 바뀔 때마다 올린다. 화면은 이 값으로 새로 받을지 정한다(F16)."""
    conn.execute(
        "UPDATE projects SET board_version = board_version + 1 WHERE id = ?", (project_id,)
    )


def shares_project(conn: sqlite3.Connection, user_a: int, user_b: int) -> bool:
    """두 사람이 함께 승인된 방이 있는지. 업로드 얼굴은 같은 방 사람에게만 보인다."""
    row = conn.execute(
        "SELECT 1 FROM memberships a JOIN memberships b ON a.project_id = b.project_id"
        " WHERE a.user_id = ? AND b.user_id = ? AND a.status = 'approved'"
        " AND b.status = 'approved' LIMIT 1",
        (user_a, user_b),
    ).fetchone()
    return row is not None
