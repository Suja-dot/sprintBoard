"""B23 rewards 단위 시험: 성적별 코인 표와 기간 비례 (DB 없음, 9차 F93)."""

import pytest

from src import report, rewards


def test_grade_coins_cover_every_grade():
    grades = [grade for _, grade in report.GRADE_STEPS] + [report.GRADE_LOWEST]
    assert set(rewards.GRADE_COINS) == set(grades)


def test_better_grade_never_pays_less():
    grades = [grade for _, grade in report.GRADE_STEPS] + [report.GRADE_LOWEST]
    amounts = [rewards.GRADE_COINS[grade] for grade in grades]
    assert amounts == sorted(amounts, reverse=True)


def test_user_chosen_amounts():
    """2026-12-21 사용자 결정 A+ 10 · A 8 · B 6 · C 4 · D 2 · F 0 (B+·C+ 는 사이 값)."""
    chosen = {"A+": 10, "A": 8, "B": 6, "C": 4, "D": 2, "F": 0}
    assert {grade: rewards.GRADE_COINS[grade] for grade in chosen} == chosen
    assert rewards.GRADE_COINS["B+"] == 7 and rewards.GRADE_COINS["C+"] == 5


@pytest.mark.parametrize(
    ("grade", "days", "coins"),
    [
        ("A+", 7, 10),  # 1주는 표 값 그대로
        ("B", 7, 6),
        ("A+", 14, 20),  # 2주 2배
        ("A+", 28, 40),  # 4주 4배
        ("A+", 35, 40),  # 4주에서 멈춤
        ("A+", 3, 4),  # 4.29 → 4
        ("A+", 4, 6),  # 5.71 → 6 (반올림)
        ("D", 1, 1),  # 0.29 지만 F 가 아니면 최소 1
        ("F", 14, 0),
        (None, 14, 0),  # 일이 없어 성적이 없음
    ],
)
def test_grade_coins_scale_with_sprint_length(grade, days, coins):
    """2026-12-21 사용자 결정: 1주 기준 비례, 최대 4주 (미정 71)."""
    assert rewards.grade_coins(grade, days) == coins
