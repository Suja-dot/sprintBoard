"""B23 rewards 단위 시험: 성적별 코인 표 (DB 없음, 9차 F93)."""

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
