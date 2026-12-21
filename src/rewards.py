"""B23 rewards: 화면을 열 때 한 번 부르는 check-in — 출석 코인과 끝난 스프린트 성적 코인.

- 출석(F94): 설정 시간대의 하루에 처음 열면 1코인.
- 성적(F93): 종료일이 지난 스프린트의 성적(F48 도장, 완료율)을 처음 열릴 때 굳히고, 그 스프린트에서
  일을 하나라도 완료한 사람이 열 때마다 아직 안 받았으면 성적만큼 준다. 서버에 예약 작업이 없어도
  사람마다 받는 순간에 알림이 붙는다 (DESIGN 8. 택하지 않은 대안).
"""

import sqlite3
from datetime import date, datetime

from src import coins
from src.board import sprint_tasks
from src.board_rules import progress
from src.db import iso, row_dict, transaction
from src.report import GRADE_LOWEST, GRADE_STEPS, grade_of

# 1주 스프린트의 성적별 코인 (미정 64). 사용자가 고른 A+·A·B·C·D·F 사이의 B+·C+ 는 가운데 값
GRADE_COINS = {"A+": 10, "A": 8, "B+": 7, "B": 6, "C+": 5, "C": 4, "D": 2, "F": 0}
# 기간에 비례하되 4주에서 멈춘다 (미정 71: 아주 긴 스프린트 하나로 코인이 몰리지 않게)
WEEK_DAYS = 7
MAX_REWARD_DAYS = 28
MIN_GRADE_COINS = 1  # 1주보다 짧아도 F 가 아니면 하나는 준다
ROUND_HALF = 0.5
ATTENDANCE_COINS = 1
# 이 기능 전에 끝난 스프린트에는 주지 않는다 (미정 66: 지난 스프린트에 한꺼번에 쏟아지지 않게)
REWARD_FROM = date(2026, 12, 21)
# 성적 코인 장부의 ref = "sprint:<스프린트 id>:<만든 시각>". sprints.id 는 AUTOINCREMENT 가 아니라
# 가장 최근 스프린트를 가진 교실을 없애면 같은 id 가 다시 쓰이므로 만든 시각을 섞는다
SPRINT_REF_PREFIX = "sprint:"
SPRINT_REF_SEPARATOR = ":"

if set(GRADE_COINS) != {grade for _, grade in GRADE_STEPS} | {GRADE_LOWEST}:
    raise SystemExit("GRADE_COINS 가 성적표(report.GRADE_STEPS)와 맞지 않아요.")


def grade_coins(grade: str | None, days: int) -> int:
    """성적과 기간(일)으로 줄 코인: 1주 값 × 기간 ÷ 7 반올림(.5 올림), 최소 1, 4주에서 멈춤."""
    weekly = GRADE_COINS.get(grade, 0) if grade else 0
    if weekly <= 0:
        return 0
    scaled = weekly * min(days, MAX_REWARD_DAYS) / WEEK_DAYS
    return max(MIN_GRADE_COINS, int(scaled + ROUND_HALF))


def settle(conn: sqlite3.Connection, sprint_id: int, now: datetime) -> dict:
    """스프린트 성적·기간을 처음이면 지금 것으로 정해 굳히고, 이미 굳었으면 그대로 돌려준다."""
    found = _result(conn, sprint_id)
    if found is not None:
        return found
    counts = progress(sprint_tasks(conn, sprint_id))
    # 두 사람이 동시에 열어도 먼저 넣은 한 줄만 남는다
    conn.execute(
        "INSERT OR IGNORE INTO sprint_results"
        " (sprint_id, grade, percent, total, settled_at, days) VALUES (?, ?, ?, ?, ?, ?)",
        (
            sprint_id,
            grade_of(counts["percent"], counts["total"]),
            counts["percent"],
            counts["total"],
            iso(now),
            _sprint_days(conn, sprint_id),
        ),
    )
    return _result(conn, sprint_id)


def _sprint_days(conn: sqlite3.Connection, sprint_id: int) -> int:
    """시작일~종료일 일수 (둘 다 넣어 셈)."""
    row = conn.execute(
        "SELECT start_date, end_date FROM sprints WHERE id = ?", (sprint_id,)
    ).fetchone()
    start, end = date.fromisoformat(row["start_date"]), date.fromisoformat(row["end_date"])
    return (end - start).days + 1


def _result(conn: sqlite3.Connection, sprint_id: int) -> dict | None:
    row = conn.execute(
        "SELECT sprint_id, grade, percent, total, settled_at, days FROM sprint_results"
        " WHERE sprint_id = ?",
        (sprint_id,),
    ).fetchone()
    result = row_dict(row)
    if result is not None and result["days"] is None:
        result["days"] = _sprint_days(conn, sprint_id)  # 판 18 전에 굳힌 줄
    return result


def check_in(conn: sqlite3.Connection, user_id: int, today: date, now: datetime) -> list[dict]:
    """출석과 받을 성적 코인을 주고, 이번에 새로 준 것만 돌려준다 (이미 받았으면 빈 목록)."""
    with transaction(conn):
        gains = []
        if coins.award_once(
            conn, user_id, coins.REASON_ATTENDANCE, today.isoformat(), ATTENDANCE_COINS
        ):
            gains.append({"kind": "attendance", "amount": ATTENDANCE_COINS})
        for sprint in _finished_sprints_of(conn, user_id, today):
            gain = _grade_gain(conn, user_id, sprint, now)
            if gain is not None:
                gains.append(gain)
        return gains


def _grade_gain(conn: sqlite3.Connection, user_id: int, sprint: dict, now: datetime) -> dict | None:
    result = settle(conn, sprint["id"], now)
    grade, days = result["grade"], result["days"]
    amount = grade_coins(grade, days)
    if amount <= 0:
        return None
    ref = f"{SPRINT_REF_PREFIX}{sprint['id']}{SPRINT_REF_SEPARATOR}{sprint['created_at']}"
    if not coins.award_once(conn, user_id, coins.REASON_SPRINT_GRADE, ref, amount):
        return None
    return {
        "kind": "sprint_grade",
        "amount": amount,
        "grade": grade,
        "room": sprint["room"],
        "sprint_number": sprint["number"],
        "days": days,
    }


def _finished_sprints_of(conn: sqlite3.Connection, user_id: int, today: date) -> list[dict]:
    """아직 성적 코인을 안 받은, 종료일이 지난(REWARD_FROM 이후 종료) 스프린트 중 내가 셈에 드는
    일을 완료한 것. 교실을 떠났어도 완료한 일 기준으로 받는다 (DESIGN B23)."""
    rows = conn.execute(
        "SELECT DISTINCT s.id, s.number, s.created_at, p.name AS room FROM sprints s"
        " JOIN projects p ON p.id = s.project_id"
        " JOIN tasks t ON t.sprint_id = s.id"
        " WHERE t.completed_by = ? AND t.status = 'done'"
        " AND t.discarded_at IS NULL AND t.carried_to_id IS NULL"
        " AND s.end_date < ? AND s.end_date >= ?"
        " AND NOT EXISTS (SELECT 1 FROM coin_ledger c WHERE c.user_id = ?"
        " AND c.reason = ? AND c.ref = ? || s.id || ? || s.created_at)"
        " ORDER BY s.end_date, s.id",
        (
            user_id,
            today.isoformat(),
            REWARD_FROM.isoformat(),
            user_id,
            coins.REASON_SPRINT_GRADE,
            SPRINT_REF_PREFIX,
            SPRINT_REF_SEPARATOR,
        ),
    ).fetchall()
    return [dict(row) for row in rows]
