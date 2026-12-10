"""계정 입력 검증과 로그인 잠금 계산 단위 시험."""

from datetime import datetime, timedelta, timezone

import pytest

from src import accounts
from src.errors import ValidationError

NOW = datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("login_id", ["abcd", "user_01", "A" * 20])
def test_valid_login_ids(login_id):
    assert accounts.validate_login_id(login_id) == login_id


@pytest.mark.parametrize("login_id", ["abc", "A" * 21, "한글아이디", "a b c d", "", "x@y.z"])
def test_invalid_login_ids(login_id):
    with pytest.raises(ValidationError):
        accounts.validate_login_id(login_id)


def test_password_length():
    assert accounts.validate_password("12345678")
    with pytest.raises(ValidationError):
        accounts.validate_password("1234567")
    with pytest.raises(ValidationError):
        accounts.validate_password("x" * (accounts.MAX_PASSWORD_LEN + 1))


def test_display_name_trimmed_and_limited():
    assert accounts.validate_display_name("  수진 ") == "수진"
    with pytest.raises(ValidationError):
        accounts.validate_display_name("   ")
    with pytest.raises(ValidationError):
        accounts.validate_display_name("가" * 21)


def test_failures_lock_on_fifth():
    count, locked = 0, None
    for _ in range(accounts.MAX_FAILURES - 1):
        count, locked = accounts.next_failure_state(count, NOW)
        assert locked is None
    count, locked = accounts.next_failure_state(count, NOW)
    assert count == 0
    assert datetime.fromisoformat(locked) == NOW + timedelta(minutes=accounts.LOCK_MINUTES)


def test_remaining_lock_minutes():
    until = (NOW + timedelta(minutes=4, seconds=10)).isoformat()
    assert accounts.remaining_lock_minutes(until, NOW) == 5
    assert accounts.remaining_lock_minutes(until, NOW + timedelta(minutes=5)) == 0
    assert accounts.remaining_lock_minutes(None, NOW) == 0


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(" NewBie@Example.com ", "newbie@example.com"), ("a.b+c@x.co.kr", "a.b+c@x.co.kr")],
)
def test_clean_email_trims_and_lowers(raw, expected):
    assert accounts.clean_email(raw) == expected


@pytest.mark.parametrize(
    "raw", [None, "", "   ", "no-at-sign", "a@b", "a b@c.com", "a@@b.com", "x" * 250 + "@a.com"]
)
def test_clean_email_rejects(raw):
    with pytest.raises(ValidationError):
        accounts.clean_email(raw)

