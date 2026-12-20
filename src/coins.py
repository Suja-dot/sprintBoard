"""코인: 할 일을 완료한 사람에게 우선순위에 따라 급해요 3 · 곧 해요 2 · 여유 있어요 1개
(2026-12-10, 그 전에는 모두 1개 — 이미 받은 코인은 그대로). 교실을 가리지 않고 사람마다 모인다.

- 한 일에는 한 번만 준다. 다음 스프린트로 넘어간 일은 처음 일까지 거슬러 올라가 같은 일로 본다
  (완료 칸 안에서 순서만 바꾸거나, 되돌렸다가 다시 완료해도 더 주지 않는다).
- 준 코인은 일을 버리거나 되돌려도 다시 걷지 않는다.
- 쓰는 곳은 매점이다 (2026-12-10 2단계, B20 shop). 사면 장부에 음수 줄('purchase')이 남는다.
- 출석·스프린트 성적 코인(2026-12-21 9차, B23 rewards)은 `ref` 로 한 번만 준다.
"""

import sqlite3

from src.db import utc_now_iso
from src.models import PRIORITY_HIGH, PRIORITY_LOW, PRIORITY_NORMAL

REASON_TASK_DONE = "task_done"
REASON_PURCHASE = "purchase"
REASON_ATTENDANCE = "attendance"
REASON_SPRINT_GRADE = "sprint_grade"
COINS_BY_PRIORITY = {PRIORITY_HIGH: 3, PRIORITY_NORMAL: 2, PRIORITY_LOW: 1}
LEGACY_TASK_DONE_COINS = 1  # 판 9 로 올릴 때 이미 완료한 일에 준 수 (그때 규칙)


def task_done_amount(priority: int) -> int:
    """완료로 옮기는 순간의 우선순위로 정한 코인 수."""
    return COINS_BY_PRIORITY[priority]


def chain_root(conn: sqlite3.Connection, task_id: int) -> int:
    """이월된 일이면 처음 스프린트의 일 번호까지 거슬러 올라간다."""
    seen = {task_id}
    current = task_id
    while True:
        row = conn.execute("SELECT carried_from_id FROM tasks WHERE id = ?", (current,)).fetchone()
        parent = row["carried_from_id"] if row is not None else None
        if parent is None or parent in seen:
            return current
        seen.add(parent)
        current = parent


def award_task_done(
    conn: sqlite3.Connection, user_id: int, task_id: int, amount: int, at: str | None = None
) -> bool:
    """완료한 사람에게 코인 amount 개를 준다. 이 일(사슬)로 이미 줬으면 주지 않고 False."""
    cursor = conn.execute(
        "INSERT OR IGNORE INTO coin_ledger (user_id, amount, reason, task_id, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (
            user_id,
            amount,
            REASON_TASK_DONE,
            chain_root(conn, task_id),
            at or utc_now_iso(),
        ),
    )
    return cursor.rowcount == 1


def spend_for_item(
    conn: sqlite3.Connection, user_id: int, item_id: str, price: int, at: str
) -> None:
    """매점에서 산 값만큼 뺀다. 잔액 확인은 부르는 쪽(shop.buy)이 같은 트랜잭션에서 한다."""
    conn.execute(
        "INSERT INTO coin_ledger (user_id, amount, reason, item_id, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, -price, REASON_PURCHASE, item_id, at),
    )


def award_once(conn: sqlite3.Connection, user_id: int, reason: str, ref: str, amount: int) -> bool:
    """reason·ref 로 한 번만 주는 코인 (출석은 날짜, 성적은 스프린트). 이미 줬으면 False."""
    cursor = conn.execute(
        "INSERT OR IGNORE INTO coin_ledger (user_id, amount, reason, ref, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, reason, ref, utc_now_iso()),
    )
    return cursor.rowcount == 1


def coins_of(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM coin_ledger WHERE user_id = ?", (user_id,)
    ).fetchone()
    return int(row["total"])


def backfill_done_tasks(conn: sqlite3.Connection) -> int:
    """판 9: 코인이 생기기 전에 이미 완료한 일에도 코인을 준다 (버리지 않은 완료 일만). 준 수를
    돌려준다.
    """
    rows = conn.execute(
        "SELECT id, completed_by, completed_at FROM tasks"
        " WHERE status = 'done' AND completed_by IS NOT NULL AND discarded_at IS NULL"
        " ORDER BY completed_at, id"
    ).fetchall()
    return sum(
        award_task_done(
            conn, row["completed_by"], row["id"], LEGACY_TASK_DONE_COINS, row["completed_at"]
        )
        for row in rows
    )
