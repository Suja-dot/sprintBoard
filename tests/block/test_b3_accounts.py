"""B3 accounts 블록 시험: 가입·로그인·잠금·관리자 관리."""

from datetime import datetime, timedelta, timezone

import pytest

from src import accounts
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import UserChanges
from tests.conftest import PASSWORD

NOW = datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc)
NEW_PASSWORD = "new-password-1"  # noqa: S105 - 시험용 값


def test_signup_then_login(conn):
    user = accounts.signup(conn, "sujin", PASSWORD, " 수진 ", "sujin@example.com")
    assert user.display_name == "수진"
    assert not user.is_admin
    assert accounts.authenticate(conn, "sujin", PASSWORD, NOW).id == user.id


def test_only_hash_stored(conn):
    accounts.signup(conn, "sujin", PASSWORD, "수진", "sujin@example.com")
    stored = conn.execute("SELECT password_hash FROM users").fetchone()[0]
    assert PASSWORD not in stored
    assert stored.startswith(("scrypt:", "pbkdf2:"))


def test_duplicate_login_id(conn):
    accounts.signup(conn, "sujin", PASSWORD, "수진", "sujin@example.com")
    with pytest.raises(ValidationError, match="이미"):
        accounts.signup(conn, "sujin", PASSWORD, "또수진", "sujin@example.com")


def test_wrong_password_and_unknown_id_same_message(conn):
    accounts.signup(conn, "sujin", PASSWORD, "수진", "sujin@example.com")
    with pytest.raises(ValidationError) as wrong:
        accounts.authenticate(conn, "sujin", "wrong-password", NOW)
    with pytest.raises(ValidationError) as unknown:
        accounts.authenticate(conn, "nobody", PASSWORD, NOW)
    assert wrong.value.message == unknown.value.message == accounts.LOGIN_FAILED_MSG


def test_lock_after_five_failures_then_unlock(conn):
    accounts.signup(conn, "sujin", PASSWORD, "수진", "sujin@example.com")
    for _ in range(accounts.MAX_FAILURES):
        with pytest.raises(ValidationError):
            accounts.authenticate(conn, "sujin", "bad-password", NOW)
    with pytest.raises(PermissionDenied, match="분 뒤"):
        accounts.authenticate(conn, "sujin", PASSWORD, NOW + timedelta(minutes=1))
    later = NOW + timedelta(minutes=accounts.LOCK_MINUTES, seconds=1)
    assert accounts.authenticate(conn, "sujin", PASSWORD, later).login_id == "sujin"


def test_inactive_user_rejected(conn, people):
    changes = UserChanges(is_active=False)
    accounts.admin_update_user(conn, people["admin"].id, people["member"].id, changes)
    with pytest.raises(PermissionDenied, match="중지"):
        accounts.authenticate(conn, "member", PASSWORD, NOW)


def test_admin_reset_password(conn, people):
    changes = UserChanges(new_password=NEW_PASSWORD)
    accounts.admin_update_user(conn, people["admin"].id, people["member"].id, changes)
    assert accounts.authenticate(conn, "member", NEW_PASSWORD, NOW).login_id == "member"


def test_non_admin_cannot_manage(conn, people):
    with pytest.raises(PermissionDenied):
        accounts.admin_update_user(
            conn, people["owner"].id, people["member"].id, UserChanges(is_admin=True)
        )
    with pytest.raises(PermissionDenied):
        accounts.list_users(conn, people["member"].id)


def test_admin_cannot_lock_self_out(conn, people):
    with pytest.raises(ValidationError, match="자기 계정"):
        accounts.admin_update_user(
            conn, people["admin"].id, people["admin"].id, UserChanges(is_admin=False)
        )


def test_change_password_needs_old(conn, people):
    with pytest.raises(ValidationError, match="지금 비밀번호"):
        accounts.change_password(conn, people["member"].id, "nope-nope", "another-pass")
    accounts.change_password(conn, people["member"].id, PASSWORD, "another-pass")
    assert accounts.authenticate(conn, "member", "another-pass", NOW)


def test_get_unknown_user(conn):
    with pytest.raises(NotFound):
        accounts.get_user(conn, 12345)


def test_malformed_login_id_not_recorded(conn):
    with pytest.raises(ValidationError):
        accounts.authenticate(conn, "x" * 5000, PASSWORD, NOW)
    assert conn.execute("SELECT COUNT(*) FROM login_failures").fetchone()[0] == 0


def test_session_token_changes_with_password(conn, people):
    before = accounts.session_token(conn, people["member"].id)
    accounts.change_password(conn, people["member"].id, PASSWORD, NEW_PASSWORD)
    assert accounts.session_token(conn, people["member"].id) != before


def test_change_display_name_keeps_login_id(conn):
    user = accounts.signup(conn, "sujin", PASSWORD, "수진", "sujin@example.com")
    renamed = accounts.change_display_name(conn, user.id, "  수진이  ")
    assert (renamed.display_name, renamed.login_id) == ("수진이", "sujin")
    assert accounts.authenticate(conn, "sujin", PASSWORD, NOW).display_name == "수진이"
    for bad in ("", "   ", "가" * (accounts.MAX_NAME_LEN + 1)):
        with pytest.raises(ValidationError):
            accounts.change_display_name(conn, user.id, bad)


# --- 이메일·비밀번호 찾기 (F26) ------------------------------------------------------------------
def test_signup_email_optional_but_unique(conn):
    nomail = accounts.signup(conn, "nomail", PASSWORD, "메일없음", "")
    other = accounts.signup(conn, "nomail2", PASSWORD, "메일없음2", None)
    assert accounts.email_of(conn, nomail.id) is None and accounts.email_of(conn, other.id) is None
    with pytest.raises(ValidationError, match="모양"):
        accounts.signup(conn, "badmail", PASSWORD, "틀린메일", "not-mail")
    accounts.signup(conn, "first", PASSWORD, "첫째", "Same@Example.com")
    with pytest.raises(ValidationError, match="이메일"):
        accounts.signup(conn, "second", PASSWORD, "둘째", "same@example.com")
    # 겹쳐서 실패한 가입은 계정도 남기지 않는다
    with pytest.raises(ValidationError, match="맞지 않아요"):
        accounts.authenticate(conn, "second", PASSWORD, NOW)


def test_set_email_checks_password(conn, people):
    member = people["member"]
    with pytest.raises(ValidationError):
        accounts.set_email(conn, member.id, "wrong-password", "new@example.com")
    accounts.set_email(conn, member.id, PASSWORD, "New@Example.com")
    assert accounts.email_of(conn, member.id) == "new@example.com"
    with pytest.raises(ValidationError):
        accounts.set_email(conn, member.id, PASSWORD, "owner@example.com")
    accounts.set_email(conn, member.id, PASSWORD, "  ")  # 빈칸이면 지운다
    assert accounts.email_of(conn, member.id) is None


def test_reset_request_unknown_or_inactive_gives_nothing(conn, people):
    assert accounts.request_password_reset(conn, "nobody@example.com", NOW) is None
    assert accounts.request_password_reset(conn, "not an email", NOW) is None
    accounts.admin_update_user(
        conn, people["admin"].id, people["member"].id, UserChanges(is_active=False)
    )
    assert accounts.request_password_reset(conn, "member@example.com", NOW) is None


def test_reset_limit_three_per_hour(conn, people):
    for _ in range(accounts.RESET_LIMIT_PER_HOUR):
        assert accounts.request_password_reset(conn, "member@example.com", NOW)
    assert accounts.request_password_reset(conn, "member@example.com", NOW) is None
    assert accounts.request_password_reset(conn, "member@example.com", NOW + timedelta(hours=1))


def test_reset_password_flow(conn, people):
    member = people["member"]
    old_token = accounts.session_token(conn, member.id)
    for _ in range(accounts.MAX_FAILURES):
        with pytest.raises((ValidationError, PermissionDenied)):
            accounts.authenticate(conn, "member", "wrong-password", NOW)
    mail = accounts.request_password_reset(conn, " MEMBER@example.com ", NOW)
    assert mail.email == "member@example.com" and mail.display_name == "참여"
    stored = conn.execute("SELECT token_hash FROM password_resets").fetchone()["token_hash"]
    assert mail.token not in stored  # DB 에는 해시만
    accounts.reset_password(conn, mail.token, NEW_PASSWORD, NOW + timedelta(minutes=5))
    assert accounts.session_token(conn, member.id) != old_token  # 예전 세션은 끊긴다
    assert accounts.authenticate(conn, "member", NEW_PASSWORD, NOW + timedelta(minutes=6))
    with pytest.raises(ValidationError, match="링크"):
        accounts.reset_password(conn, mail.token, "again-password", NOW + timedelta(minutes=7))


def test_reset_ends_other_links_and_expires(conn, people):
    first = accounts.request_password_reset(conn, "member@example.com", NOW)
    second = accounts.request_password_reset(conn, "member@example.com", NOW)
    accounts.reset_password(conn, second.token, NEW_PASSWORD, NOW)
    with pytest.raises(ValidationError):
        accounts.reset_password(conn, first.token, "other-password", NOW)
    late = accounts.request_password_reset(conn, "owner@example.com", NOW)
    with pytest.raises(ValidationError):
        accounts.reset_password(
            conn, late.token, NEW_PASSWORD, NOW + timedelta(minutes=accounts.RESET_MINUTES)
        )
    with pytest.raises(ValidationError):
        accounts.reset_password(conn, "", NEW_PASSWORD, NOW)
