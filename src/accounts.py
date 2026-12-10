"""B3 accounts: 가입·로그인·비밀번호·관리자 사용자 관리·로그인 실패 잠금."""

import hashlib
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

from src.db import iso, row_dict, transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import UserChanges

LOGIN_ID_PATTERN = re.compile(r"^[A-Za-z0-9_]{4,20}$")
MIN_PASSWORD_LEN = 8
MAX_PASSWORD_LEN = 128
MAX_NAME_LEN = 20
MAX_FAILURES = 5
LOCK_MINUTES = 5
SESSION_TOKEN_LEN = 16
MAX_EMAIL_LEN = 254
# 메일 주소 모양만 본다(이름@도메인.끝). 진짜 있는 주소인지는 메일을 보내 봐야 안다
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RESET_MINUTES = 30
RESET_LIMIT_PER_HOUR = 3
RESET_TOKEN_BYTES = 32
MAX_TOKEN_LEN = 128  # token_urlsafe(32) 는 43자. 터무니없이 긴 입력은 해시하기 전에 거른다
LOGIN_FAILED_MSG = "아이디 또는 비밀번호가 맞지 않아요."
# 없는 아이디도 같은 시간만큼 해시를 검사해 아이디 존재 여부가 응답 시간으로 드러나지 않게 한다.
_DUMMY_HASH = generate_password_hash("sprintboard-dummy-password")


@dataclass(frozen=True)
class User:
    id: int
    login_id: str
    display_name: str
    is_admin: bool
    is_active: bool

    def public(self) -> dict:
        return {
            "id": self.id,
            "login_id": self.login_id,
            "name": self.display_name,
            "is_admin": self.is_admin,
            "is_active": self.is_active,
        }


def _to_user(row: sqlite3.Row) -> User:
    return User(
        id=row["id"],
        login_id=row["login_id"],
        display_name=row["display_name"],
        is_admin=bool(row["is_admin"]),
        is_active=bool(row["is_active"]),
    )


def validate_login_id(login_id: str) -> str:
    if not LOGIN_ID_PATTERN.match(login_id or ""):
        raise ValidationError("아이디는 영문·숫자·_ 4~20자로 정해 주세요.")
    return login_id


def validate_password(password: str) -> str:
    if not password or not MIN_PASSWORD_LEN <= len(password) <= MAX_PASSWORD_LEN:
        raise ValidationError(f"비밀번호는 {MIN_PASSWORD_LEN}자 이상이어야 해요.")
    return password


def validate_display_name(name: str) -> str:
    cleaned = (name or "").strip()
    if not cleaned or len(cleaned) > MAX_NAME_LEN:
        raise ValidationError(f"이름은 1~{MAX_NAME_LEN}자로 적어 주세요.")
    return cleaned


def clean_email(text: str | None) -> str:
    """앞뒤 공백을 지우고 소문자로. 모양이 이메일이 아니면 ValidationError."""
    cleaned = (text or "").strip().lower()
    if not cleaned:
        raise ValidationError("이메일 주소를 적어 주세요.")
    if len(cleaned) > MAX_EMAIL_LEN or not EMAIL_PATTERN.match(cleaned):
        raise ValidationError("이메일 주소 모양이 아니에요. 다시 확인해 주세요.")
    return cleaned


def _optional_email(text: str | None) -> str | None:
    """이메일은 선택이다 (2026-12-10 사용자 결정). 빈칸이면 None, 아니면 clean_email 규칙대로."""
    if not (text or "").strip():
        return None
    return clean_email(text)


def _store_email(conn: sqlite3.Connection, user_id: int, email: str | None) -> None:
    """None 이면 이메일을 지운다. 겹침 검사는 주소가 있을 때만."""
    with transaction(conn):
        taken = email is not None and conn.execute(
            "SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user_id)
        ).fetchone()
        if taken:
            raise ValidationError("이미 다른 계정이 쓰는 이메일이에요.")
        conn.execute("UPDATE users SET email = ? WHERE id = ?", (email, user_id))


def _insert_user(
    conn: sqlite3.Connection, login_id: str, password: str, name: str, is_admin: bool
) -> User:
    validate_login_id(login_id)
    validate_password(password)
    cleaned_name = validate_display_name(name)
    with transaction(conn):
        if conn.execute("SELECT 1 FROM users WHERE login_id = ?", (login_id,)).fetchone():
            raise ValidationError("이미 쓰고 있는 아이디예요.")
        cursor = conn.execute(
            "INSERT INTO users (login_id, password_hash, display_name, is_admin, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                login_id,
                generate_password_hash(password),
                cleaned_name,
                int(is_admin),
                utc_now_iso(),
            ),
        )
    return get_user(conn, cursor.lastrowid)


def signup(
    conn: sqlite3.Connection, login_id: str, password: str, display_name: str, email: str | None
) -> User:
    """가입. 이메일은 선택(나중에 비밀번호 찾기에 쓸 주소, 2026-12-10 F26)."""
    cleaned_email = _optional_email(email)
    with transaction(conn):
        user = _insert_user(conn, login_id, password, display_name, is_admin=False)
        _store_email(conn, user.id, cleaned_email)
    return user


def email_of(conn: sqlite3.Connection, user_id: int) -> str | None:
    row = conn.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise NotFound("사용자를 찾을 수 없어요.")
    return row["email"]


def set_email(conn: sqlite3.Connection, user_id: int, password: str, email: str) -> User:
    """내 정보에서 이메일 넣기·고치기·지우기(빈칸).

    남이 내 자리에서 바꾸지 못하게 지금 비밀번호를 확인한다."""
    _check_password(conn, user_id, password)
    _store_email(conn, user_id, _optional_email(email))
    return get_user(conn, user_id)


def create_admin(conn: sqlite3.Connection, login_id: str, password: str, display_name: str) -> User:
    return _insert_user(conn, login_id, password, display_name, is_admin=True)


def get_user(conn: sqlite3.Connection, user_id: int) -> User:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise NotFound("사용자를 찾을 수 없어요.")
    return _to_user(row)


def is_admin(conn: sqlite3.Connection, user_id: int) -> bool:
    row = conn.execute("SELECT is_admin FROM users WHERE id = ?", (user_id,)).fetchone()
    return bool(row and row["is_admin"])


def require_admin(conn: sqlite3.Connection, user_id: int) -> None:
    if not is_admin(conn, user_id):
        raise PermissionDenied("관리자만 할 수 있어요.")


def remaining_lock_minutes(locked_until: str | None, now: datetime) -> int:
    """잠겨 있으면 남은 분(올림), 아니면 0."""
    if not locked_until:
        return 0
    left = datetime.fromisoformat(locked_until) - now
    if left.total_seconds() <= 0:
        return 0
    return int(left.total_seconds() // 60) + 1


def next_failure_state(
    count: int, now: datetime, lock_minutes: int = LOCK_MINUTES
) -> tuple[int, str | None]:
    """실패 한 번을 더한 (count, locked_until). 한도(5번)에 닿으면 lock_minutes 동안 잠그고 횟수를
    0 으로 되돌린다. 로그인과 초대 코드(invite_code)가 함께 쓴다."""
    new_count = count + 1
    if new_count >= MAX_FAILURES:
        return 0, (now + timedelta(minutes=lock_minutes)).isoformat(timespec="seconds")
    return new_count, None


def _record_failure(conn: sqlite3.Connection, login_id: str, now: datetime) -> None:
    # 아이디 형식이 아닌 값은 기록하지 않는다(아무 문자열로 표를 키우지 못하게).
    if not LOGIN_ID_PATTERN.match(login_id or ""):
        return
    # 읽고 계산하고 쓰는 것을 한 트랜잭션으로 묶어 동시 요청에서 횟수가 사라지지 않게 한다.
    with transaction(conn):
        row = conn.execute(
            "SELECT count FROM login_failures WHERE login_id = ?", (login_id,)
        ).fetchone()
        count, locked_until = next_failure_state(row["count"] if row else 0, now)
        conn.execute(
            "INSERT INTO login_failures (login_id, count, locked_until) VALUES (?, ?, ?)"
            " ON CONFLICT(login_id) DO UPDATE SET count = excluded.count,"
            " locked_until = excluded.locked_until",
            (login_id, count, locked_until),
        )


def authenticate(conn: sqlite3.Connection, login_id: str, password: str, now: datetime) -> User:
    failure = conn.execute(
        "SELECT locked_until FROM login_failures WHERE login_id = ?", (login_id,)
    ).fetchone()
    minutes = remaining_lock_minutes(failure["locked_until"] if failure else None, now)
    if minutes:
        raise PermissionDenied(f"로그인을 여러 번 실패했어요. {minutes}분 뒤에 다시 해 주세요.")
    row = conn.execute("SELECT * FROM users WHERE login_id = ?", (login_id,)).fetchone()
    stored_hash = row["password_hash"] if row else _DUMMY_HASH
    if not check_password_hash(stored_hash, password or "") or row is None:
        _record_failure(conn, login_id, now)
        raise ValidationError(LOGIN_FAILED_MSG)
    if not row["is_active"]:
        raise PermissionDenied("사용이 중지된 계정이에요. 관리자에게 문의해 주세요.")
    with transaction(conn):
        conn.execute("DELETE FROM login_failures WHERE login_id = ?", (login_id,))
    return _to_user(row)


def session_token(conn: sqlite3.Connection, user_id: int) -> str:
    """세션에 함께 넣는 값. 비밀번호가 바뀌면 달라져 예전 세션 쿠키가 모두 끊긴다."""
    row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise NotFound("사용자를 찾을 수 없어요.")
    return hashlib.sha256(row["password_hash"].encode("utf-8")).hexdigest()[:SESSION_TOKEN_LEN]


def _check_password(conn: sqlite3.Connection, user_id: int, password: str) -> None:
    row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise NotFound("사용자를 찾을 수 없어요.")
    if not check_password_hash(row["password_hash"], password or ""):
        raise ValidationError("지금 비밀번호가 맞지 않아요.")


def change_password(conn: sqlite3.Connection, user_id: int, old: str, new: str) -> None:
    _check_password(conn, user_id, old)
    validate_password(new)
    with transaction(conn):
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new), user_id),
        )


def change_display_name(conn: sqlite3.Connection, user_id: int, name: str) -> User:
    """내 정보에서 내 이름(화면에 보이는 이름)을 바꾼다. 아이디는 바꾸지 않는다."""
    cleaned = validate_display_name(name)
    get_user(conn, user_id)
    with transaction(conn):
        conn.execute("UPDATE users SET display_name = ? WHERE id = ?", (cleaned, user_id))
    return get_user(conn, user_id)


def _check_self_change(actor_id: int, user_id: int, changes: UserChanges) -> None:
    # 관리자가 자기 자신을 막거나 권한을 빼면 아무도 관리할 수 없게 될 수 있다.
    if actor_id == user_id and (changes.is_active is False or changes.is_admin is False):
        raise ValidationError("자기 계정은 중지하거나 관리자 권한을 뺄 수 없어요.")


def admin_update_user(
    conn: sqlite3.Connection, actor_id: int, user_id: int, changes: UserChanges
) -> User:
    require_admin(conn, actor_id)
    get_user(conn, user_id)
    _check_self_change(actor_id, user_id, changes)
    updates: dict[str, object] = {}
    if changes.is_active is not None:
        updates["is_active"] = int(changes.is_active)
    if changes.is_admin is not None:
        updates["is_admin"] = int(changes.is_admin)
    if changes.new_password is not None:
        updates["password_hash"] = generate_password_hash(validate_password(changes.new_password))
    with transaction(conn):
        for column, value in updates.items():
            # column 은 위에서 정한 세 이름뿐이라 SQL 에 직접 넣어도 안전하다.
            conn.execute(
                f"UPDATE users SET {column} = ? WHERE id = ?",  # noqa: S608
                (value, user_id),
            )
    return get_user(conn, user_id)


def list_users(conn: sqlite3.Connection, actor_id: int) -> list[User]:
    require_admin(conn, actor_id)
    rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    return [_to_user(row) for row in rows]


def find_user_row(conn: sqlite3.Connection, user_id: int) -> dict | None:
    return row_dict(
        conn.execute("SELECT id, display_name FROM users WHERE id = ?", (user_id,)).fetchone()
    )


# --- 비밀번호 찾기 (F26) ---------------------------------------------------------------------
@dataclass(frozen=True)
class ResetMail:
    """보낼 재설정 메일의 재료. token 원문은 메일에만 실리고 DB 에는 해시만 남는다."""

    email: str
    display_name: str
    token: str


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def request_password_reset(conn: sqlite3.Connection, email: str, now: datetime) -> ResetMail | None:
    """등록된 활성 계정이면 30분짜리 토큰을 만든다. 없는 주소·한 시간에 3번 넘음이면 None.
    부른 쪽은 결과와 상관없이 같은 답을 해 주소 등록 여부가 드러나지 않게 한다."""
    try:
        cleaned = clean_email(email)
    except ValidationError:
        return None
    row = conn.execute(
        "SELECT id, display_name FROM users WHERE email = ? AND is_active = 1", (cleaned,)
    ).fetchone()
    if row is None:
        return None
    token = secrets.token_urlsafe(RESET_TOKEN_BYTES)
    with transaction(conn):
        recent = conn.execute(
            "SELECT COUNT(*) FROM password_resets WHERE user_id = ? AND created_at > ?",
            (row["id"], iso(now - timedelta(hours=1))),
        ).fetchone()[0]
        if recent >= RESET_LIMIT_PER_HOUR:
            return None
        conn.execute(
            "INSERT INTO password_resets (user_id, token_hash, created_at, expires_at)"
            " VALUES (?, ?, ?, ?)",
            (
                row["id"],
                _token_hash(token),
                iso(now),
                iso(now + timedelta(minutes=RESET_MINUTES)),
            ),
        )
    return ResetMail(email=cleaned, display_name=row["display_name"], token=token)


def reset_password(conn: sqlite3.Connection, token: str, new_password: str, now: datetime) -> None:
    """링크의 토큰으로 비밀번호를 다시 정한다. 예전 세션은 session_token 이 바뀌어 끊기고,
    로그인 잠금과 그 사람의 다른 링크도 끝난다."""
    validate_password(new_password)
    expired = ValidationError("링크가 맞지 않거나 시간이 지났어요. 비밀번호 찾기를 다시 해 주세요.")
    if not token or len(token) > MAX_TOKEN_LEN:
        raise expired
    with transaction(conn):
        row = conn.execute(
            "SELECT r.id, r.user_id, r.expires_at, r.used_at, u.login_id FROM password_resets r"
            " JOIN users u ON u.id = r.user_id WHERE r.token_hash = ? AND u.is_active = 1",
            (_token_hash(token),),
        ).fetchone()
        if row is None or row["used_at"] or datetime.fromisoformat(row["expires_at"]) <= now:
            raise expired
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_password), row["user_id"]),
        )
        conn.execute(
            "UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
            (iso(now), row["user_id"]),
        )
        conn.execute("DELETE FROM login_failures WHERE login_id = ?", (row["login_id"],))
