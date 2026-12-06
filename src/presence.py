"""지금 무언가를 쓰는 중인 사람 (교실 그림에 그 자리에서 쓰는 모습으로 보인다).

쓰는 자리(spot)는 둘이다.
- "memo": 메모 쓰기 창을 연 사람은 메모판 앞에서 메모를 쓴다.
- "task": 할 일 붙이기 창을 연 사람은 화이트보드 앞에서 보드를 보며 포스트잇을 쓴다.
창이 열린 동안 화면이 되풀이해 알리고(seen_at), 오래 소식이 없으면(창·탭을 닫음) 거둔다.
한 사람은 한 교실에서 한 자리에서만 쓴다 (나중에 연 창의 자리를 따른다).
"""

import sqlite3
from datetime import timedelta

from src.db import transaction, utc_now, utc_now_iso
from src.errors import ValidationError
from src.projects import bump_version, require_member

SPOT_MEMO = "memo"
SPOT_TASK = "task"
SPOTS = (SPOT_MEMO, SPOT_TASK)
# 쓰는 중인 화면은 이보다 자주 알린다. 이만큼 소식이 없으면(창을 닫음) 쓰는 모습을 거둔다.
WRITING_TTL = timedelta(seconds=45)


def _cutoff() -> str:
    return (utc_now() - WRITING_TTL).isoformat(timespec="seconds")


def _check_spot(spot: str | None) -> str:
    if spot not in SPOTS:
        raise ValidationError("어디에서 쓰는지(memo·task) 알려 주세요.")
    return spot


def stop_writing(conn: sqlite3.Connection, user_id: int, project_id: int, spot: str) -> bool:
    """그 자리에서 쓰는 모습을 거둔다 (다른 자리에서 쓰는 중이면 그대로). 거뒀으면 True.
    부르는 쪽의 트랜잭션 안에서 쓴다 (메모를 붙이거나 할 일을 붙일 때)."""
    return bool(
        conn.execute(
            "DELETE FROM writers WHERE project_id = ? AND user_id = ? AND spot = ?",
            (project_id, user_id, spot),
        ).rowcount
    )


def set_writing(
    conn: sqlite3.Connection, actor_id: int, project_id: int, spot: str, writing: bool
) -> None:
    """쓰기 창을 열면 True(쓰는 동안 되풀이해 알림), 닫으면 False. 모습이 바뀔 때만 보드 버전을
    올린다.
    """
    spot = _check_spot(spot)
    require_member(conn, actor_id, project_id)
    with transaction(conn):
        if writing:
            before = conn.execute(
                "SELECT spot FROM writers WHERE project_id = ? AND user_id = ?",
                (project_id, actor_id),
            ).fetchone()
            conn.execute(
                "INSERT INTO writers (project_id, user_id, spot, seen_at) VALUES (?, ?, ?, ?)"
                " ON CONFLICT(project_id, user_id) DO UPDATE SET spot = excluded.spot, seen_at ="
                " excluded.seen_at",
                (project_id, actor_id, spot, utc_now_iso()),
            )
            changed = before is None or before["spot"] != spot
        else:
            changed = stop_writing(conn, actor_id, project_id, spot)
        if changed:
            bump_version(conn, project_id)


def expire_writers(conn: sqlite3.Connection, project_id: int) -> bool:
    """소식이 끊긴 '쓰는 중'을 거둔다. 거둔 게 있으면 보드 버전을 올리고 True (폴링마다 불린다)."""
    cutoff = _cutoff()
    stale = conn.execute(
        "SELECT 1 FROM writers WHERE project_id = ? AND seen_at < ? LIMIT 1",
        (project_id, cutoff),
    ).fetchone()
    if stale is None:
        return False
    with transaction(conn):
        gone = conn.execute(
            "DELETE FROM writers WHERE project_id = ? AND seen_at < ?", (project_id, cutoff)
        ).rowcount
        if gone:
            bump_version(conn, project_id)
    return bool(gone)


def writer_spots(conn: sqlite3.Connection, project_id: int) -> dict[int, str]:
    """{사람 id: 쓰는 자리}. 소식이 끊긴 줄은 뺀다."""
    rows = conn.execute(
        "SELECT user_id, spot FROM writers WHERE project_id = ? AND seen_at >= ?",
        (project_id, _cutoff()),
    ).fetchall()
    return {row["user_id"]: row["spot"] for row in rows}
