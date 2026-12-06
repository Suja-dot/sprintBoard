"""진행률·D-day·시작일 계산 단위 시험."""

from datetime import date

import pytest

from src.board_rules import progress
from src.errors import ValidationError
from src.sprints import check_range, dday_label, is_editable, is_past, next_start_date

TODAY = date(2026, 12, 4)


def test_progress_empty_is_zero():
    assert progress([]) == {"todo": 0, "doing": 0, "done": 0, "total": 0, "percent": 0}


def test_progress_excludes_discarded_and_carried():
    tasks = [
        {"status": "done"},
        {"status": "done"},
        {"status": "todo"},
        {"status": "doing"},
        {"status": "todo", "discarded_at": "2026-12-01T00:00:00+00:00"},
        {"status": "doing", "carried_to_id": 9},
    ]
    result = progress(tasks)
    assert result["total"] == 4
    assert result["done"] == 2
    assert result["percent"] == 50
    assert result["doing"] == 1


def test_progress_rounds():
    assert progress([{"status": "done"}, {"status": "todo"}, {"status": "todo"}])["percent"] == 33


@pytest.mark.parametrize(
    ("end", "label"),
    [
        (date(2026, 12, 12), "D-8"),
        (date(2026, 12, 5), "D-1"),
        (TODAY, "D-DAY"),
        (date(2026, 12, 3), "D+1"),
        (date(2026, 11, 30), "D+4"),
    ],
)
def test_dday_label(end, label):
    assert dday_label(end, TODAY) == label


def test_first_sprint_needs_start():
    with pytest.raises(ValidationError, match="첫 스프린트"):
        next_start_date(None, None)
    assert next_start_date(None, TODAY) == TODAY


def test_next_sprint_starts_day_after_previous_end():
    previous = {"end_date": date(2026, 12, 31)}
    assert next_start_date(previous, None) == date(2027, 1, 1)
    assert next_start_date(previous, date(2027, 1, 1)) == date(2027, 1, 1)
    with pytest.raises(ValidationError, match="다음날"):
        next_start_date(previous, date(2027, 1, 5))


def test_end_before_start_rejected():
    check_range(TODAY, TODAY)
    with pytest.raises(ValidationError):
        check_range(TODAY, date(2026, 12, 3))


def test_past_is_decided_by_todays_date():
    """지난 스프린트인지는 오늘 날짜로: 종료일이 오늘보다 앞이면 지났다. 끝나는 날 당일은 아직."""
    first = {"id": 1, "end_date": date(2026, 12, 12)}
    second = {"id": 2, "end_date": date(2026, 12, 26)}
    sprints = [first, second]
    assert not is_past(first, date(2026, 12, 12))
    assert is_past(first, date(2026, 12, 13))
    # 다음 스프린트를 미리 만들어 둬도 아직 끝나지 않은 스프린트는 계속 쓴다
    assert is_editable(first, sprints, TODAY)
    assert not is_editable(first, sprints, date(2026, 12, 13))
    # 마지막 스프린트는 종료일이 지나도 다음 스프린트를 만들 때까지 쓴다
    assert is_editable(second, sprints, date(2027, 1, 5))
    assert not is_editable(first, [], TODAY)
