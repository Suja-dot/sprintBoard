"""B2 db 블록 시험: 스키마·외래키·트랜잭션."""

import json
import sqlite3

import pytest

from src.db import SCHEMA_VERSION, connect, init_schema, transaction


def test_schema_created_and_rerun_is_harmless(tmp_path):
    conn = connect(tmp_path / "a.db")
    init_schema(conn)
    init_schema(conn)
    tables = {
        row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert {
        "users",
        "projects",
        "memberships",
        "sprints",
        "tasks",
        "task_history",
        "memos",
        "minutes",
        "characters",
        "login_failures",
    } <= tables
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_foreign_keys_enforced(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO memos (project_id, author_id, anonymous, text, color, created_at)"
            " VALUES (999, 999, 1, 'x', 'yellow', 'now')"
        )


def test_transaction_rolls_back_on_error(conn):
    with pytest.raises(RuntimeError), transaction(conn):
        conn.execute(
            "INSERT INTO users (login_id, password_hash, display_name, created_at)"
            " VALUES ('ghost', 'h', '유령', 'now')"
        )
        raise RuntimeError("중간 실패")
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_nested_transaction_joins_outer(conn):
    with pytest.raises(RuntimeError), transaction(conn):
        with transaction(conn):
            conn.execute(
                "INSERT INTO users (login_id, password_hash, display_name, created_at)"
                " VALUES ('inner', 'h', '안', 'now')"
            )
        raise RuntimeError("바깥에서 실패")
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_version_1_database_is_upgraded(tmp_path):
    # 판 1 DB(메모 자리 칸·쓰는 중 표가 없음)를 열면 빠진 것만 더하고 데이터는 그대로 둔다.
    conn = connect(tmp_path / "old.db")
    conn.executescript(
        "CREATE TABLE memos (id INTEGER PRIMARY KEY, project_id INTEGER, author_id INTEGER,"
        " anonymous INTEGER, text TEXT, color TEXT, created_at TEXT, removed_by INTEGER,"
        " removed_at TEXT);"
        "INSERT INTO memos VALUES (1, 1, 1, 1, '예전 메모', 'yellow', 'now', NULL, NULL);"
        "PRAGMA user_version = 1;"
    )
    init_schema(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(memos)")}
    assert {"pos_x", "pos_y", "pin_hash", "pin_failures"} <= columns
    assert conn.execute("SELECT pin_failures FROM memos").fetchone()[0] == 0
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert "writers" in tables
    assert conn.execute("SELECT text FROM memos").fetchone()[0] == "예전 메모"
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_3_memo_writers_become_writers(tmp_path):
    # 판 3 의 memo_writers(쓰는 중, 45초면 사라지는 줄)는 버리고 메모·할 일이 함께 쓰는 writers 로
    # 바꾼다.
    conn = connect(tmp_path / "v3.db")
    init_schema(conn)
    conn.executescript(
        "DROP TABLE writers;"
        "CREATE TABLE memo_writers (project_id INTEGER, user_id INTEGER, seen_at TEXT,"
        " PRIMARY KEY (project_id, user_id));"
        "INSERT INTO memo_writers VALUES (1, 1, 'now');"
        "PRAGMA user_version = 3;"
    )
    init_schema(conn)
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert "memo_writers" not in tables
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(writers)")}
    assert columns == {"project_id", "user_id", "spot", "seen_at"}
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_2_rooms_become_classrooms(tmp_path):
    conn = connect(tmp_path / "v2.db")
    init_schema(conn)
    conn.execute("PRAGMA user_version = 2")
    conn.execute(
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now')"
    )
    conn.execute(
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('사무실방', 'office', 1, 'now')"
    )
    init_schema(conn)
    assert conn.execute("SELECT room_theme FROM projects").fetchone()[0] == "classroom"
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_6_desk_layout_column_is_dropped(tmp_path):
    # 판 6 에서 잠깐 더했던 책상 배치(줄·모둠) 칸은 판 7 에서 뺀다. 방은 그대로 남는다.
    conn = connect(tmp_path / "v6.db")
    init_schema(conn)
    conn.executescript(
        "INSERT INTO users (login_id, password_hash, display_name, created_at) VALUES ('a', 'h',"
        " '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES ('방', 'classroom',"
        " 1, 'now');"
        "ALTER TABLE projects ADD COLUMN desk_layout TEXT NOT NULL DEFAULT 'rows';"
        "UPDATE projects SET desk_layout = 'pods';"
        "PRAGMA user_version = 6;"
    )
    init_schema(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(projects)")}
    assert "desk_layout" not in columns
    assert conn.execute("SELECT name FROM projects").fetchone()[0] == "방"
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def test_version_7_tasks_gain_purged_at(tmp_path):
    # 판 8: 쓰레기통 비우기는 지우지 않고 purged_at 만 찍는다. 이미 있던 일은 그대로 남는다.
    conn = connect(tmp_path / "v7.db")
    init_schema(conn)
    conn.executescript(
        "ALTER TABLE tasks DROP COLUMN purged_at;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at) VALUES ('a', 'h',"
        " '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES ('방', 'classroom',"
        " 1, 'now');"
        "PRAGMA user_version = 7;"
    )
    assert "purged_at" not in {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
    init_schema(conn)
    assert "purged_at" in {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
    assert conn.execute("SELECT name FROM projects").fetchone()[0] == "방"
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_8_gives_coins_for_already_done_tasks(tmp_path):
    # 판 9: 코인 장부가 생기며, 이미 완료한 일(버리지 않은 것)은 완료한 사람에게 1개씩 준다. 다시
    # 올려도 두 번 주지 않는다.
    conn = connect(tmp_path / "v8.db")
    init_schema(conn)
    conn.executescript(
        "DROP TABLE coin_ledger;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at) VALUES ('a', 'h',"
        " '가', 'now');"
        "INSERT INTO users (login_id, password_hash, display_name, created_at) VALUES ('b', 'h',"
        " '나', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES ('방', 'classroom',"
        " 1, 'now');"
        "INSERT INTO sprints (project_id, number, start_date, end_date, created_by, created_at)"
        " VALUES (1, 1, '2026-12-01', '2026-12-12', 1, 'now');"
    )
    task = (
        "INSERT INTO tasks (sprint_id, title, status, priority, position, requester_kind,"
        " created_by,"
        " created_at, completed_by, completed_at, discarded_at, carried_from_id)"
        " VALUES (1, ?, ?, 2, ?, 'all', 1, 'now', ?, ?, ?, ?)"
    )
    conn.execute(task, ("가 끝냄", "done", 1, 1, "2026-12-02T01:00:00+00:00", None, None))
    conn.execute(task, ("가 또 끝냄", "done", 2, 1, "2026-12-03T01:00:00+00:00", None, None))
    conn.execute(task, ("나 끝냄", "done", 3, 2, "2026-12-03T02:00:00+00:00", None, None))
    conn.execute(task, ("끝내고 버림", "done", 4, 2, "2026-12-03T03:00:00+00:00", "now", None))
    conn.execute(task, ("하는 중", "doing", 5, None, None, None, None))
    conn.execute("PRAGMA user_version = 8")
    init_schema(conn)
    rows = conn.execute(
        "SELECT user_id, amount, reason, task_id, created_at FROM coin_ledger ORDER BY id"
    ).fetchall()
    assert [tuple(row) for row in rows] == [
        (1, 1, "task_done", 1, "2026-12-02T01:00:00+00:00"),
        (1, 1, "task_done", 2, "2026-12-03T01:00:00+00:00"),
        (2, 1, "task_done", 3, "2026-12-03T02:00:00+00:00"),
    ]
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.execute("PRAGMA user_version = 8")
    init_schema(conn)
    assert conn.execute("SELECT COUNT(*) FROM coin_ledger").fetchone()[0] == 3
    conn.close()


def test_version_9_gains_invite_code_and_hall_tables(tmp_path):
    # 판 10: 예전 projects 표에 초대 코드 칸(부분 UNIQUE)을 더하고 잠금·복도 표를 만든다.
    # 방은 그대로 남는다.
    conn = connect(tmp_path / "v9.db")
    conn.executescript(
        "CREATE TABLE users (id INTEGER PRIMARY KEY, login_id TEXT NOT NULL UNIQUE,"
        " password_hash TEXT NOT NULL, display_name TEXT NOT NULL,"
        " is_admin INTEGER NOT NULL DEFAULT 0, is_active INTEGER NOT NULL DEFAULT 1,"
        " created_at TEXT NOT NULL, ai_key TEXT);"
        "CREATE TABLE projects (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,"
        " room_theme TEXT NOT NULL, board_version INTEGER NOT NULL DEFAULT 0,"
        " created_by INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL);"
        "INSERT INTO users (login_id, password_hash, display_name, created_at) VALUES ('a', 'h',"
        " '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES ('방', 'classroom',"
        " 1, 'now');"
        "PRAGMA user_version = 9;"
    )
    init_schema(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(projects)")}
    assert {"invite_code", "invite_created_at", "invite_created_by"} <= columns
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert {"join_failures", "hall_presence", "idx_projects_invite_code"} <= tables
    assert conn.execute("SELECT name, invite_code FROM projects").fetchone()[:] == ("방", None)
    conn.execute("UPDATE projects SET invite_code = 'ABCDEFGH'")
    conn.execute(
        "INSERT INTO projects (name, room_theme, created_by, created_at) VALUES ('옆방',"
        " 'classroom', 1, 'now')"
    )
    with pytest.raises(sqlite3.IntegrityError):  # 같은 코드는 두 교실에 있을 수 없다
        conn.execute("UPDATE projects SET invite_code = 'ABCDEFGH' WHERE name = '옆방'")
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_10_gains_email_notes_notices_and_seen_marks(tmp_path):
    # 판 11: 사용자에 이메일·공지 본 때, 참여에 보드 본 때 칸, 비밀번호 찾기·쪽지·공지 표.
    # 올리기 전의 참여는 지금 본 것으로 채워 예전 일이 '새 일'로 깜박이지 않게 한다.
    conn = connect(tmp_path / "v10.db")
    init_schema(conn)
    conn.executescript(
        "DROP INDEX idx_users_email; ALTER TABLE users DROP COLUMN email;"
        "ALTER TABLE users DROP COLUMN notices_seen_at;"
        "ALTER TABLE memberships DROP COLUMN board_seen_at;"
        "DROP TABLE password_resets; DROP TABLE notes; DROP TABLE notices;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방', 'classroom', 1, 'now');"
        "INSERT INTO memberships (project_id, user_id, role, status, requested_at)"
        " VALUES (1, 1, 'owner', 'approved', 'now');"
        "PRAGMA user_version = 10;"
    )
    init_schema(conn)
    user_columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
    assert {"email", "notices_seen_at"} <= user_columns
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert {"password_resets", "notes", "notices", "idx_users_email"} <= tables
    seen = conn.execute("SELECT board_seen_at FROM memberships").fetchone()[0]
    assert seen is not None
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_11_gains_shop_and_looks(tmp_path):
    # 판 12: 장부 CHECK 에 'purchase' 를 더하려고 표를 새로 만들어 옮기고(줄·색인 그대로),
    # 산 상품 표를 만들고, 예전 캐릭터(프리셋·색·소품)를 같은 모습의 look 으로 채운다.
    conn = connect(tmp_path / "v11.db")
    init_schema(conn)
    conn.executescript(
        "DROP TABLE inventory; DROP TABLE coin_ledger;"
        "ALTER TABLE characters DROP COLUMN look_json;"
        "ALTER TABLE characters DROP COLUMN desk_json;"
        "CREATE TABLE coin_ledger (id INTEGER PRIMARY KEY,"
        " user_id INTEGER NOT NULL REFERENCES users(id), amount INTEGER NOT NULL,"
        " reason TEXT NOT NULL CHECK (reason IN ('task_done')),"
        " task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL, created_at TEXT NOT NULL);"
        "CREATE INDEX idx_coin_ledger_user ON coin_ledger (user_id);"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO coin_ledger (user_id, amount, reason, created_at)"
        " VALUES (1, 3, 'task_done', 'now');"
        "INSERT INTO characters (user_id, kind, preset_key, colors_json, accessory, updated_at)"
        " VALUES (1, 'preset', 'kitty',"
        ' \'{"skin": "#ffffff", "hair": "#000000", "outfit": "#123456"}\', \'glasses\', \'now\');'
        "PRAGMA user_version = 11;"
    )
    init_schema(conn)
    look = json.loads(conn.execute("SELECT look_json FROM characters").fetchone()[0])
    assert (look["base"], look["glasses"], look["colors"]["outfit"]) == ("cat", "round", "#123456")
    assert conn.execute("SELECT SUM(amount) FROM coin_ledger").fetchone()[0] == 3
    conn.execute(
        "INSERT INTO coin_ledger (user_id, amount, reason, item_id, created_at)"
        " VALUES (1, -2, 'purchase', 'cap', 'now')"
    )
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert {"inventory", "idx_coin_ledger_user", "idx_coin_ledger_task_done"} <= tables
    assert "coin_ledger_v11" not in tables
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def test_version_11_upgrade_resumes_after_being_cut_off(tmp_path):
    # 판 12 올리기가 예전 장부를 비켜 둔 뒤 끊기면 비켜 둔 표가 원본으로 남는다. 다음 시작에서
    # 이름 바꾸기 오류 없이 이어서 하고, 반쯤 옮긴 새 장부 줄을 두 번 세지 않는다.
    conn = connect(tmp_path / "cut.db")
    init_schema(conn)
    conn.executescript(
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "CREATE TABLE coin_ledger_v11 (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,"
        " amount INTEGER NOT NULL, reason TEXT NOT NULL, task_id INTEGER,"
        " created_at TEXT NOT NULL);"
        "INSERT INTO coin_ledger_v11 (user_id, amount, reason, created_at)"
        " VALUES (1, 3, 'task_done', 'now'), (1, 2, 'task_done', 'now');"
        "INSERT INTO coin_ledger (id, user_id, amount, reason, created_at)"
        " VALUES (1, 1, 3, 'task_done', 'now');"
        "PRAGMA user_version = 11;"
    )
    init_schema(conn)
    assert conn.execute("SELECT SUM(amount) FROM coin_ledger").fetchone()[0] == 5
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert "coin_ledger_v11" not in tables
    assert {"idx_coin_ledger_user", "idx_coin_ledger_task_done"} <= tables
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    conn.close()


def test_version_12_gains_room_items(tmp_path):
    # 판 13 (3단계): 교실 치장 표만 더한다. 다른 표의 줄은 그대로.
    conn = connect(tmp_path / "v12.db")
    init_schema(conn)
    conn.executescript(
        "DROP TABLE room_items;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방', 'classroom', 1, 'now');"
        "INSERT INTO inventory (user_id, item_id, price_paid, bought_at)"
        " VALUES (1, 'cap', 8, 'now');"
        "PRAGMA user_version = 12;"
    )
    init_schema(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(room_items)")}
    assert {"project_id", "item_id", "variant", "bought_by", "price_paid", "placed"} <= columns
    assert conn.execute("SELECT item_id FROM inventory").fetchone()[0] == "cap"
    assert conn.execute("SELECT name FROM projects").fetchone()[0] == "방"
    conn.execute(
        "INSERT INTO room_items (project_id, item_id, bought_by, price_paid, bought_at)"
        " VALUES (1, 'sofa', 1, 40, 'now')"
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO room_items (project_id, item_id, bought_by, price_paid, bought_at)"
            " VALUES (1, 'sofa', 1, 40, 'now')"
        )
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def _v13_with_room_pets(path):
    """판 13 DB: 교실로 산 동물(같은 사람이 두 교실에 같은 고양이)과 가구가 있다."""
    conn = connect(path)
    init_schema(conn)
    conn.executescript(
        "ALTER TABLE inventory DROP COLUMN variant;"
        # CHECK 가 붙은 칸은 DROP COLUMN 이 안 돼 판 13 모양으로 다시 만든다
        "DROP TABLE hall_presence;"
        "CREATE TABLE hall_presence (user_id INTEGER PRIMARY KEY REFERENCES users(id),"
        " entered_at TEXT NOT NULL, seen_at TEXT NOT NULL);"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now'), ('b', 'h', '나', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방1', 'classroom', 1, 'now'), ('방2', 'classroom', 1, 'now');"
        "INSERT INTO room_items (project_id, item_id, variant, bought_by, price_paid, bought_at)"
        " VALUES (1, 'cat', 'black', 1, 60, '2026-12-01'),"
        " (2, 'cat', 'cheese', 1, 60, '2026-12-02'),"
        " (1, 'hamster', NULL, 2, 40, '2026-12-03'), (1, 'sofa', NULL, 2, 40, '2026-12-03');"
        "INSERT INTO hall_presence (user_id, entered_at, seen_at) VALUES (1, 'now', 'now');"
        "PRAGMA user_version = 13;"
    )
    return conn


def test_version_13_moves_room_pets_to_their_buyers(tmp_path):
    # 판 14 (4차 F54·F56): 동물은 산 사람 것, 털색·장소 칸이 생긴다
    conn = _v13_with_room_pets(tmp_path / "v13.db")
    init_schema(conn)
    owned = conn.execute(
        "SELECT user_id, item_id, variant, price_paid FROM inventory ORDER BY user_id, item_id"
    ).fetchall()
    # 같은 사람이 두 교실에 산 고양이는 먼저 산 것 하나만
    assert [tuple(row) for row in owned] == [(1, "cat", "black", 60), (2, "hamster", None, 40)]
    left = [row["item_id"] for row in conn.execute("SELECT item_id FROM room_items")]
    assert left == ["sofa"]  # 가구는 그대로 교실 것
    hall = conn.execute("SELECT place, browsing FROM hall_presence").fetchone()
    assert (hall["place"], hall["browsing"]) == ("hall", 0)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE hall_presence SET place = 'roof'")
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def _v14_with_furniture(path):
    """판 14 DB: 자리 칸이 없고, 놓인 가구 둘·넣어 둔 가구 하나·바닥재가 있다."""
    conn = connect(path)
    init_schema(conn)
    conn.executescript(
        "ALTER TABLE room_items DROP COLUMN pos_x;"
        "ALTER TABLE room_items DROP COLUMN pos_y;"
        "ALTER TABLE room_items DROP COLUMN facing;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방1', 'classroom', 1, 'now');"
        "INSERT INTO room_items (project_id, item_id, variant, bought_by, price_paid, bought_at,"
        " placed) VALUES (1, 'sofa', NULL, 1, 40, 'now', 1), (1, 'tv', NULL, 1, 40, 'now', 1),"
        " (1, 'bookshelf', NULL, 1, 15, 'now', 0), (1, 'floor_wood', NULL, 1, 15, 'now', 1);"
        "PRAGMA user_version = 14;"
    )
    return conn


def test_version_14_gives_placed_furniture_lounge_spots(tmp_path):
    # 판 15 (8차 F87): 놓인 가구는 데이터 파일 순서로 겹치지 않는 빈자리, 나머지는 자리 없음
    from src.room_layout import Box, overlaps

    conn = _v14_with_furniture(tmp_path / "v14.db")
    init_schema(conn)
    rows = {
        row["item_id"]: row
        for row in conn.execute("SELECT item_id, placed, pos_x, pos_y FROM room_items")
    }
    assert (rows["sofa"]["pos_x"], rows["sofa"]["pos_y"]) == (0, 0)
    sofa = Box(0, 0, 7, 3)
    tv = Box(rows["tv"]["pos_x"], rows["tv"]["pos_y"], 5, 2)
    assert not overlaps(sofa, tv, gap=1)
    for stored in ("bookshelf", "floor_wood"):
        assert (rows[stored]["pos_x"], rows[stored]["pos_y"]) == (None, None)
    assert rows["bookshelf"]["placed"] == 0 and rows["floor_wood"]["placed"] == 1
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def test_version_15_keeps_spots_and_faces_front(tmp_path):
    # 판 16 (8차 F92): 방향 칸이 생기고 있던 가구는 모두 앞모습, 자리는 그대로
    conn = connect(tmp_path / "v15.db")
    init_schema(conn)
    conn.executescript(
        "ALTER TABLE room_items DROP COLUMN facing;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방1', 'classroom', 1, 'now');"
        "INSERT INTO room_items (project_id, item_id, variant, bought_by, price_paid, bought_at,"
        " placed, pos_x, pos_y) VALUES (1, 'sofa', NULL, 1, 40, 'now', 1, 20, 4);"
        "PRAGMA user_version = 15;"
    )
    init_schema(conn)
    row = conn.execute("SELECT pos_x, pos_y, facing FROM room_items").fetchone()
    assert tuple(row) == (20, 4, "front")
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def _v16_with_ledger_and_memos(path):
    """판 16 모양: 장부 CHECK 에 출석·성적이 없고 ref 칸이 없으며, 메모에 stack 이 없다."""
    conn = connect(path)
    init_schema(conn)
    conn.executescript(
        "DROP INDEX idx_coin_ledger_ref;"
        "DROP TABLE coin_ledger;"
        "CREATE TABLE coin_ledger (id INTEGER PRIMARY KEY,"
        " user_id INTEGER NOT NULL REFERENCES users(id), amount INTEGER NOT NULL,"
        " reason TEXT NOT NULL CHECK (reason IN ('task_done', 'purchase')),"
        " task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL, item_id TEXT,"
        " created_at TEXT NOT NULL);"
        "CREATE UNIQUE INDEX idx_coin_ledger_task_done ON coin_ledger (task_id)"
        " WHERE reason = 'task_done';"
        "DROP TABLE sprint_results;"
        "DROP TABLE idea_items;"
        "ALTER TABLE memos DROP COLUMN stack;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방1', 'classroom', 1, 'now');"
        "INSERT INTO coin_ledger (user_id, amount, reason, item_id, created_at)"
        " VALUES (1, 5, 'task_done', NULL, 't1'), (1, -3, 'purchase', 'beanie', 't2');"
        "INSERT INTO memos (project_id, author_id, anonymous, text, color, created_at)"
        " VALUES (1, 1, 1, '먼저', 'pink', 'now'), (1, 1, 1, '나중', 'mint', 'now');"
        "PRAGMA user_version = 16;"
    )
    return conn


def test_version_16_rebuilds_ledger_and_orders_memos(tmp_path):
    # 판 17 (9차 F93·F94·F97·F99): 장부 줄 그대로 + 출석·성적 reason·ref, 메모 순서 = 번호순
    conn = _v16_with_ledger_and_memos(tmp_path / "v16.db")
    init_schema(conn)
    rows = conn.execute(
        "SELECT user_id, amount, reason, item_id, created_at FROM coin_ledger ORDER BY id"
    ).fetchall()
    assert [tuple(row) for row in rows] == [
        (1, 5, "task_done", None, "t1"),
        (1, -3, "purchase", "beanie", "t2"),
    ]
    add = (
        "INSERT INTO coin_ledger (user_id, amount, reason, ref, created_at)"
        " VALUES (1, 1, ?, ?, 'x')"
    )
    conn.execute(add, ("attendance", "2027-01-01"))
    conn.execute(add, ("sprint_grade", "sprint:1"))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(add, ("attendance", "2027-01-01"))
    stacks = conn.execute("SELECT id, stack FROM memos ORDER BY id").fetchall()
    assert all(row["stack"] == row["id"] for row in stacks)
    tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert {"sprint_results", "idea_items", "coin_ledger_v11"} & tables == {
        "sprint_results",
        "idea_items",
    }
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()


def test_version_17_adds_days_to_settled_results(tmp_path):
    # 판 18 (9차 고침 4, F93 기간 비례): 굳힌 성적 줄은 그대로, days 칸이 생기고 예전 줄은 NULL
    conn = connect(tmp_path / "v17.db")
    init_schema(conn)
    conn.executescript(
        "ALTER TABLE sprint_results DROP COLUMN days;"
        "INSERT INTO users (login_id, password_hash, display_name, created_at)"
        " VALUES ('a', 'h', '가', 'now');"
        "INSERT INTO projects (name, room_theme, created_by, created_at)"
        " VALUES ('방1', 'classroom', 1, 'now');"
        "INSERT INTO sprints (project_id, number, start_date, end_date, created_by, created_at)"
        " VALUES (1, 1, '2027-01-01', '2027-01-10', 1, 'now');"
        "INSERT INTO sprint_results (sprint_id, grade, percent, total, settled_at)"
        " VALUES (1, 'A', 90, 10, 'then');"
        "PRAGMA user_version = 17;"
    )
    init_schema(conn)
    row = conn.execute("SELECT grade, percent, total, days FROM sprint_results").fetchone()
    assert tuple(row) == ("A", 90, 10, None)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 18
    conn.close()
