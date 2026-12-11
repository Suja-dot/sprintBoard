"""지금 무언가를 쓰는 중인 사람 (교실 그림에 그 자리에서 쓰는 모습으로 보인다).

쓰는 자리(spot)는 둘이다.
- "memo": 메모 쓰기 창을 연 사람은 메모판 앞에서 메모를 쓴다.
- "task": 할 일 붙이기 창을 연 사람은 화이트보드 앞에서 보드를 보며 포스트잇을 쓴다.
창이 열린 동안 화면이 되풀이해 알리고(seen_at), 오래 소식이 없으면(창·탭을 닫음) 거둔다.
한 사람은 한 교실에서 한 자리에서만 쓴다 (나중에 연 창의 자리를 따른다).

복도에 지금 있는 사람(F25)도 같은 방식이다: 복도 화면이 3초마다 알리고(hall_here), 15초 소식이
없거나 교실·매점으로 떠나면(hall_leave) 빠진다. 서버는 누가 있는지만 알고, 걷는 자리·이야기
상대는 화면마다 따로 정한다. 4차(F56)부터 매점도 같은 표로 센다 — 사람은 복도·매점 중 한 곳에만
있고(place), 매점에서는 진열대를 보는 중인지(browsing)도 함께 알린다.
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from src import characters, shop
from src.db import transaction, utc_now, utc_now_iso
from src.errors import ValidationError
from src.projects import bump_version, can_see_photo, require_member

SPOT_MEMO = "memo"
SPOT_TASK = "task"
SPOTS = (SPOT_MEMO, SPOT_TASK)
# 쓰는 중인 화면은 이보다 자주 알린다. 이만큼 소식이 없으면(창을 닫음) 쓰는 모습을 거둔다.
WRITING_TTL = timedelta(seconds=45)
# 복도 화면은 3초마다 알린다. 이만큼 소식이 없으면(탭을 닫거나 숨김) 복도에서 빠진다.
HALL_TTL = timedelta(seconds=15)
PLACE_HALL = "hall"
PLACE_SHOP = "shop"
PLACES = (PLACE_HALL, PLACE_SHOP)


@dataclass(frozen=True)
class Here:
    """복도·매점 신호: 어디에 있는지, 매점이면 진열대를 보는 중인지."""

    place: str = PLACE_HALL
    browsing: bool = False


def check_place(place: object) -> str:
    if place not in PLACES:
        raise ValidationError("알 수 없는 장소예요.")
    return str(place)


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


# --- 복도에 지금 있는 사람 (F25) ---------------------------------------------------------------
def _hall_cutoff(now: datetime) -> str:
    return (now - HALL_TTL).isoformat(timespec="seconds")


def hall_here(
    conn: sqlite3.Connection, user_id: int, now: datetime, here: Here | None = None
) -> None:
    """복도(또는 매점)를 보고 있다는 신호. 소식이 끊긴 줄은 이때 함께 지운다(따로 청소하지 않는다).

    끊겼다 돌아온 사람과 장소를 옮긴 사람은 들어온 때(entered_at)가 새로 정해진다 — 다른 화면에는
    새로 걸어 들어온다.
    """
    here = here or Here()
    place = check_place(here.place)
    stamp = now.isoformat(timespec="seconds")
    with transaction(conn):
        conn.execute("DELETE FROM hall_presence WHERE seen_at < ?", (_hall_cutoff(now),))
        conn.execute(
            "INSERT INTO hall_presence (user_id, entered_at, seen_at, place, browsing)"
            " VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET seen_at = excluded.seen_at,"
            " browsing = excluded.browsing, place = excluded.place,"
            " entered_at = CASE WHEN place = excluded.place THEN entered_at"
            " ELSE excluded.entered_at END",
            (user_id, stamp, stamp, place, int(bool(here.browsing))),
        )


def hall_leave(conn: sqlite3.Connection, user_id: int) -> None:
    """교실로 들어가거나 매점으로 내려가면 바로 복도에서 빠진다."""
    with transaction(conn):
        conn.execute("DELETE FROM hall_presence WHERE user_id = ?", (user_id,))


def hall_people(
    conn: sqlite3.Connection, viewer_id: int, now: datetime, place: str = PLACE_HALL
) -> list[dict]:
    """지금 그 장소(복도·매점)에 있는 다른 사람들(나는 빼고, 중지된 계정도 빼고), 들어온 순서.

    사진 얼굴은 같은 교실 사람·관리자에게만 보인다(`/avatars` 권한과 같다). 아니면 프리셋 모습만.
    사람마다 데리고 다니는 동물(F54)과 매점 진열대를 보는 중인지(F56)를 함께 싣는다.
    """
    rows = conn.execute(
        "SELECT h.user_id, u.display_name, h.entered_at, h.browsing FROM hall_presence h"
        " JOIN users u ON u.id = h.user_id"
        " WHERE h.user_id != ? AND u.is_active = 1 AND h.seen_at >= ? AND h.place = ?"
        " ORDER BY h.entered_at, h.user_id",
        (viewer_id, _hall_cutoff(now), check_place(place)),
    ).fetchall()
    people = []
    for row in rows:
        character = characters.get_character(conn, row["user_id"])
        if character["has_photo"]:
            visible = can_see_photo(conn, viewer_id, row["user_id"])
            character = characters.with_photo_url(character, row["user_id"], visible=visible)
        people.append(
            {
                "id": row["user_id"],
                "name": row["display_name"],
                "character": character,
                "since": row["entered_at"],
                "browsing": bool(row["browsing"]),
                "pets": shop.my_pets(conn, row["user_id"]),
            }
        )
    return people
