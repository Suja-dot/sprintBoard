-- sprintBoard 스키마 v1. 시각은 UTC ISO8601, 날짜는 YYYY-MM-DD.
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    login_id      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name  TEXT NOT NULL,
    is_admin      INTEGER NOT NULL DEFAULT 0,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS login_failures (
    login_id     TEXT PRIMARY KEY,
    count        INTEGER NOT NULL,
    locked_until TEXT
);

CREATE TABLE IF NOT EXISTS characters (
    user_id     INTEGER PRIMARY KEY REFERENCES users(id),
    kind        TEXT NOT NULL CHECK (kind IN ('preset', 'upload')),
    preset_key  TEXT NOT NULL,
    colors_json TEXT NOT NULL,
    accessory   TEXT NOT NULL DEFAULT 'none',
    image_png   BLOB,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    room_theme    TEXT NOT NULL CHECK (room_theme IN ('office', 'classroom')),
    board_version INTEGER NOT NULL DEFAULT 0,
    created_by    INTEGER NOT NULL REFERENCES users(id),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memberships (
    project_id   INTEGER NOT NULL REFERENCES projects(id),
    user_id      INTEGER NOT NULL REFERENCES users(id),
    role         TEXT NOT NULL CHECK (role IN ('owner', 'member')),
    status       TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    requested_at TEXT NOT NULL,
    decided_by   INTEGER REFERENCES users(id),
    decided_at   TEXT,
    PRIMARY KEY (project_id, user_id)
);

CREATE TABLE IF NOT EXISTS sprints (
    id         INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id),
    number     INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date   TEXT NOT NULL,
    created_by INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL,
    UNIQUE (project_id, number)
);

CREATE TABLE IF NOT EXISTS minutes (
    id          INTEGER PRIMARY KEY,
    sprint_id   INTEGER NOT NULL REFERENCES sprints(id),
    uploaded_by INTEGER NOT NULL REFERENCES users(id),
    filename    TEXT NOT NULL,
    content     TEXT NOT NULL,
    parser      TEXT NOT NULL CHECK (parser IN ('rule', 'llm')),
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY,
    sprint_id       INTEGER NOT NULL REFERENCES sprints(id),
    title           TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL CHECK (status IN ('todo', 'doing', 'review', 'done')),
    priority        INTEGER NOT NULL CHECK (priority IN (1, 2, 3)),
    position        REAL NOT NULL,
    requester_kind  TEXT NOT NULL CHECK (requester_kind IN ('user', 'all')),
    requester_id    INTEGER REFERENCES users(id),
    created_by      INTEGER NOT NULL REFERENCES users(id),
    created_at      TEXT NOT NULL,
    assignee_id     INTEGER REFERENCES users(id),
    result          TEXT,
    completed_by    INTEGER REFERENCES users(id),
    completed_at    TEXT,
    discarded_by    INTEGER REFERENCES users(id),
    discarded_at    TEXT,
    discard_reason  TEXT,
    carried_from_id INTEGER REFERENCES tasks(id),
    carried_to_id   INTEGER REFERENCES tasks(id),
    minutes_id      INTEGER REFERENCES minutes(id),
    version         INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_tasks_sprint ON tasks (sprint_id);

CREATE TABLE IF NOT EXISTS task_history (
    id            INTEGER PRIMARY KEY,
    task_id       INTEGER NOT NULL REFERENCES tasks(id),
    actor_id      INTEGER NOT NULL REFERENCES users(id),
    action        TEXT NOT NULL
                  CHECK (action IN ('create', 'edit', 'move', 'discard', 'restore', 'carry')),
    from_status   TEXT,
    to_status     TEXT,
    from_priority INTEGER,
    to_priority   INTEGER,
    from_assignee INTEGER REFERENCES users(id),
    to_assignee   INTEGER REFERENCES users(id),
    detail        TEXT,
    at            TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_history_task ON task_history (task_id);

CREATE TABLE IF NOT EXISTS memos (
    id         INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id),
    author_id  INTEGER NOT NULL REFERENCES users(id),
    anonymous  INTEGER NOT NULL,
    text       TEXT NOT NULL,
    color      TEXT NOT NULL,
    created_at TEXT NOT NULL,
    removed_by INTEGER REFERENCES users(id),
    removed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_memos_project ON memos (project_id);
