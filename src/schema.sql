-- sprintBoard 스키마 (판은 db.py 의 SCHEMA_VERSION). 시각은 UTC ISO8601, 날짜는 YYYY-MM-DD.
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    login_id      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name  TEXT NOT NULL,
    is_admin      INTEGER NOT NULL DEFAULT 0,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL,
    ai_key        TEXT,  -- 내 정보에서 등록한 AI(Anthropic) API 키. 서버 비밀값으로 암호화해 둔다 (ai_keys)
    email         TEXT,  -- 판 11: 소문자로 정규화한 이메일 (비밀번호 찾기). 예전 계정은 비어 있을 수 있다
    notices_seen_at TEXT  -- 판 11: 공지 목록을 마지막으로 연 때 (새 공지 빨간 점)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users (email) WHERE email IS NOT NULL;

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
    updated_at  TEXT NOT NULL,
    look_json   TEXT,  -- 판 12: 바탕·옷장 모습 (F34·F37). NULL 이면 preset_key·colors·accessory 로 만든다
    desk_json   TEXT   -- 판 12: 내 책상 (F38). NULL 이면 무료 기본
);

CREATE TABLE IF NOT EXISTS projects (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    room_theme    TEXT NOT NULL CHECK (room_theme IN ('office', 'classroom')),  -- 판 3부터 모두 classroom
    board_version INTEGER NOT NULL DEFAULT 0,
    created_by    INTEGER NOT NULL REFERENCES users(id),
    created_at    TEXT NOT NULL,
    -- 판 10: 초대 코드(정규화한 8자, src/invite_code.py). 담당자가 다시 봐야 해서 원문으로 둔다. 끄면 NULL
    invite_code       TEXT,
    invite_created_at TEXT,
    invite_created_by INTEGER REFERENCES users(id)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_projects_invite_code ON projects (invite_code)
    WHERE invite_code IS NOT NULL;

-- 판 10: 'pending'(참여 요청)은 더 만들지 않는다(초대 코드로만 참여). 'rejected' = 내보냄(코드로 다시 들어올 수 있음)
CREATE TABLE IF NOT EXISTS memberships (
    project_id   INTEGER NOT NULL REFERENCES projects(id),
    user_id      INTEGER NOT NULL REFERENCES users(id),
    role         TEXT NOT NULL CHECK (role IN ('owner', 'member')),
    status       TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    requested_at TEXT NOT NULL,
    decided_by   INTEGER REFERENCES users(id),
    decided_at   TEXT,
    board_seen_at TEXT,  -- 판 11: 이 교실 보드를 마지막으로 받은 때 (복도 문의 '새 일' 쪽지)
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
    -- review(검증중)는 예전 판에만 있었다. 지금은 해야할일·진행중·완료만 쓴다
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
    purged_at       TEXT,  -- 판 8: 쓰레기통을 비운 때 (쓰레기통에서 빠지고 되살릴 수 없다)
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
    removed_at TEXT,
    pos_x      REAL,   -- 메모판 위 자리 0~1 (왼쪽→오른쪽). 비면 화면이 빈자리에 놓는다
    pos_y      REAL,   -- 메모판 위 자리 0~1 (위→아래)
    pin_hash   TEXT,   -- 메모를 뗄 때 쓰는 4자리 비밀번호의 해시. 없으면(예전 메모) 담당자·관리자만 뗀다
    pin_failures INTEGER NOT NULL DEFAULT 0,  -- 비밀번호를 틀린 횟수. 한도를 넘으면 담당자·관리자만 뗀다
    stack      INTEGER NOT NULL DEFAULT 0  -- 판 17: 쌓는 순서. 큰 것이 위 (옮기거나 새로 붙이면 맨 위)
);
CREATE INDEX IF NOT EXISTS idx_memos_project ON memos (project_id);

-- 지금 무언가를 쓰는 중인 사람: 메모판 앞에서 메모(spot 'memo'), 화이트보드 앞에서 할 일 포스트잇(spot 'task').
-- 쓰는 동안 화면이 seen_at 을 새로 하고, 오래 소식이 없는 줄(창을 닫은 경우)은 지운다. 한 사람은 한 자리에서만 쓴다.
CREATE TABLE IF NOT EXISTS writers (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    user_id    INTEGER NOT NULL REFERENCES users(id),
    spot       TEXT NOT NULL CHECK (spot IN ('memo', 'task')),
    seen_at    TEXT NOT NULL,
    PRIMARY KEY (project_id, user_id)
);

-- 할 일 댓글: 진행 중에 함께 알아야 할 내용(링크·막힌 점·정한 것)을 남긴다. 지우면 줄째 지운다
CREATE TABLE IF NOT EXISTS task_comments (
    id         INTEGER PRIMARY KEY,
    task_id    INTEGER NOT NULL REFERENCES tasks(id),
    author_id  INTEGER NOT NULL REFERENCES users(id),
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_task_comments_task ON task_comments (task_id);

-- 판 9: 코인 장부 (src/coins.py). 할 일을 완료하면 늘고(task_done), 매점에서 사면 준다(purchase, 판 12)
-- task_id 는 이월 사슬의 처음 일. 한 일에 한 번만 주려고 완료 코인은 task_id 가 겹치지 않는다.
-- 판 17: 출석(attendance, ref = 날짜)·스프린트 성적(sprint_grade, ref = 'sprint:<id>') 은 ref 로 한 번만
-- 방을 없애 일이 지워져도 받은 코인은 남는다 (task_id 만 비운다)
CREATE TABLE IF NOT EXISTS coin_ledger (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    amount     INTEGER NOT NULL,
    reason     TEXT NOT NULL
               CHECK (reason IN ('task_done', 'purchase', 'attendance', 'sprint_grade')),
    task_id    INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
    item_id    TEXT,  -- 판 12: 매점에서 산 상품 (reason = 'purchase', amount 는 음수)
    ref        TEXT,  -- 판 17: 출석 날짜 'YYYY-MM-DD' 또는 성적 'sprint:<id>'
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_coin_ledger_user ON coin_ledger (user_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_coin_ledger_task_done ON coin_ledger (task_id)
    WHERE reason = 'task_done';
CREATE UNIQUE INDEX IF NOT EXISTS idx_coin_ledger_ref ON coin_ledger (user_id, reason, ref)
    WHERE ref IS NOT NULL;

-- 판 17: 종료일이 지난 뒤 처음 정해 굳힌 스프린트 성적 (src/rewards.py). 일이 0개면 grade 가 NULL
CREATE TABLE IF NOT EXISTS sprint_results (
    sprint_id  INTEGER PRIMARY KEY REFERENCES sprints(id) ON DELETE CASCADE,
    grade      TEXT,
    percent    INTEGER NOT NULL,
    total      INTEGER NOT NULL,
    settled_at TEXT NOT NULL,
    days       INTEGER  -- 판 18: 굳힐 때의 기간(시작~종료 일수). NULL = 판 18 전에 굳힌 줄
);

-- 판 17: 교실마다 하나인 아이디어판의 선·글 상자 (src/ideas.py). 지운 것은 removed_at 만 채운다
CREATE TABLE IF NOT EXISTS idea_items (
    id         INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL CHECK (kind IN ('stroke', 'text')),
    author_id  INTEGER NOT NULL REFERENCES users(id),
    color      TEXT NOT NULL,
    size       INTEGER,   -- 선 굵기 (판 좌표)
    points     TEXT,      -- 선: JSON [[x, y], ...] 판 좌표(1600×900) 정수
    text       TEXT,      -- 글 상자
    pos_x      INTEGER,   -- 글 상자 왼쪽 위 (판 좌표)
    pos_y      INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    removed_by INTEGER REFERENCES users(id),
    removed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_idea_items_project ON idea_items (project_id, removed_at);

-- 판 10: 틀린 초대 코드 잠금. 처음 틀린 때(window_start)부터 10분 안에 5번 틀리면 10분 잠근다
CREATE TABLE IF NOT EXISTS join_failures (
    user_id      INTEGER PRIMARY KEY REFERENCES users(id),
    count        INTEGER NOT NULL,
    window_start TEXT,
    locked_until TEXT
);

-- 판 10: 지금 복도(로비)를 보고 있는 사람 (F25). 화면이 3초마다 seen_at 을 새로 하고, 15초 소식이 없으면 빠진다
CREATE TABLE IF NOT EXISTS hall_presence (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id),
    entered_at TEXT NOT NULL,
    seen_at    TEXT NOT NULL,
    -- 판 14 (F56): 복도인지 매점인지, 매점 진열대를 보고 있는지
    place      TEXT NOT NULL DEFAULT 'hall' CHECK (place IN ('hall', 'shop')),
    browsing   INTEGER NOT NULL DEFAULT 0 CHECK (browsing IN (0, 1))
);

-- 판 11: 비밀번호 찾기 링크. 토큰 원문은 메일에만 있고 여기에는 sha256 만 둔다. 30분, 한 번만
CREATE TABLE IF NOT EXISTS password_resets (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_password_resets_user ON password_resets (user_id);

-- 판 11: 쪽지. 지우면 그 사람 목록에서만 빠진다(sender_hidden·recipient_hidden)
CREATE TABLE IF NOT EXISTS notes (
    id               INTEGER PRIMARY KEY,
    sender_id        INTEGER NOT NULL REFERENCES users(id),
    recipient_id     INTEGER NOT NULL REFERENCES users(id),
    body             TEXT NOT NULL,
    created_at       TEXT NOT NULL,
    read_at          TEXT,
    sender_hidden    INTEGER NOT NULL DEFAULT 0,
    recipient_hidden INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_notes_recipient ON notes (recipient_id, id);
CREATE INDEX IF NOT EXISTS idx_notes_sender ON notes (sender_id, id);

-- 판 11: 공지사항(업데이트 내역). 관리자가 쓰고, 내리면 removed_at 만 찍는다
CREATE TABLE IF NOT EXISTS notices (
    id         INTEGER PRIMARY KEY,
    author_id  INTEGER NOT NULL REFERENCES users(id),
    title      TEXT NOT NULL,
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    removed_at TEXT
);

-- 판 12 (2026-12-10 2단계): 매점에서 산 상품 (F35). 한 사람이 한 상품을 한 번만 산다
CREATE TABLE IF NOT EXISTS inventory (
    user_id    INTEGER NOT NULL REFERENCES users(id),
    item_id    TEXT NOT NULL,
    price_paid INTEGER NOT NULL,
    bought_at  TEXT NOT NULL,
    variant    TEXT,  -- 판 14 (F54): 애완동물 털색 (동물 말고는 NULL)
    PRIMARY KEY (user_id, item_id)
);

-- 판 13 (2026-12-10 3단계): 교실 공용 치장 (F40). 산 사람의 코인으로 사지만 교실 것이다.
-- 교실마다 같은 상품은 하나, 넣어 둔 것(placed = 0)도 지우지 않는다. 교실을 없애면 함께 지운다
CREATE TABLE IF NOT EXISTS room_items (
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    item_id    TEXT NOT NULL,
    variant    TEXT,
    bought_by  INTEGER NOT NULL REFERENCES users(id),
    price_paid INTEGER NOT NULL,
    bought_at  TEXT NOT NULL,
    placed     INTEGER NOT NULL DEFAULT 1 CHECK (placed IN (0, 1)),
    pos_x      INTEGER,  -- 판 15 (8차 F87): 쉼터 바닥 칸 자리, 놓인 가구만 (나머지 NULL)
    pos_y      INTEGER,
    facing     TEXT NOT NULL DEFAULT 'front',  -- 8차 F92: front·right·left
    PRIMARY KEY (project_id, item_id)
);
