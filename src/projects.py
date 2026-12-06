"""B4 projects: 프로젝트(방)·담당자·참여 승인, 그리고 접근 권한 판정.

방은 가입한 누구나 만들 수 있고(만든 사람이 담당자), 관리자나 그 방 담당자가 없앨 수 있다.
할 일을 붙이고 옮기는 일(과제 진행)은 그 방 참여자만 한다 — 관리자도 참여자가 아니면 보기만 한다.
"""

import sqlite3

from src.accounts import get_user, is_admin, require_admin
from src.db import row_dict, transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import ProjectChanges

ROOM_THEME = "classroom"  # 방 테마는 교실 하나로 합쳤다
MAX_PROJECT_NAME = 30
MAX_ROOMS_PER_USER = 10  # 관리자가 아닌 사람이 만들 수 있는 방 수
DECISIONS = ("approve", "reject", "remove")
ROLE_ADMIN = "admin"
ROLE_OWNER = "owner"
ROLE_MEMBER = "member"
NOT_MEMBER_MSG = "이 방의 담당자 승인을 받아야 볼 수 있어요."
NOT_PARTICIPANT_MSG = "이 방 참여자만 할 일을 붙이거나 옮길 수 있어요."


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


def _check_room_quota(conn: sqlite3.Connection, actor_id: int) -> None:
    made = conn.execute(
        "SELECT COUNT(*) AS n FROM projects WHERE created_by = ?", (actor_id,)
    ).fetchone()["n"]
    if made >= MAX_ROOMS_PER_USER:
        raise ValidationError(f"방은 한 사람이 {MAX_ROOMS_PER_USER}개까지 만들 수 있어요.")


def create_project(
    conn: sqlite3.Connection, actor_id: int, name: str, owner_ids: tuple[int, ...] = ()
) -> dict:
    """가입한 누구나 방을 만든다. 담당자는 만든 사람이고, 관리자만 다른 사람을 담당자로 정할 수
    있다.
    """
    get_user(conn, actor_id)
    cleaned = _clean_name(name)
    admin = is_admin(conn, actor_id)
    owners = tuple(owner_ids) if admin and owner_ids else (actor_id,)
    with transaction(conn):
        if not admin:
            _check_room_quota(conn, actor_id)
        _check_name_free(conn, cleaned, None)
        cursor = conn.execute(
            "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES (?, ?, ?, ?)",
            (cleaned, ROOM_THEME, actor_id, utc_now_iso()),
        )
        _set_owners(conn, cursor.lastrowid, owners, actor_id)
    return get_project(conn, cursor.lastrowid)


# 방을 없앨 때 지우는 순서: 다른 표가 가리키는 줄보다 가리키는 줄을 먼저 지운다
_DELETE_STATEMENTS = (
    "DELETE FROM task_history WHERE task_id IN (SELECT t.id FROM tasks t"
    " JOIN sprints s ON s.id = t.sprint_id WHERE s.project_id = ?)",
    "DELETE FROM task_comments WHERE task_id IN (SELECT t.id FROM tasks t"
    " JOIN sprints s ON s.id = t.sprint_id WHERE s.project_id = ?)",
    "DELETE FROM tasks WHERE sprint_id IN (SELECT id FROM sprints WHERE project_id = ?)",
    "DELETE FROM minutes WHERE sprint_id IN (SELECT id FROM sprints WHERE project_id = ?)",
    "DELETE FROM sprints WHERE project_id = ?",
    "DELETE FROM writers WHERE project_id = ?",
    "DELETE FROM memos WHERE project_id = ?",
    "DELETE FROM memberships WHERE project_id = ?",
    "DELETE FROM projects WHERE id = ?",
)


def delete_project(
    conn: sqlite3.Connection, actor_id: int, project_id: int, confirm_name: str | None
) -> None:
    """관리자나 그 방 담당자만. 실수로 지우지 않게 방 이름을 그대로 적어야 한다. 되돌릴 수 없다."""
    require_owner(conn, actor_id, project_id)
    project = get_project(conn, project_id)
    if (confirm_name or "").strip() != project["name"]:
        raise ValidationError("없애려면 방 이름을 똑같이 적어 주세요.")
    with transaction(conn):
        for statement in _DELETE_STATEMENTS:
            conn.execute(statement, (project_id,))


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
    """승인된 참여자·담당자·관리자면 역할 이름을, 아니면 PermissionDenied. 방을 보는 권한이다.

    관리자는 그 방 참여자여도 관리자 권한(담당자 관리·메모 떼기)을 그대로 쓴다.
    """
    get_project(conn, project_id)
    if is_admin(conn, user_id):
        return ROLE_ADMIN
    membership = _membership(conn, user_id, project_id)
    if membership and membership["status"] == "approved":
        return membership["role"]
    raise PermissionDenied(NOT_MEMBER_MSG)


def is_participant(conn: sqlite3.Connection, user_id: int, project_id: int) -> bool:
    membership = _membership(conn, user_id, project_id)
    return bool(membership and membership["status"] == "approved")


def require_participant(conn: sqlite3.Connection, user_id: int, project_id: int) -> None:
    """할 일을 붙이고 옮길 권한: 그 방에 승인된 참여자(담당자 포함)만. 관리자도 참여자여야 한다."""
    get_project(conn, project_id)
    if not is_participant(conn, user_id, project_id):
        raise PermissionDenied(NOT_PARTICIPANT_MSG)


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
    """참여 요청. 관리자는 누구를 들일지 정할 수 있는 사람이라 요청하면 바로 참여자가 된다."""
    get_project(conn, project_id)
    membership = _membership(conn, user_id, project_id)
    if membership and membership["status"] == "approved":
        raise ValidationError("이미 이 방의 참여자예요.")
    admin = is_admin(conn, user_id)
    if membership and membership["status"] == "pending" and not admin:
        return
    now = utc_now_iso()
    status, decided_by, decided_at = (
        ("approved", user_id, now) if admin else ("pending", None, None)
    )
    with transaction(conn):
        conn.execute(
            "INSERT INTO memberships"
            " (project_id, user_id, role, status, requested_at, decided_by, decided_at)"
            " VALUES (?, ?, 'member', ?, ?, ?, ?)"
            " ON CONFLICT(project_id, user_id) DO UPDATE SET status = excluded.status,"
            " requested_at = excluded.requested_at, decided_by = excluded.decided_by,"
            " decided_at = excluded.decided_at",
            (project_id, user_id, status, now, decided_by, decided_at),
        )
        if admin:
            bump_version(conn, project_id)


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


def bump_rooms_of(conn: sqlite3.Connection, user_id: int) -> None:
    """그 사람이 들어 있는 교실 보드를 모두 새로 받게 한다 (이름을 바꾸면 이름표·포스트잇에 보이는
    이름도 바뀐다).
    """
    with transaction(conn):
        conn.execute(
            "UPDATE projects SET board_version = board_version + 1"
            " WHERE id IN (SELECT project_id FROM memberships WHERE user_id = ?)",
            (user_id,),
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
