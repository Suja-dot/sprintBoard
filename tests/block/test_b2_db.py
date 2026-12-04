"""B2 db 블록 시험: 스키마·외래키·트랜잭션."""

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
