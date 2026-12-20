"""B4 projects: 프로젝트(방)·담당자·초대 코드 참여·내보내기, 그리고 접근 권한 판정.

방은 가입한 누구나 만들 수 있고(만든 사람이 담당자), 관리자나 그 방 담당자가 없앨 수 있다.
참여는 담당자가 만든 초대 코드로만 한다(2026-12-07, 예전의 참여 요청·승인은 없앴다).
할 일을 붙이고 옮기는 일(과제 진행)은 그 방 참여자만 한다 — 관리자도 참여자가 아니면 보기만 한다.
"""

import sqlite3
from datetime import datetime

from src import invite_code
from src.accounts import get_user, is_admin, remaining_lock_minutes, require_admin
from src.db import row_dict, transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import ProjectChanges

ROOM_THEME = "classroom"  # 방 테마는 교실 하나로 합쳤다
MAX_PROJECT_NAME = 30
MAX_ROOMS_PER_USER = 10  # 관리자가 아닌 사람이 만들 수 있는 방 수
ROLE_ADMIN = "admin"
ROLE_OWNER = "owner"
ROLE_MEMBER = "member"
NOT_MEMBER_MSG = "이 교실 참여자만 볼 수 있어요. 담당자에게 초대 코드를 받아 참여해 주세요."
NOT_PARTICIPANT_MSG = "이 방 참여자만 할 일을 붙이거나 옮길 수 있어요."
WRONG_CODE_MSG = "초대 코드가 맞지 않아요"
JOIN_LOCKED_MSG = "초대 코드를 여러 번 틀렸어요."
# 복도 문 위 '새 일 n' (F28): 남이 나를 담당자로 옮긴 일 중, 그 교실 보드를 마지막으로 받은 뒤에
# 옮겨졌고 지금도 내가 진행중으로 맡고 있는 것. 이월(carry)은 새로 맡긴 게 아니라 세지 않는다.
# 자리표시 ? 는 나(담당자)·나(이력의 받는 사람)·나(옮긴 사람이 아님) 순서
NEW_FOR_ME_SQL = (
    "SELECT COUNT(*) FROM tasks t JOIN sprints s ON s.id = t.sprint_id"
    " WHERE s.project_id = p.id AND t.status = 'doing' AND t.assignee_id = ?"
    " AND t.discarded_at IS NULL AND t.carried_to_id IS NULL"
    " AND EXISTS (SELECT 1 FROM task_history h WHERE h.task_id = t.id AND h.action = 'move'"
    "  AND h.to_assignee = ? AND h.actor_id != ? AND h.at > COALESCE(m.board_seen_at, ''))"
)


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
    "DELETE FROM room_items WHERE project_id = ?",  # 교실 치장 (CASCADE 와 같은 일)
    "DELETE FROM idea_items WHERE project_id = ?",  # 아이디어판 (CASCADE 와 같은 일)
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
    """복도에 보이는 교실. 내가 참여한(승인된) 교실만 — 남의 교실은 이름도 보이지 않는다.

    관리자는 모든 교실을 본다(참여한 교실이 먼저, 그다음 나머지. 참여하지 않은 교실은 볼 수만).
    """
    admin = is_admin(conn, user_id)
    # 끼워 넣는 것은 이름 있는 SQL 상수(NEW_FOR_ME_SQL)뿐이라 사용자 입력이 SQL 에 섞이지 않는다
    rows = conn.execute(
        "SELECT p.id, p.name, p.room_theme,"  # noqa: S608
        " m.role AS my_role, m.user_id IS NOT NULL AS joined,"
        " (SELECT COUNT(*) FROM memberships x WHERE x.project_id = p.id"
        "  AND x.status = 'approved') AS member_count,"
        f" ({NEW_FOR_ME_SQL}) AS new_for_me,"
        " (SELECT GROUP_CONCAT(u.display_name, ', ') FROM memberships o"
        "  JOIN users u ON u.id = o.user_id WHERE o.project_id = p.id"
        "  AND o.role = 'owner') AS owner_names"
        " FROM projects p LEFT JOIN memberships m ON m.project_id = p.id AND m.user_id = ?"
        "  AND m.status = 'approved'"
        " WHERE ? OR m.user_id IS NOT NULL"
        " ORDER BY m.user_id IS NULL, p.name",
        (user_id, user_id, user_id, user_id, int(admin)),
    ).fetchall()
    return [_lobby_room(dict(row)) for row in rows]


def _lobby_room(row: dict) -> dict:
    role = row.pop("my_role")
    row["joined"] = bool(row["joined"])
    if not row["joined"]:
        row["new_for_me"] = 0  # 관리자가 참여하지 않고 보는 교실
    row["is_owner"] = role == ROLE_OWNER
    row["owner_names"] = row["owner_names"] or ""
    return row


# --- 초대 코드 (F4) -----------------------------------------------------------------------
def make_invite(conn: sqlite3.Connection, actor_id: int, project_id: int) -> str:
    """담당자·관리자가 새 초대 코드를 만든다. 예전 코드는 바로 더 안 된다.

    돌려주는 값은 화면에 보이는 모양(ABCD-EFGH).
    """
    require_owner(conn, actor_id, project_id)
    with transaction(conn):
        code = invite_code.new_code()
        # 31^8 가지라 겹칠 일은 거의 없지만, 겹치면 부분 UNIQUE 가 막기 전에 다시 뽑는다
        while conn.execute("SELECT 1 FROM projects WHERE invite_code = ?", (code,)).fetchone():
            code = invite_code.new_code()
        conn.execute(
            "UPDATE projects SET invite_code = ?, invite_created_at = ?, invite_created_by = ?"
            " WHERE id = ?",
            (code, utc_now_iso(), actor_id, project_id),
        )
    return invite_code.display(code)


def clear_invite(conn: sqlite3.Connection, actor_id: int, project_id: int) -> None:
    """초대 코드 끄기. 다시 만들 때까지 아무 코드로도 들어올 수 없다."""
    require_owner(conn, actor_id, project_id)
    with transaction(conn):
        conn.execute(
            "UPDATE projects SET invite_code = NULL, invite_created_at = NULL,"
            " invite_created_by = NULL WHERE id = ?",
            (project_id,),
        )


def invite_of(conn: sqlite3.Connection, actor_id: int, project_id: int) -> str | None:
    """지금 초대 코드(보이는 모양). 담당자·관리자만 본다 — 일반 참여자가 마음대로 사람을 들이지
    않게."""
    require_owner(conn, actor_id, project_id)
    code = get_project(conn, project_id)["invite_code"]
    return invite_code.display(code) if code else None


def _join_locked(locked_until: str | None, now: datetime) -> PermissionDenied | None:
    """잠겨 있으면 남은 분을 알리는 예외, 아니면 None."""
    minutes = remaining_lock_minutes(locked_until, now)
    if not minutes:
        return None
    return PermissionDenied(f"{JOIN_LOCKED_MSG} {minutes}분 뒤에 다시 해 주세요.")


def _check_join_lock(conn: sqlite3.Connection, user_id: int, now: datetime) -> None:
    row = conn.execute(
        "SELECT locked_until FROM join_failures WHERE user_id = ?", (user_id,)
    ).fetchone()
    locked = _join_locked(row["locked_until"] if row else None, now)
    if locked:
        raise locked


def _record_join_failure(conn: sqlite3.Connection, user_id: int, now: datetime) -> str | None:
    """틀린 코드 한 번을 남긴다. 잠겨 있게 됐으면(이번에 잠갔거나 그사이 다른 요청이 잠갔으면)
    잠금 끝 시각.

    읽고 계산하고 쓰는 것을 한 트랜잭션(BEGIN IMMEDIATE)으로 묶는다. 밖에서 읽은 값으로 쓰면 동시에
    들어온 요청이 횟수를 덮어쓰거나 걸린 잠금을 풀어 버릴 수 있다.
    """
    with transaction(conn):
        row = conn.execute(
            "SELECT count, window_start, locked_until FROM join_failures WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if row and remaining_lock_minutes(row["locked_until"], now):
            return row["locked_until"]
        count, window_start, locked_until = invite_code.next_failure(
            row["count"] if row else 0, row["window_start"] if row else None, now
        )
        conn.execute(
            "INSERT INTO join_failures (user_id, count, window_start, locked_until)"
            " VALUES (?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET count = excluded.count,"
            " window_start = excluded.window_start, locked_until = excluded.locked_until",
            (user_id, count, window_start, locked_until),
        )
    return locked_until


def _admit(conn: sqlite3.Connection, user_id: int, project_id: int) -> None:
    """코드로 들어온 사람을 참여자로. 내보내졌던 줄은 다시 참여자로 고친다."""
    now = utc_now_iso()
    with transaction(conn):
        conn.execute(
            "INSERT INTO memberships"
            " (project_id, user_id, role, status, requested_at, decided_by, decided_at)"
            " VALUES (?, ?, ?, 'approved', ?, ?, ?)"
            " ON CONFLICT(project_id, user_id) DO UPDATE SET role = excluded.role,"
            " status = 'approved', requested_at = excluded.requested_at,"
            " decided_by = excluded.decided_by, decided_at = excluded.decided_at",
            (project_id, user_id, ROLE_MEMBER, now, user_id, now),
        )
        bump_version(conn, project_id)


def _project_by_code(
    conn: sqlite3.Connection, user_id: int, code: str | None, now: datetime
) -> dict:
    """코드에 맞는 교실 {id, name}. 틀리면 틀린 횟수를 세고 ValidationError, 10분 안에 5번 틀리면
    10분 동안 PermissionDenied(남은 분). 참여(join_by_code)와 링크 확인 화면(invite_preview)이 같은
    횟수를 쓴다 — 링크 화면으로 코드를 맞혀 보지 못하게."""
    get_user(conn, user_id)
    _check_join_lock(conn, user_id, now)
    normalized = invite_code.normalize(code)
    row = conn.execute(
        "SELECT id, name FROM projects WHERE invite_code = ?", (normalized,)
    ).fetchone()
    if row is None:
        # 이번에 잠겼으면 다음에 넣어 보고서야 알지 않게 바로 알린다
        locked = _join_locked(_record_join_failure(conn, user_id, now), now)
        if locked:
            raise locked
        raise ValidationError(WRONG_CODE_MSG)
    return dict(row)


def join_by_code(conn: sqlite3.Connection, user_id: int, code: str | None, now: datetime) -> int:
    """초대 코드로 참여해 그 교실 id 를 돌려준다.

    이미 참여 중이면 그 id 만 (아무것도 바꾸지 않음)."""
    project = _project_by_code(conn, user_id, code, now)
    if not is_participant(conn, user_id, project["id"]):
        _admit(conn, user_id, project["id"])
    return project["id"]


def invite_preview(conn: sqlite3.Connection, user_id: int, code: str | None, now: datetime) -> dict:
    """초대 링크(F33)를 연 사람에게 보일 교실 이름. 여는 것만으로는 참여시키지 않는다."""
    project = _project_by_code(conn, user_id, code, now)
    return {
        "project_id": project["id"],
        "name": project["name"],
        "already_member": is_participant(conn, user_id, project["id"]),
    }


def mark_board_seen(conn: sqlite3.Connection, user_id: int, project_id: int, now: str) -> None:
    """이 교실 보드를 받았다 — 복도 문의 '새 일' 쪽지를 지운다 (F28). 참여자가 아니면 줄이 없어
    아무것도 하지 않는다."""
    with transaction(conn):
        conn.execute(
            "UPDATE memberships SET board_seen_at = ? WHERE project_id = ? AND user_id = ?"
            " AND status = 'approved'",
            (now, project_id, user_id),
        )


def remove_member(conn: sqlite3.Connection, actor_id: int, project_id: int, user_id: int) -> None:
    """담당자·관리자가 참여자를 내보낸다. 담당자는 못 내보낸다. 기록은 'rejected' 로 남고, 코드를
    다시 받으면 또 들어올 수 있다."""
    require_owner(conn, actor_id, project_id)
    membership = _membership(conn, user_id, project_id)
    if membership is None or membership["status"] != "approved":
        raise ValidationError("참여 중인 사람만 내보낼 수 있어요.")
    if membership["role"] == ROLE_OWNER:
        raise ValidationError("담당자는 내보낼 수 없어요. 관리자가 담당자를 먼저 바꿔 주세요.")
    with transaction(conn):
        conn.execute(
            "UPDATE memberships SET status = 'rejected', decided_by = ?, decided_at = ?"
            " WHERE project_id = ? AND user_id = ?",
            (actor_id, utc_now_iso(), project_id, user_id),
        )
        bump_version(conn, project_id)


def list_members(
    conn: sqlite3.Connection, actor_id: int, project_id: int, status: str | None = None
) -> list[dict]:
    """status 가 없으면 승인된 참여자. 내보낸('rejected') 목록은 담당자만 본다."""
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


def can_see_photo(conn: sqlite3.Connection, viewer_id: int, owner_id: int) -> bool:
    """사진 얼굴은 본인·관리자·같은 교실 사람만 본다 (`/avatars` 와 복도 사람들이 같은 규칙)."""
    return (
        viewer_id == owner_id
        or is_admin(conn, viewer_id)
        or shares_project(conn, viewer_id, owner_id)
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
