"""B2 db: SQLite 연결, 스키마, 트랜잭션 도우미."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_FILE = Path(__file__).with_name("schema.sql")
SCHEMA_VERSION = 18  # 판 18 (9차 고침 4): 굳힌 성적에 스프린트 기간. 판 17: 출석·성적 코인 등
COINS_VERSION = 9  # 코인 장부가 생긴 판: 이보다 예전 DB 를 올릴 때 이미 완료한 일에 코인을 채운다
INVITE_VERSION = 10  # 초대 코드가 생긴 판: 이보다 예전 DB 를 올릴 때 기다리던 참여 요청을 지운다
SEEN_VERSION = 11  # '새 일' 표시가 생긴 판: 예전 DB 를 올릴 때 지금까지의 일은 이미 본 것으로 둔다
# 매점이 생긴 판: 장부 CHECK 를 바꾸려고 표를 새로 만들고, 캐릭터를 모습(look)으로 옮긴다
SHOP_VERSION = 12
PETS_VERSION = 14  # 애완동물이 사람 것이 된 판: 예전 교실 동물을 산 사람의 가진 것으로 옮긴다
LAYOUT_VERSION = 15  # 쉼터 가구 자리가 생긴 판: 이미 놓인 가구에 빈자리를 준다
# 장부에 출석·성적 코인(ref 칸)이 생긴 판: 장부 CHECK 를 바꾸려 표를 다시 만들고 메모 순서를 채운다
LEDGER_REF_VERSION = 17
LEDGER_BACKUP = "coin_ledger_v11"  # 판 12 로 올리는 동안 예전 장부를 잠깐 두는 이름
BUSY_TIMEOUT_MS = 5000
# 예전 판에서 이미 있는 표에 더한 칸 (새 표는 schema.sql 의 IF NOT EXISTS 가 만든다)
ADDED_COLUMNS = (
    ("memos", "pos_x", "REAL"),  # 판 2
    ("memos", "pos_y", "REAL"),  # 판 2
    ("memos", "pin_hash", "TEXT"),  # 판 3: 메모 떼기 비밀번호(4자리)의 해시
    ("memos", "pin_failures", "INTEGER NOT NULL DEFAULT 0"),  # 판 3: 비밀번호를 틀린 횟수
    ("users", "ai_key", "TEXT"),  # 판 5: 내 정보에서 등록한 AI(Anthropic) API 키 (암호화, ai_keys)
    ("tasks", "purged_at", "TEXT"),  # 판 8: 쓰레기통 비우기
    ("projects", "invite_code", "TEXT"),  # 판 10: 초대 코드 (부분 UNIQUE 색인은 schema.sql)
    ("projects", "invite_created_at", "TEXT"),  # 판 10
    ("projects", "invite_created_by", "INTEGER REFERENCES users(id)"),  # 판 10
    ("users", "email", "TEXT"),  # 판 11: 비밀번호 찾기 (부분 UNIQUE 색인은 schema.sql)
    ("users", "notices_seen_at", "TEXT"),  # 판 11: 공지 목록을 마지막으로 연 때
    ("memberships", "board_seen_at", "TEXT"),  # 판 11: 교실 보드를 마지막으로 받은 때
    ("characters", "look_json", "TEXT"),  # 판 12: 바탕·옷장 모습
    ("characters", "desk_json", "TEXT"),  # 판 12: 내 책상
    ("inventory", "variant", "TEXT"),  # 판 14: 애완동물 털색
    # 판 14: 복도·매점 신호 (F56)
    ("hall_presence", "place", "TEXT NOT NULL DEFAULT 'hall' CHECK (place IN ('hall', 'shop'))"),
    ("hall_presence", "browsing", "INTEGER NOT NULL DEFAULT 0 CHECK (browsing IN (0, 1))"),
    ("room_items", "pos_x", "INTEGER"),  # 판 15: 쉼터 바닥 칸 자리 (F87)
    ("room_items", "pos_y", "INTEGER"),  # 판 15
    ("room_items", "facing", "TEXT NOT NULL DEFAULT 'front'"),  # 판 16: 가구 방향 (F92)
    ("memos", "stack", "INTEGER NOT NULL DEFAULT 0"),  # 판 17: 쌓는 순서, 큰 것이 위 (F97)
    ("sprint_results", "days", "INTEGER"),  # 판 18: 굳힐 때의 스프린트 기간 (F93 기간 비례)
)


def connect(db_path: Path) -> sqlite3.Connection:
    """자동 커밋 모드로 연다. 쓰기는 transaction() 으로 묶는다."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    return conn


def _add_column(conn: sqlite3.Connection, table: str, column: str, declaration: str) -> None:
    names = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    # 표가 아직 없으면(아주 예전 판) schema.sql 이 그 칸까지 넣어 새로 만든다
    if names and column not in names:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


def _drop_column(conn: sqlite3.Connection, table: str, column: str) -> None:
    names = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column in names:
        conn.execute(f"ALTER TABLE {table} DROP COLUMN {column}")


def init_schema(conn: sqlite3.Connection) -> None:
    """새 DB 는 schema.sql 로 최신 판을 만들고, 예전 판 DB 는 빠진 칸·표만 더해 올린다."""
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    if current >= SCHEMA_VERSION:
        return
    if current >= 1:
        for table, column, declaration in ADDED_COLUMNS:
            _add_column(conn, table, column, declaration)
        _set_aside_ledger(conn, current)
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    if current >= 1:
        _upgrade_rows(conn, current)
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    found = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return found is not None


def _set_aside_ledger(conn: sqlite3.Connection, current: int) -> None:
    """판 12·17: SQLite 는 CHECK 를 고칠 수 없어 예전 장부를 다른 이름으로 비켜 두고 색인을 지운다.

    그러면 schema.sql 이 새 장부와 색인을 만들고, _upgrade_rows 가 줄을 옮긴 뒤 예전 표를 지운다.
    지난번 올리기가 중간에 끊겨 비켜 둔 표가 남아 있으면 그것이 원본이므로, 반쯤 채운 새 장부를
    지우고 이어서 한다.
    """
    if current >= LEDGER_REF_VERSION:
        return
    if _table_exists(conn, LEDGER_BACKUP):
        conn.execute("DROP TABLE IF EXISTS coin_ledger")
    elif _table_exists(conn, "coin_ledger"):
        conn.execute(f"ALTER TABLE coin_ledger RENAME TO {LEDGER_BACKUP}")
    else:
        return
    conn.execute("DROP INDEX IF EXISTS idx_coin_ledger_user")
    conn.execute("DROP INDEX IF EXISTS idx_coin_ledger_task_done")
    conn.execute("DROP INDEX IF EXISTS idx_coin_ledger_ref")


def _restore_ledger(conn: sqlite3.Connection) -> None:
    if not _table_exists(conn, LEDGER_BACKUP):
        return
    # 예전 판마다 칸이 달라(판 12 에 item_id) 두 표에 다 있는 칸만 옮긴다.
    # 표·칸 이름은 상수와 PRAGMA 결과뿐이라(사용자 입력 아님) 글자로 붙인다
    new_columns = {row["name"] for row in conn.execute("PRAGMA table_info(coin_ledger)")}
    old_columns = [row["name"] for row in conn.execute(f"PRAGMA table_info({LEDGER_BACKUP})")]
    names = ", ".join(name for name in old_columns if name in new_columns)
    conn.execute(
        f"INSERT INTO coin_ledger ({names}) SELECT {names} FROM {LEDGER_BACKUP}"  # noqa: S608
    )
    conn.execute(f"DROP TABLE {LEDGER_BACKUP}")


def _upgrade_rows(conn: sqlite3.Connection, current: int) -> None:
    """예전 판 DB 의 줄을 지금 판의 규칙에 맞게 고친다 (칸·표는 이미 더한 뒤)."""
    # 판 12: 비켜 둔 예전 장부 줄을 새 장부로 먼저 옮긴다 (판 9 채우기가 같은 일을 두 번 주지 않게)
    _restore_ledger(conn)
    # 판 3: 방 테마를 교실 하나로 합쳤다
    conn.execute("UPDATE projects SET room_theme = 'classroom'")
    # 판 4: '쓰는 중' 표를 메모·할 일이 함께 쓰는 writers 로 바꿨다. 45초면 사라지는 줄이라
    # 옮기지 않고 버린다
    conn.execute("DROP TABLE IF EXISTS memo_writers")
    # 판 5: 검증중(review) 칸을 없앴다. 검증중이던 일은 맡은 사람의 진행중으로 옮긴다
    conn.execute("UPDATE tasks SET status = 'doing' WHERE status = 'review'")
    # 판 7: 판 6 에서 더했던 책상 배치(줄·모둠) 칸을 뺐다. 책상은 줄 배치 하나뿐이다
    _drop_column(conn, "projects", "desk_layout")
    if current < COINS_VERSION:
        # 판 9: 코인이 생기기 전에 이미 완료한 일에도 완료한 사람에게 코인을 준다
        from src.coins import backfill_done_tasks

        backfill_done_tasks(conn)
    if current < INVITE_VERSION:
        # 판 10: 참여 요청·승인을 초대 코드로 바꿨다. 기다리던 요청은 받아 줄 화면이 없어 지운다
        # (요청한 사람은 코드를 받아 다시 참여). 내보낸 사람 기록('rejected')은 그대로 둔다
        conn.execute("DELETE FROM memberships WHERE status = 'pending'")
    if current < SEEN_VERSION:
        # 판 11: 올리기 전에 맡은 일까지 '새 일'로 깜박이지 않게 지금 본 것으로 둔다
        conn.execute("UPDATE memberships SET board_seen_at = ?", (utc_now_iso(),))
    if current < SHOP_VERSION:
        # 판 12: 예전 캐릭터(프리셋·색·소품)를 같은 모습의 look 으로
        from src.characters import fill_legacy_looks

        fill_legacy_looks(conn)
    if current < PETS_VERSION:
        _move_room_pets(conn)
    if current < LAYOUT_VERSION:
        # 판 15: 이미 놓인 가구에 데이터 파일 순서로 빈자리를 준다
        from src.room import fill_positions

        fill_positions(conn)
    if current < LEDGER_REF_VERSION:
        # 판 17: 메모는 예전처럼 먼저 붙인 것이 아래에 깔린 순서로 시작한다
        conn.execute("UPDATE memos SET stack = id")


def _move_room_pets(conn: sqlite3.Connection) -> None:
    """판 14: 교실로 산 애완동물을 산 사람의 가진 것으로 옮긴다.

    같은 사람이 같은 동물을 두 교실에 샀으면 먼저 산 것 하나만 남는다
    (장부는 그대로, FEATURES 미정 43).
    """
    from src.shop import PET_SLOTS, catalog

    pet_ids = [entry.id for entry in catalog() if entry.slot in PET_SLOTS]
    marks = ", ".join("?" for _ in pet_ids)
    # marks 는 '?' 자리표뿐이라(값은 바인딩) 글자로 붙인다
    conn.execute(
        "INSERT OR IGNORE INTO inventory (user_id, item_id, variant, price_paid, bought_at)"  # noqa: S608
        f" SELECT bought_by, item_id, variant, price_paid, bought_at FROM room_items"
        f" WHERE item_id IN ({marks}) ORDER BY bought_at",
        pet_ids,
    )
    conn.execute(f"DELETE FROM room_items WHERE item_id IN ({marks})", pet_ids)  # noqa: S608


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """BEGIN IMMEDIATE … COMMIT. 이미 트랜잭션 안이면 바깥 트랜잭션에 합친다(블록끼리 호출할 때)."""
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso(moment: datetime) -> str:
    """DB 에 넣는 시각 글자 (초까지)."""
    return moment.isoformat(timespec="seconds")


def utc_now_iso() -> str:
    return iso(utc_now())


def row_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row is not None else None
