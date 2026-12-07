"""초대 코드 순수 함수 시험: 만들기·정규화·보이는 모양·틀린 코드 잠금 계산 (F4)."""

from datetime import datetime, timedelta, timezone

import pytest

from src import invite_code
from src.errors import ValidationError

NOW = datetime(2026, 12, 7, 3, 0, tzinfo=timezone.utc)
CONFUSING = "0O1IL"


def test_alphabet_has_31_letters_without_confusing_ones():
    assert len(invite_code.ALPHABET) == len(set(invite_code.ALPHABET)) == 31
    assert not set(CONFUSING) & set(invite_code.ALPHABET)
    assert invite_code.ALPHABET.upper() == invite_code.ALPHABET


def test_new_codes_are_eight_allowed_letters_and_differ():
    codes = {invite_code.new_code() for _ in range(200)}
    assert len(codes) == 200
    for code in codes:
        assert len(code) == invite_code.CODE_LENGTH
        assert set(code) <= set(invite_code.ALPHABET)


@pytest.mark.parametrize(
    "typed", ["ABCD-EFGH", "abcd-efgh", "ABCDEFGH", " abcd efgh ", "AbCd-\tEfGh", "ab-cd-ef-gh"]
)
def test_normalize_ignores_case_hyphens_and_spaces(typed):
    assert invite_code.normalize(typed) == "ABCDEFGH"


@pytest.mark.parametrize(
    "typed", [None, "", "ABCDEFG", "ABCDEFGHJ", "ABCD-EFG0", "ABCD-EFGI", "가나다라마바사아"]
)
def test_normalize_rejects_wrong_length_or_letters(typed):
    with pytest.raises(ValidationError, match="8자"):
        invite_code.normalize(typed)


def test_display_splits_in_two_groups():
    assert invite_code.display("ABCDEFGH") == "ABCD-EFGH"
    code = invite_code.new_code()
    assert invite_code.normalize(invite_code.display(code)) == code


def test_failures_count_within_window_then_lock():
    count, start, locked = invite_code.next_failure(0, None, NOW)
    assert (count, locked) == (1, None) and start == NOW.isoformat(timespec="seconds")
    for expected in (2, 3, 4):
        count, start, locked = invite_code.next_failure(count, start, NOW + timedelta(minutes=2))
        assert (count, locked) == (expected, None)
    count, start, locked = invite_code.next_failure(count, start, NOW + timedelta(minutes=9))
    assert (count, start) == (0, None)
    assert locked == (NOW + timedelta(minutes=19)).isoformat(timespec="seconds")


def test_failures_restart_after_window():
    start = NOW.isoformat(timespec="seconds")
    later = NOW + timedelta(minutes=10)
    count, new_start, locked = invite_code.next_failure(4, start, later)
    assert (count, locked) == (1, None)
    assert new_start == later.isoformat(timespec="seconds")
