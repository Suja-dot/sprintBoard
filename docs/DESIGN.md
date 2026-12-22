# sprintBoard — SW 설계서

> 이 문서와 FEATURES.md 는 승인 후 바꾸면 코딩이 차단되고 재승인이 필요하다.
> 진행 상태는 여기 적지 말고 PROGRESS.md 에 적는다.

## 1. 개요
- 언어·런타임: Python 3.10+ (요청 폴더 `.venv`), Flask 3.x, 서버는 waitress. 화면은 Jinja2 템플릿 + 순수 JS·CSS(빌드 단계 없음).
- 외부 의존성 (버전은 requirements.txt 에 고정):
  | 패키지 | 용도 | 고른 이유 |
  |---|---|---|
  | Flask | 웹·API | 저장소 표준 |
  | waitress | 운영 서버 | 순수 Python, 스레드 서버, 설정이 적음 (Flask 개발 서버는 외부 공개에 부적합) |
  | Pillow | 캐릭터 이미지 검사·축소·다시 저장 | 이미지 형식 검증과 메타데이터 제거 |
  | python-dotenv | `.env` 불러오기 | 저장소 규칙 |
  | anthropic | 회의록 LLM 파서 (선택) | 키가 있을 때만 import |
  - DB 는 표준 라이브러리 `sqlite3` (ORM 없이 파라미터 바인딩).
  - 글꼴: OFL 라이선스 한글 도트 글꼴 Galmuri(본문 Galmuri11, 제목 Galmuri14, F21) woff2 를 KS X 1001 2350자로 줄여 `static/fonts/` 에 넣어 외부 CDN 없이 쓴다. (F21 전의 Jua·Gowun Dodum 은 지운다.)
  - 외부 도구: `cloudflared` (사용자가 PC 에 설치, Python 의존성 아님).
- 환경변수 (구현 시 `.env.example` 에 옮긴다):
  | 이름 | 필수 | 용도 |
  |---|---|---|
  | `FLASK_SECRET_KEY` | [필수] | 세션 서명 키 |
  | `SPRINTBOARD_DB_PATH` | [선택] | SQLite 파일 경로 (기본 `instance/sprintboard.db`) |
  | `SPRINTBOARD_TZ` | [선택] | D-day·날짜 기준 시간대 (기본 `Asia/Seoul`) |
  | `SPRINTBOARD_COOKIE_SECURE` | [선택] | 세션 쿠키 Secure (기본 `false`, 터널로 외부 공개할 때 `true`) |
  | `ANTHROPIC_API_KEY` | [선택] | 있으면 회의록 LLM 파서를 쓸 수 있음 |
  | `SPRINTBOARD_LLM_MODEL` | [선택] | LLM 모델 (기본 `claude-haiku-5-5`) |
  | `CLOUDFLARE_TUNNEL_TOKEN` | [선택] | 있으면 `tunnel.sh` 가 이름 붙은 터널(고정 주소), 없으면 임시 주소 |
  | `SPRINTBOARD_PUBLIC_URL` | [선택] | 메일 속 링크의 주소(예: 고정 터널 주소). 없으면 비밀번호 찾기 메일을 보내지 않는다 (F26) |
  | `SPRINTBOARD_SMTP_HOST` / `_PORT`(기본 587) / `_USER` / `_PASSWORD` / `SPRINTBOARD_MAIL_FROM` | [선택] | 비밀번호 찾기 메일 보내기(STARTTLS, 465 면 SSL). HOST·USER·PASSWORD·FROM·PUBLIC_URL 이 모두 있어야 메일 기능이 켜진다 (F26) |
- 포트: 슬롯 6 → frontend **5006** / backend 8006. 화면과 API 를 **한 Flask 프로세스가 5006 에서** 함께 낸다(터널 주소 하나, CORS 없음). 8006 은 예약만 하고 쓰지 않는다. 코드는 `ports.json` 의 frontend 값을 읽고 `FRONTEND_PORT` 가 있으면 우선한다.

## 2. 구조
```
브라우저 (templates + static/js)
   │  HTML 페이지 · JSON API(/api/...) · 3초 폴링(/board/version)
   ▼
B9 web (Flask app factory, 라우트, 인증·권한 데코레이터, CSRF 헤더 검사, 오류→JSON)
   │
   ├─ B3 accounts ─┐
   ├─ B4 projects ─┤
   ├─ B5 sprints ──┼─▶ B2 db (sqlite3 연결·스키마) ─▶ instance/sprintboard.db
   ├─ B6 board ────┤
   ├─ B11 memos ───┘ (메모판)
   ├─ B7 minutes (규칙 파서 / LLM 파서) ─▶ (선택) Anthropic API
   ├─ B8 characters (프리셋 목록·이미지 처리, 모습·책상) ─▶ B20 shop (상품·할인·시즌·사기, data/*.json)
   ├─ B21 room (교실 공용 치장: 교실 상품 사기·넣어 두기·놓인 것) ─▶ B20 shop, B4 projects   (2026-12-10 3단계)
   ├─ B17 notes (쪽지) · B18 notices (공지사항)
   └─ B3 accounts ─▶ B19 mailer (비밀번호 찾기 메일, SMTP)
B1 config ← 모든 블록이 설정을 여기서만 받음
B10 frontend (templates/static) ← 사무실 장면·화이트보드·드래그
tunnel.sh / run.sh  ← 실행 스크립트 (cloudflared)
```
- 도메인 블록(B3~B6)은 Flask 를 모르고 `sqlite3.Connection` 과 행위자(user id)를 받아 일한다. 권한 검사도 도메인 블록 안에서 한다(라우트가 빠뜨려도 막히게).
- 인자가 5개를 넘는 함수는 입력을 frozen dataclass(`TaskDraft`·`TaskEdit`·`SprintPlan`·`MemoDraft`·`MinutesUpload`·`UserChanges`·`ProjectChanges`, `src/models.py`)로 묶는다 (ruff `max-args = 5`, 2026-12-04 정정).
- 오류는 도메인 예외(`ValidationError`·`PermissionDenied`·`NotFound`·`Conflict`)로 던지고 B9 가 HTTP 400·403·404·409 JSON `{error: "한국어 메시지"}` 로 바꾼다.

## 3. 블록 설계
Block Test 는 이 블록 단위로 작성한다. 모든 소스는 `src/` 아래.

### B1. config
- 책임: 환경변수·`ports.json` 읽기와 검증 (환경변수를 읽는 유일한 모듈)
- 위치: `src/config.py`
- 공개 인터페이스:
  ```
  @dataclass(frozen=True) class Settings: secret_key, db_path: Path, tz: ZoneInfo,
      cookie_secure: bool, anthropic_api_key: str | None, llm_model: str, port: int,
      public_url: str | None, smtp: SmtpSettings | None                 # 2026-12-10 F26, 빠진 값이 있으면 None
  load_settings() -> Settings   # [필수] 빠지면 SystemExit("환경변수 누락: ..."), 잘못된 TZ·bool 도 SystemExit
  ```
- 의존: `.env`, `ports.json`

### B2. db
- 책임: SQLite 연결(외래키 ON, WAL, Row factory)과 스키마 만들기·버전 올리기, 트랜잭션 도우미
- 위치: `src/db.py`, `src/schema.sql`
- 공개 인터페이스:
  ```
  connect(db_path: Path) -> sqlite3.Connection
  init_schema(conn) -> None            # user_version 으로 이미 만든 DB 는 건너뜀
  transaction(conn) -> ContextManager  # BEGIN IMMEDIATE … COMMIT/ROLLBACK
  ```
- 의존: 없음
- (2026-12-11 4차) `SCHEMA_VERSION = 14`: `inventory.variant TEXT`, `hall_presence.place`·`browsing` 칸을 더하고(`ALTER TABLE`), `room_items` 의 동물 줄을 `INSERT OR IGNORE INTO inventory(user_id=bought_by, item_id, variant, price_paid, bought_at)` 로 옮긴 뒤 지운다(같은 사람·같은 동물이 둘이면 먼저 산 것). 한 트랜잭션.
- (2026-12-13 8차 2단계, F87) `SCHEMA_VERSION = 15`: `room_items.pos_x INTEGER`·`pos_y INTEGER`(NULL = 자리 없음)를 더하고(`ALTER TABLE`), 교실마다 놓인 가구 줄을 데이터 파일 순서로 B21 `free_spot` 에 넣어 자리를 채운다(자리가 없으면 넣어 둔 것으로 — 8개 상한이라 64×12 바닥에서는 생기지 않지만 규칙으로 둔다). 바닥재·벽지·러그·넣어 둔 가구는 NULL. 한 트랜잭션.
- (2026-12-21 9차, F93·F94·F97·F99) `SCHEMA_VERSION = 17`, 한 트랜잭션:
  - `coin_ledger.reason` 에 `'attendance'`·`'sprint_grade'` 를 더하고 칸 `ref TEXT`(출석은 날짜 `YYYY-MM-DD`, 성적은 `sprint:<id>:<sprints.created_at>` — 9차 리뷰 뒤 고침: `sprints.id` 는 AUTOINCREMENT 가 아니라 가장 최근 스프린트를 가진 교실을 없애면 다음 스프린트가 같은 id 를 받으므로, 만든 시각을 섞어 지운 스프린트의 장부 줄과 부딪치지 않게 한다)를 더한다. CHECK 를 바꾸므로 판 12 처럼 `_set_aside_ledger`/`_restore_ledger` 로 표를 새로 만들어 옮긴다(있던 줄 그대로). 부분 UNIQUE `idx_coin_ledger_ref ON coin_ledger(user_id, reason, ref) WHERE ref IS NOT NULL`.
  - 새 표 `sprint_results(sprint_id PK→sprints ON DELETE CASCADE, grade TEXT NULL, percent INT, total INT, settled_at)` — 굳힌 성적(F93).
  - `memos.stack INTEGER NOT NULL DEFAULT 0`(판 올릴 때 `stack = id` 로 채워 예전 순서 그대로, F97).
  - 새 표 `idea_items`(F99, 4. 데이터 참고).
- (2026-12-21 9차 고침 4, F93 기간 비례) `SCHEMA_VERSION = 18`: `sprint_results.days INTEGER`(굳힐 때의 스프린트 기간, NULL = 판 18 전에 굳힌 줄)를 더한다(`ALTER TABLE`, `ADDED_COLUMNS`).
- (2026-12-13 8차 3단계, F92) `SCHEMA_VERSION = 16`: `room_items.facing TEXT NOT NULL DEFAULT 'front'`(`front`·`right`·`left`)를 더한다(`ALTER TABLE`, 있던 줄은 모두 앞모습). 한 트랜잭션.

### B3. accounts
- 책임: 사용자 가입·로그인 검증·비밀번호 변경·관리자 사용자 관리·로그인 실패 잠금
- 위치: `src/accounts.py`, `src/manage.py`(첫 관리자 만들기 CLI)
- 공개 인터페이스:
  ```
  signup(conn, login_id, password, display_name, email) -> User    # 아이디 4~20자 영숫자·_, 비밀번호 8자 이상, 이메일은 선택(빈칸이면 없음)·형식 틀리거나 겹치면 ValidationError (2026-12-10)
      # 인자 5개 그대로(ruff max-args 5 안)
  clean_email(text) -> str                       # 순수 함수: 앞뒤 공백 제거·소문자, 254자, `이름@도메인.끝` 모양만
  set_email(conn, user_id, password, email) -> User   # 내 정보에서 넣기·고치기, 지금 비밀번호 확인
  request_password_reset(conn, email, now) -> ResetMail | None
      # 등록된 활성 계정이면 토큰(secrets.token_urlsafe(32))을 만들고 sha256 만 password_resets 에 저장, 30분.
      # 한 사람에게 1시간 3번 넘으면 None(조용히). 없는 주소도 None. 호출한 라우트는 결과와 상관없이 같은 답
  reset_password(conn, token, new_password, now) -> None
      # 해시로 찾고 만료·사용 여부 확인 → 비밀번호 바꾸기(session_token 이 바뀌어 예전 세션 끊김)·used_at·로그인 잠금 지우기, 그 사람의 다른 토큰도 끝냄
  authenticate(conn, login_id, password, now) -> User               # 실패: ValidationError(같은 메시지), 잠금: PermissionDenied
  change_password(conn, user_id, old, new) -> None
  admin_update_user(conn, actor_id, user_id, changes: UserChanges) -> User
      # UserChanges(is_active=None, is_admin=None, new_password=None)
  get_user(conn, user_id) -> User ; list_users(conn, actor_id) -> list[User]
  session_token(conn, user_id) -> str   # 비밀번호 해시의 sha256 앞 16자. 세션에 함께 넣어 비밀번호가 바뀌면 예전 세션을 끊는다
  python -m src.manage create-admin <login_id>   # 비밀번호는 getpass 로 입력
  ```
- 잠금: 같은 아이디 연속 5회 실패 → 5분 거부 (`login_failures` 표, 성공 시 초기화)
- 비밀번호 찾기 메일은 라우트가 B19 `mailer.send_reset_mail` 을 **백그라운드 스레드**로 부른다(메일 보내는 시간으로 주소 등록 여부를 짐작하지 못하게 응답 시간을 같게). 링크 = `PUBLIC_URL + /reset?token=…`.
- 의존: B2, (F26) B19

### B4. projects
- 책임: 프로젝트(방) 만들기·테마, 담당자 지정, 초대 코드 만들기·끄기와 코드로 참여, 내보내기, **접근 권한 판정** (2026-12-07: 참여 요청·승인을 초대 코드로 바꿈)
- 위치: `src/projects.py`
- 공개 인터페이스:
  ```
  create_project(conn, actor_id, name, room_theme, owner_ids) -> Project      # 관리자만
  update_project(conn, actor_id, project_id, changes: ProjectChanges) -> Project
      # ProjectChanges(name=None, room_theme=None, owner_ids=None)
  list_lobby(conn, user_id) -> list[LobbyRoom]      # 내가 승인된 참여자인 방만 + 담당자 여부. 관리자는 모든 방(참여 여부 함께)
  make_invite(conn, actor_id, project_id) -> str     # 담당자·관리자. 새 코드를 만들고 예전 코드는 무효
  clear_invite(conn, actor_id, project_id) -> None   # 담당자·관리자. 코드 끄기
  invite_of(conn, actor_id, project_id) -> str | None  # 담당자·관리자만 지금 코드를 본다
  join_by_code(conn, user_id, code, now) -> int      # 맞으면 approved 멤버로 넣고 project_id. 이미 참여 중이면 그 id
      # 틀리면 ValidationError("초대 코드가 맞지 않아요"), 10분에 5번 틀리면 PermissionDenied(남은 분)
  remove_member(conn, actor_id, project_id, user_id) -> None   # 담당자·관리자, 담당자는 못 내보냄
  list_members(conn, actor_id, project_id, status=None) -> list[Member]
  require_member(conn, user_id, project_id) -> Role   # 승인 멤버·담당자·관리자 아니면 PermissionDenied
  require_owner(conn, user_id, project_id) -> None
  can_manage(conn, user_id, project_id) -> bool          # 화면의 '담당자 관리' 단추 표시용
  shares_project(conn, user_a, user_b) -> bool           # 업로드 얼굴을 같은 방 사람에게만 보여 줄 때
  approved_member_ids(conn, project_id) -> set[int] ; bump_version(conn, project_id) -> None  # B6·B11 이 씀
  mark_board_seen(conn, user_id, project_id, now) -> None   # (F28) 보드를 받을 때 memberships.board_seen_at
  # list_lobby 의 각 방에 new_for_me: 남(actor ≠ 나)이 나를 담당자로 옮긴 이력(task_history.to_assignee = 나)이
  #   board_seen_at 뒤에 있고, 지금도 버리지 않은·이월되지 않은 진행중이며 담당자가 나인 일의 수 (F28)
  invite_preview(conn, user_id, code, now) -> InvitePreview   # (F33) {project_id, name, already_member}
      # 틀리면 join_by_code 와 같은 틀림 횟수·잠금(같은 도우미), 맞아도 참여시키지 않는다
  ```
- 초대 코드: `src/invite_code.py`(순수 함수) — 헷갈리는 글자(0·O·1·I·L)를 뺀 대문자·숫자 31자에서 `secrets` 로 8자, 화면에는 `ABCD-EFGH` 로. 입력은 대문자로 바꾸고 하이픈·공백을 지운 뒤 비교. 담당자가 다시 봐야 해서 해시가 아닌 원문으로 `projects.invite_code`(부분 UNIQUE)에 둔다. 31^8 ≈ 8.5×10^11 이고 사용자마다 10분에 5번 틀리면 10분 막아(`join_failures`) 맞히기는 사실상 불가능.
- 코드로 들어오면 `memberships` 를 role 'member'·status 'approved'·decided_by = 본인으로 넣거나(내보내졌던 줄은 고쳐) 보드 버전을 올린다. 'pending' 은 더 만들지 않는다.
- 의존: B2, B3(get_user)

### B5. sprints
- 책임: 스프린트 만들기(시작일 규칙)·종료일 수정·현재 스프린트 고르기·D-day·이월
- 위치: `src/sprints.py`
- 공개 인터페이스:
  ```
  create_sprint(conn, actor_id, project_id, plan: SprintPlan, today) -> Sprint
      # SprintPlan(end_date, start_date=None, carry_over=True)
      # 첫 스프린트만 start_date 필요, 이후 start = 이전 end + 1일(인자로 주면 ValidationError)
      # carry_over: 이전 스프린트의 버리지 않은 미완료 일을 새 스프린트에 복사(B6.carry_over 호출)
  update_end_date(conn, actor_id, sprint_id, end_date) -> Sprint   # 마지막 스프린트만(이어 붙인 날짜), end ≥ start
  list_sprints(conn, project_id) -> list[Sprint]
  current_sprint(conn, project_id) -> Sprint | None                # 마지막 스프린트
  is_past(sprint, today) -> bool                                   # 종료일 < 오늘 (오늘 날짜로 지난 스프린트 판단)
  is_editable(sprint, sprints, today) -> bool                      # 마지막 스프린트 또는 아직 끝나지 않은 스프린트
  set_clock(clock) / today() -> date                               # '오늘'은 설정(시간대)의 today, 앱 만들 때 연결
  dday_label(end_date, today) -> str                               # "D-8" | "D-DAY" | "D+2"
  ```
- 의존: B2, B4(require_owner), B6(carry_over)
- (2026-12-21 9차, F98) `sprint_json` 에 `end_editable: bool`(= `is_last`, `update_end_date` 가 받아 주는 스프린트와 같은 규칙)을 더한다. `editable`(보드를 바꿀 수 있나)은 그대로 — 둘은 다른 뜻이라 섞지 않는다. 관리 화면은 `end_editable` 로만 종료일 칸을 그린다(B10).

### B6. board
- 책임: 포스트잇 등록·수정·이동(상태·우선순위·담당자·완료 결과)·버리기·되살리기·이월, 이력 기록, 보드 묶음·진행률·참여자 working 상태, 보드 버전
- 위치: `src/board.py`, `src/board_rules.py`(상태 전이 규칙, 순수 함수)
- 공개 인터페이스:
  ```
  create_task(conn, actor_id, sprint_id, draft: TaskDraft) -> Task
      # TaskDraft(title, description="", priority=2, requester="user"|"all", minutes_id=None)
  edit_task(conn, actor_id, task_id, edit: TaskEdit) -> Task
      # TaskEdit(version, title=None, description=None)
  move_task(conn, actor_id, task_id, MoveRequest, version) -> Task
      # MoveRequest(to_status, priority=None, assignee_id=None, result=None, position=None)
      # todo: priority 필요(없으면 기존 값) / doing: assignee 기본 = actor, 승인 멤버만
      # done: result 공백만이면 ValidationError, completed_by = 진행중 담당자(assignee_id), 담당자가 없으면 actor (2026-12-10 F12)
      #   이력 actor 는 옮긴 사람 그대로. 코인(B15)은 completed_by 에게 우선순위별 3·2·1개 (2026-12-10 F24)
      # version 다르면 Conflict, 지난 스프린트면 PermissionDenied
  discard_task(conn, actor_id, task_id, reason, version) -> Task
  restore_task(conn, actor_id, task_id) -> Task           # todo 로, 우선순위 유지
  carry_over(conn, actor_id, from_sprint_id, to_sprint_id) -> int
  task_history(conn, actor_id, task_id) -> list[HistoryEntry]
  get_board(conn, actor_id, sprint_id, today) -> BoardView   # 칸·줄 묶음, 참여자(캐릭터·working), 진행률, dday, version
  board_version(conn, actor_id, project_id) -> int
  list_trash(conn, actor_id, sprint_id) -> list[Task]       # 비운(purged_at) 일은 빼고
  empty_trash(conn, actor_id, sprint_id) -> int             # 담당자·관리자만. 지우지 않고 purged_at 만 찍는다(되살리기 불가, 보고서 '버린 일' 수는 유지)
  empty_board(conn, actor_id, project_id) -> BoardView   # 스프린트가 아직 없는 방(캐릭터·메모판은 보임)
  progress(tasks) -> Progress                               # 순수 함수
  ```
- 모든 변경은 한 트랜잭션에서 ① tasks 갱신(version+1) ② task_history 한 줄 ③ projects.board_version+1
- 의존: B2, B4(require_member), B5(is_editable)
- (2026-12-11 4차, F47) 보드 응답에 `trash_emptied_at`: 그 스프린트 일 중 `MAX(purged_at)`(없으면 null). `empty_trash` 는 지금도 `bump_version` 하므로 다른 화면은 폴링으로 받는다.

### B7. minutes
- 책임: 회의록 글에서 할 일 후보 뽑기(규칙·LLM), 회의록 원문 저장과 일괄 등록
- 위치: `src/minutes/rule_parser.py`, `src/minutes/llm_parser.py`, `src/minutes/service.py`
- 공개 인터페이스:
  ```
  parse_rules(text: str) -> list[Candidate]          # Candidate(title, priority, source_line)
  parse_llm(text: str, client, model) -> list[Candidate]   # 구조화 JSON 응답, 형식 틀리면 ParseError
  extract_candidates(text, settings, use_llm: bool) -> ParseResult(candidates, parser_used, fallback_reason)
  commit_minutes(conn, actor_id, sprint_id, upload: MinutesUpload) -> list[Task]  # requester="all"
  run_llm(settings, call, purpose) -> (result | None, reason | None)  # 키 없음·거절·잘림·한도·서버·연결 실패를 이유 문장으로 (B12 도 씀)
  llm_parser.response_json(response) -> dict   # 구조화 출력 응답의 JSON, 거절·잘림·형식 오류는 ParseError (B12 도 씀)
  llm_parser.items_schema(fields) -> dict      # {"items": [{칸...}]} 구조화 출력 스키마, 칸은 모두 필수 (막 적은 글 정리 task_ai 도 씀)
      # MinutesUpload(filename, text, candidates, parser)
  ```
- 규칙 파서 인식: `- [ ] …`, `* [ ] …`, `TODO:`·`할 일:`·`할일:`·`AI:` 로 시작하는 줄, `## 액션 아이템`·`## Action Items`·`## 할 일` 제목 아래 글머리표. 우선순위 표시 `[높음]·[보통]·[낮음]`, `(P1)·(P2)·(P3)`, 끝의 `!!`(높음)·`!`(보통 위) → 없으면 보통. 표시는 제목에서 뺀다. 같은 제목은 하나로.
- 입력 제한: 200KB, UTF-8 (아니면 CP949 시도 후 실패 시 ValidationError)
- 의존: B2, B6(create_task), (선택) anthropic

### B8. characters
- 책임: 프리셋 정의, 사용자 캐릭터 저장(프리셋·색·소품 또는 업로드 얼굴), 업로드 이미지 처리
- 위치: `src/characters.py`
- 공개 인터페이스:
  ```
  PRESETS: dict[str, Preset]        # 8종: 사람 4(머리 모양 다름), 고양이·곰·토끼·강아지 귀
  save_preset(conn, user_id, preset_key, colors: dict, accessory: str | None) -> Character
  save_upload(conn, user_id, data: bytes) -> Character   # 2MB, 픽셀 수 상한, PNG/JPEG/WebP 만, 가운데 정사각 자르기 → 256px PNG
  get_character(conn, user_id) -> Character ; avatar_png(conn, user_id) -> bytes | None
  clear_upload(conn, user_id) -> Character   # 사진 얼굴을 빼고 프리셋 얼굴로. save_preset 은 사진을 그대로 둔다
  preset_catalog() -> dict                    # 꾸미기 화면의 프리셋·소품 목록
  ```
- 색은 `#rrggbb` 만, 소품은 정해진 목록(안경·리본·모자·헤드셋·없음)만.
- (2026-12-10 2단계, F34·F37·F38) 캐릭터 모습을 `look`, 책상을 `desk` 로 따로 저장한다.
  ```
  LOOK_OPTIONS: dict      # 바탕 값 목록: base 'human'|8 동물, hair 10, eyes 4, glasses 5, pattern 4
  check_look(raw: dict, owned: set[str]) -> dict   # 순수 함수: 없는 값·안 가진 상품이면 ValidationError, 사람의 pattern·동물의 hair 는 기본값으로
  save_look(conn, user_id, look: dict) -> Character   # B20.owned_items 로 가진 것만, 사진 얼굴은 그대로
  check_desk(raw: dict, owned: set[str]) -> dict ; save_desk(conn, user_id, desk: dict) -> dict
  get_character(conn, user_id) -> Character   # (더함) "look": {...}, "desk": {...}
  look_catalog() -> dict                      # 바탕 값 목록 + 빠른 시작 프리셋 8개(바탕·색으로 풀어 줌)
  ```
  - look = `{base, hair, eyes, glasses, pattern, colors: {skin, hair, outfit}, outfit, hat, effect, trail}`. outfit·hat·effect·trail 은 상품 id 또는 무료 값(`tshirt`·`none`·`ribbon`·`hat`·`headset`). desk = `{color, monitor, figure, drink, food, deco}`, 무료 기본 `{wood, laptop, none…}`.
  - 예전 `save_preset`·`preset_key`·`accessory` 는 판 12 이전 자료를 옮기는 데만 쓰고 새 API 는 `save_look` 을 쓴다. 판 12 로 올릴 때 예전 캐릭터를 look 으로 바꾼다(프리셋의 종·머리 모양, 색 그대로, 소품 glasses→안경 round, ribbon/hat/headset→hat 무료 값; 사람 프리셋은 눈 round, 동물 무늬 none).
- (2026-12-12 5차, F62) desk 에 `topper`(모니터 위) 칸을 더한다: `DESK_KEYS["topper"] = "topper"`, 무료 값 `FREE_DESK["topper"] = ("none",)`. 저장된 `desk_json` 에 없으면 지금의 `{**default_desk(), **저장값}` 합치기로 none — 판(schema)은 그대로.
- (2026-12-13 8차 1단계, F85) desk 에 `side`(책상 옆 가구) 칸을 더한다: `DESK_KEYS["side"] = "side"`, `FREE_DESK["side"] = ("none",)`. 저장된 `desk_json` 에 없으면 지금처럼 기본값과 합쳐 none — 판(schema)은 그대로.
- 의존: B2, Pillow, (2026-12-10) B20(가진 상품)

### B11. memos
- 책임: 프로젝트 메모판의 메모 붙이기·떼기·목록, 익명 처리(응답에서 작성자 정보 제거)
- 위치: `src/memos.py`
- 공개 인터페이스:
  ```
  post_memo(conn, actor_id, project_id, draft: MemoDraft) -> MemoView
      # MemoDraft(text, anonymous=True, color=None)
      # 1~200자(앞뒤 공백 제거 후), 색은 정해진 파스텔 5색 중(없으면 무작위), 프로젝트당 50장 넘으면 ValidationError
  remove_memo(conn, actor_id, memo_id) -> None      # 쓴 사람·담당자·관리자만, 아니면 PermissionDenied
  list_memos(conn, actor_id, project_id) -> list[MemoView]   # 최신순
  MemoView = {id, text, color, created_at, author: None | {"name"}, mine: bool, removable: bool}
      # anonymous 면 author=None — 작성자 id·이름은 만들 때부터 MemoView 에 넣지 않는다
  ```
- 변경마다 같은 트랜잭션에서 `projects.board_version+1` (폴링으로 다른 사람 화면에 반영)
- 뗀 메모는 지우지 않고 `removed_at`·`removed_by` 를 채워 목록에서 뺀다(누가 뗐는지 추적, 화면에는 안 보임)
- 의존: B2, B4(require_member·require_owner)
- (2026-12-21 9차, F97) 쌓는 순서: `memos.stack`. `post_memo` 와 `move_memo` 가 같은 트랜잭션에서 `stack = (그 교실 살아 있는 메모의 최대 stack) + 1` 로 둔다. `list_memos` 는 `stack, id` 오름차순(뒤에 오는 것이 위) — 응답 모양은 그대로, 순서만. 화면은 받은 순서대로 그린다(B10 `placeMemos` 의 번호순 정렬을 뺀다).

### B12. report
- 책임: 스프린트 정리 보고서 데이터 만들기(이전 스프린트 비교·분류·미완료·참여자별), 선택적으로 LLM 총평
- 위치: `src/report.py`(데이터·규칙 분류), `src/report_llm.py`(LLM 총평)
- 공개 인터페이스:
  ```
  classify_title(title: str) -> str          # "fix" | "improve" | "feature" | "other", 낱말 규칙(버그 > 개선 > 새 기능 > 기타)
  compare(current: Stats, previous: Stats | None) -> dict   # 항목별 {now, before, delta}, 이전이 없으면 before·delta 는 None
  build_report(conn, actor_id, sprint_id, today) -> SprintReport
      # SprintReport: project, sprint(번호·기간·D-day·진행 중 여부), previous(번호·기간) | None,
      #   stats_compare, groups{fix|improve|feature|other: [{title(40자), result(60자), completed_by}]} (분류마다 최대 6개 + more 수),
      #   unfinished(다음으로 넘어갈 일, 최대 8개 + more), carried_count(이미 넘긴 일 수),
      #   members{items[{name, done_count, stars}] 최대 10명 + more} (사람 id 로 셈), generated_at
      # 이월된 원래 일·버린 일은 완료·미완료 목록과 숫자에서 뺀다. 권한: require_member
  summarize(report, client, model) -> Summary   # Summary(headline, highlights[≤3], categories{task_id: 분류}), 형식 틀리면 ParseError
  with_llm(report, settings) -> (SprintReport, str | None)  # 성공하면 LLM 분류·총평으로 바꾼 보고서, 실패·키 없음이면 원래 보고서 + 사유
  ```
- 증감 항목: 완료한 일 수, 완료율(%), 이 스프린트에 새로 붙인 일, 다음으로 넘긴·남은 일, 버린 일. 완료 수·완료율은 보드 진행률과 같은 기준(`board_rules.is_counted`·`progress`, 버린 일·넘긴 원래 일 제외), '다음으로 넘긴·남은 일' = 남은 일 + 이미 넘긴 원래 일
- 분류 낱말: 한글은 낱말 안에서, 영문은 단어 경계(`\b`)로 찾는다
- LLM 총평 프롬프트는 할 일 제목·결과를 `<sprint_facts>` 데이터로만 다루라고 적는다(지시처럼 보이는 글 무시)
- 의존: B2, B4(require_member), B5(get_sprint·list_sprints·dday_label), B6(task 조회 `board.sprint_tasks`, 셈 기준 `board_rules.is_counted`·`progress`), B7 의 LLM 호출·실패 처리(`minutes.service.run_llm`, `llm_parser.response_json`), (선택) anthropic

- (2026-12-11 4차, F48) 함께한 사람은 얼굴과 성적 도장으로 바꾼다.
  - `members.items` 를 `[{id, name, character}]`(최대 10명 + more, 완료한 일이 있는 사람 먼저 — 순서만, 수는 내보내지 않음)로, `done_count`·`stars` 는 뺀다.
  - `grade_of(percent: int, total: int) -> str | None` (순수): total 0 이면 None, 아니면 95↑ `A+` · 88↑ `A` · 80↑ `B+` · 70↑ `B` · 62↑ `C+` · 55↑ `C` · 40↑ `D` · 그 밑 `F` (`GRADE_STEPS` 표 하나) (완료율은 `stats_compare` 의 완료율과 같은 값). `SprintReport.grade`.
  - 얼굴은 report.html 이 `members` 를 `data-` JSON 으로 싣고 `report.js` 가 `miniAvatar` 로 그린다(인라인 스크립트 없음).

### B13. presence
- 책임: 교실 안 '쓰는 중'(메모판·할 일 쓰기 창, 45초) 표시와 **복도에 지금 있는 사람**(F25)
- 위치: `src/presence.py`
- 공개 인터페이스 (복도 부분, 2026-12-07 추가):
  ```
  HALL_TTL = 15초
  hall_here(conn, user_id, now) -> None            # 복도를 보고 있다는 신호(3초마다), hall_presence 줄 고침
  hall_leave(conn, user_id) -> None                # 교실로 들어가거나 매점으로 내려갈 때 바로 빠짐
  hall_people(conn, viewer_id, now) -> list[HallPerson]   # TTL 안의 다른 활성 사용자, 들어온 순서
      # HallPerson {id, name, character(photo_url 은 같은 방 사람·관리자에게만), since}
  ```
- 오래된 줄은 `hall_here` 때 함께 지운다(따로 청소 작업 없음).
- (2026-12-11 4차, F56) 매점에 함께 있기: 복도 신호를 **장소**로 나눈다.
  ```
  PLACES = ("hall", "shop")
  hall_here(conn, user_id, now, place="hall", browsing=False) -> None   # 줄의 place·browsing·seen_at 을 고침 (사람은 한 장소에만)
  hall_people(conn, viewer_id, now, place="hall") -> list[HallPerson]  # 같은 장소 사람만
  ```
  `hall_presence` 에 `place TEXT NOT NULL DEFAULT 'hall' CHECK (place IN ('hall','shop'))`·`browsing INTEGER NOT NULL DEFAULT 0` 칸(판 14). `HallPerson.browsing: bool`. 인자가 늘어 `hall_here` 는 `@dataclass(frozen=True) class Here: place: str = "hall"; browsing: bool = False` 하나를 받는다(`hall_here(conn, user_id, now, here)`).
- (2026-12-11 4차, F54) `HallPerson` 에 `pets: [{item_id, variant}]`(그 사람의 동물, 산 순서) 를 더한다(B20 `my_pets`). `/api/me` 의 `pets` 로 내 동물을 안다.
- 의존: B2, B4(shares_project), B8(캐릭터)

### B17. notes (2026-12-10, F27)
- 책임: 쪽지 보내기·받은/보낸 목록·읽음·내 목록에서 지우기·안 읽은 수
- 위치: `src/notes.py`
- 공개 인터페이스:
  ```
  send_note(conn, sender_id, recipient_id, body, now) -> NoteView
      # 1~200자, 나 자신 X, 받는 사람은 활성 계정·나와 같은 교실(projects.shares_project) — 관리자는 누구에게나
      # 10분에 30통 넘으면 ValidationError
  list_notes(conn, user_id, box: "inbox"|"sent", before_id=None) -> list[NoteView]   # 최신순 30개씩
  read_note(conn, user_id, note_id, now) -> NoteView    # 받은 사람만 read_at
  hide_note(conn, user_id, note_id) -> None             # 보낸 쪽은 sender_hidden, 받은 쪽은 recipient_hidden
  unread_count(conn, user_id) -> int
  recipients(conn, user_id) -> list[{id, name, character}]   # 쓰기 창의 받는 사람 고르기(같은 교실 사람, 이름 순)
  NoteView = {id, body, created_at, read: bool, from: {id, name}, to: {id, name}, mine: bool}
  ```
- 의존: B2, B4(shares_project), B8(캐릭터 얼굴)

### B18. notices (2026-12-10, F31)
- 책임: 공지사항 쓰기·고치기·내리기(관리자), 목록, 새 공지 점
- 위치: `src/notices.py`
- 공개 인터페이스:
  ```
  post_notice(conn, actor_id, title, body, now) -> Notice      # 관리자만, 제목 1~60자·본문 1~2000자(줄바꿈 유지, HTML 아님)
  edit_notice(conn, actor_id, notice_id, title, body, now) -> Notice
  remove_notice(conn, actor_id, notice_id, now) -> None         # removed_at (지우지 않음)
  list_notices(conn, user_id, now) -> list[Notice]              # 최신순 50개, 부르면 users.notices_seen_at = now
  has_unread(conn, user_id) -> bool                             # 마지막으로 본 뒤 새 공지가 있나
  ```
- 의존: B2, B3(관리자 판정)

### B19. mailer (2026-12-10, F26)
- 책임: 비밀번호 재설정 메일 만들기·보내기
- 위치: `src/mailer.py`
- 공개 인터페이스:
  ```
  reset_mail(to, link, display_name) -> EmailMessage    # 순수 함수: 제목 '[TeamSchool] 비밀번호 다시 정하기', 글 본문(HTML 아님), 30분 안내
  send(settings, message) -> None                       # smtplib STARTTLS(587)·SSL(465), 시간 제한 15초, 실패는 로그에 종류만
  mail_ready(settings) -> bool                          # RESET_BY_MAIL_OPEN 이 False 면 설정과 상관없이 False
  RESET_BY_MAIL_OPEN: bool = False                      # 2026-12-10 사용자 결정: 비밀번호 찾기를 임시로 닫음
  ```
- 닫혀 있을 때(`RESET_BY_MAIL_OPEN = False`): B9 는 `/forgot`·`/reset`·POST `/api/password/forgot`·`/api/password/reset` 을 404 로 돌리고, B10 로그인 화면은 `비밀번호를 잊었어요` 를 그리지 않는다. 이메일 받기·고치기(B3·`/api/me/email`)는 선택으로 그대로(빈칸이면 지움, `set_email` 이 빈 값을 NULL 로). 환경변수 대신 코드 상수로 둔 이유: 비밀이 아니고 환경마다 다르지 않은 '기능을 열지 말지' 결정이라서, 그리고 메일 설정을 넣어도 실수로 열리지 않게
- 의존: B1

### B20. shop (2026-12-10 2단계, F35·F36·F39)
- 책임: 상품·시즌 목록 읽기, 그날 진열·할인 계산, 사기(코인 빼기·가진 것 기록), 가진 것 조회
- 위치: `src/shop.py`, 데이터 `src/data/shop_items.json`·`src/data/seasons.json` (시작할 때 한 번 읽고 형식이 틀리면 SystemExit — id 겹침, 칸 이름, 가격 0 이상 정수, 시즌 이름이 seasons 에 있는지)
- 상품 한 줄: `{"id": "hoodie", "slot": "outfit"|"hat"|"effect"|"trail"|"desk_color"|"monitor"|"figure"|"drink"|"food"|"deco", "label": "후드티", "price": 10, "season": null|"christmas"}`. 그림은 화면(B10)이 id 로 찾는다.
- 공개 인터페이스:
  ```
  catalog() -> tuple[Item, ...] ; item(item_id) -> Item   # 없으면 NotFound
  season_on(day: date) -> Season | None                    # 순수 함수, 해를 넘는 기간도
  on_shelf(day: date) -> tuple[Item, ...]                  # 시즌 상품은 그 시즌 동안만
  daily_sales(day: date) -> dict[str, int]                 # 순수 함수: {item_id: 할인 %}, 2~3개, sha256(날짜) 씨앗
  sale_price(price: int, percent: int) -> int              # 내림, 최소 1
  owned_items(conn, user_id) -> set[str]
  shelf(conn, user_id, day) -> dict                        # {coins, season, sales, items: [{id, slot, label, price, sale_price, sale_percent, season, owned}]}
  buy(conn, user_id, item_id, day, now) -> dict            # {coins, item_id, paid}
  ```
- 사기: `BEGIN IMMEDIATE` 한 트랜잭션에서 진열 확인(없으면 400 '지금은 살 수 없어요') → 이미 가짐 409 → 잔액(`coins_of`) < 그날 가격이면 400 → `inventory` 줄 + `coin_ledger` 에 `reason='purchase'`, `amount=-가격`, `item_id`. 두 번 눌러도 `inventory` PK 로 두 번째는 409(코인은 한 번만).
- 날짜(day)는 라우트가 설정 시간대(`SPRINTBOARD_TZ`)의 오늘로 넘긴다.
- 의존: B2, coins(`coins_of`)
- (2026-12-10 3단계, F40) 교실 상품을 더한다.
  - 칸 `ROOM_SLOTS = ("pet", "furniture", "floor", "wall", "rug")` 를 `SLOTS` 에 더한다(`WEAR_SLOTS`·`DESK_SLOTS` 는 그대로).
  - 상품 한 줄에 선택 칸 `"variants": [{"id": "cheese", "label": "치즈"}, …]`(털색). `Item.variants: tuple[tuple[str, str], ...]`(없으면 빈 튜플). 시작할 때 검사: variants 는 pet 칸에만, id 겹침 없음.
  - 공개 인터페이스 더함:
    ```
    charge(conn, user_id, entry: Item, day, now) -> int   # 바깥 트랜잭션 안에서: 진열 확인(400) → 잔액 확인(400) → 장부 purchase 줄. 낸 값
    ```
    `buy` 는 `charge` + `inventory` 줄로 바꾸고, 교실 칸 상품이면 400 '교실 상품은 교실을 골라 사요'.
  - `shelf` 는 그대로(교실 상품도 진열·할인에 함께 들어간다). 교실 상품의 '가짐'은 B21 이 붙인다.

- (2026-12-11 4차, F54·F55) 애완동물을 내 것으로, 둘째 묶음.
  - 칸: `PET_SLOTS = ("pet",)` 를 따로 두고 `ROOM_SLOTS = ("furniture", "floor", "wall", "rug")` 에서 뺀다. `DESK_SLOTS` 에 `lamp`(스탠드·탁상 화분)를 더한다. `VARIANT_SLOTS = ("pet",)` 그대로.
  - `@dataclass(frozen=True) class Order: item_id: str; variant: str | None = None`
  - `buy(conn, user_id, order: Order, day, now) -> dict` — 바뀜(예전 `item_id` 인자 대신 `Order`). 동물이면 털색 검사(`room.check_variant` 를 `shop.check_variant` 로 옮겨 둘이 같이 씀)하고 `inventory.variant` 에 적는다. 교실 칸 상품이면 지금처럼 400.
  - `set_pet_variant(conn, user_id, item_id, variant) -> dict` — 내 동물만(없으면 404 '아직 가지고 있지 않아요'), 털색 검사.
  - `my_pets(conn, user_id) -> list[{item_id, variant}]` (산 순서) — `/api/me` 에 싣는다.
  - `shelf` 의 동물 `owned` 는 inventory 로(교실 것처럼 `in_rooms` 로 붙이지 않음).
- (2026-12-12 5차, F62·F63) `DESK_SLOTS` 에 `topper` 를 더한다(데이터 파일 검사의 칸 목록도 이것을 따른다). 상품 줄 57개(미정 46)를 데이터 파일에 더한다. 사기·할인·시즌 규칙은 그대로.
- (2026-12-13 8차 1단계, F85·F86) `DESK_SLOTS` 에 `side` 를 더한다(데이터 파일 검사 칸 목록도 따른다). 데이터 파일에 책상 옆 가구 4종(미정 58)과 크리스마스 상품 12개(미정 57, `season: "christmas"`)를 더한다. 사기·할인·시즌 규칙은 그대로.
- (2026-12-13 7차, F72) 데이터 파일의 자국 이름 셋만 바꾼다: `footprints` → `흙먼지`, `snow_steps` → `눈가루`, `puddles` → `물방울`(미정 53). id·값·시즌·가진 것은 그대로.
- (2026-12-13 8차 3단계, F92) 데이터 파일 가구 줄에 `sides: true`(옆모습 그림이 있어 돌릴 수 있음, 미정 62 의 4종) — `Item.sides: bool`(기본 false). 가구가 아닌 줄에 있으면 시작할 때 SystemExit(지금 `size` 검사처럼).

- (2026-12-21 9차, F95) 할인을 진열대 칸마다:
  - `SALE_GROUPS: tuple[tuple[str, tuple[str, ...]], ...]` — 진열대 칸 7개와 거기 드는 slot: `outfit`·`hat`·`effect`·`trail` 은 각자, `desk` = `DESK_SLOTS`, `pet` = `PET_SLOTS`, `room` = `ROOM_SLOTS`. 화면의 칸(`shop.js` `SHELF_TABS`)과 같은 묶음이며, 모든 slot 이 정확히 한 묶음에 드는지 시작할 때 검사한다(빠지면 SystemExit, 지금 데이터 검사처럼).
  - `daily_sales(day, items)` 는 묶음마다 지금과 같은 방식(진열 중·가격 > 0 인 그 묶음 상품을 `sha256(day|group|id)` 로 줄 세워 앞에서 `2 + sha256(day|group)[0] % 2` 개, 상품이 그보다 적으면 있는 만큼)으로 골라 합친다. 할인율 고르기·`sale_price`·`charge` 는 그대로. 공개 인터페이스(이름·돌려주는 모양 `{item_id: percent}`)는 그대로.
- (2026-12-21 9차, F96) API 는 그대로(`owned` 가 이미 있음). 화면만 바뀐다(B10).
- (2026-12-22 10차, F102·F103·F104) 데이터와 시즌 겹침:
  - (고침, 구현 중 발견) `on_shelf` 가 그날 시즌을 **하나**(`season_on`, seasons.json 의 첫 시즌)만 진열해, 12-26~12-31 에는 신년 상품이 안 보였다(FEATURES F102 는 함께 보임). `seasons_on(day) -> tuple[Season, ...]`(그날 걸린 시즌 모두)를 더하고 `on_shelf` 는 그 시즌 중 하나의 상품이면 진열한다. 할인(`daily_sales`)·사기 검사는 `on_shelf` 를 쓰므로 함께 따라온다. 응답의 `season`(장식용 한 시즌)은 지금처럼 `season_on` — 12-26~12-31 은 크리스마스라 장식이 그대로.
  - `seasons.json` 에 `{"id": "newyear", "label": "신년맞이", "start": "12-26", "end": "02-14"}`. 해를 넘기는 시즌은 `_in_season` 이 이미 처리(start > end 이면 start 이후 또는 end 이전).
  - `shop_items.json`: 기존 184개 가격을 `round_half_up(price × 0.7)` 로 한 번 바꿔 적는다(값이 파일에 그대로 보이게 — 코드에 배율을 두면 상품 파일의 가격과 실제 값이 달라 헷갈린다). 새 상품 35개(FEATURES 미정 73)를 칸 묶음 끝에 더한다. 신년 상품은 `"season": "newyear"`, 애완동물 셋은 `variants` 없음. 교실 가구(`sebae_table`·`coat_rack`)는 `size`·`sides` 를 그림에 맞춰.

### B21. room (2026-12-10 3단계, F40·F41·F42·F43·F44)
- 책임: 교실 공용 치장 — 교실 상품 사기(교실 하나를 골라, 산 사람 기록), 놓기·넣어 두기·털색 바꾸기 권한, 바닥재·벽지·러그는 하나만, 놓을 수 있는 수, 보드 응답의 놓인 것
- 위치: `src/room.py`
- 공개 인터페이스:
  ```
  ONLY_ONE = ("floor", "wall", "rug")            # 교실마다 하나만 놓인다
  MAX_PLACED = {"furniture": 8, "pet": 4}
  @dataclass(frozen=True) class RoomOrder: project_id: int; item_id: str; variant: str | None
  @dataclass(frozen=True) class RoomChange: placed: bool | None; variant: str | None
  check_variant(entry: Item, variant: object) -> str | None   # 순수: 털색이 있는 상품은 그중 하나(없거나 틀리면 400), 없는 상품에 값이 오면 400
  to_put_away(placed: list[Item], entry: Item) -> list[str]   # 순수: entry 를 놓을 때 넣어 둘 것(같은 ONLY_ONE 칸), 수 넘으면 ValidationError
  buy_for_room(conn, user_id, order: RoomOrder, day, now) -> dict   # {coins, item_id, paid, project_id}
  room_items(conn, viewer_id, project_id) -> dict   # 꾸미기 창: {can_buy, items: [{item_id, slot, label, variant, placed, bought_by: {id, name}, bought_at, can_manage}]}
  set_item(conn, actor_id, project_id, item_id, change: RoomChange) -> dict   # 바뀐 한 줄
  decor_of(conn, project_id) -> list[dict]          # 놓인 것만 [{item_id, slot, variant}], 데이터 파일 순서
  shelf_rooms(conn, user_id) -> dict                # 매점용 {rooms: [{id, name}], in_rooms: {item_id: [project_id]}} — 내가 참여한 교실만
  ```
- 사기: `BEGIN IMMEDIATE` 한 트랜잭션에서 그 교실 참여자인지(`require_participant`, 아니면 403) → 교실 칸 상품인지(아니면 400) → 털색 검사 → 그 교실에 이미 있으면 409 → `shop.charge`(진열·잔액·장부) → `room_items` 줄(`placed = 1`, 함께 넣어 둘 것은 `to_put_away` 로, 가구·동물 수가 넘으면 산 것은 넣어 둔 채로 두고 응답 `placed: false`) → `bump_version`. 두 번 눌러도 PK 로 두 번째는 409.
- 넣어 두기·꺼내기·털색: 산 사람 또는 `can_manage`(담당자·관리자)만, 아니면 403. 보기는 `require_member`(관리자 포함). 꺼낼 때 `to_put_away` 로 같은 ONLY_ONE 칸을 넣어 두고, 수를 넘으면 400 '하나를 넣어 두고 놓아 주세요'. 바뀌면 `bump_version`.
- 교실을 없애면 `room_items` 도 지운다(`projects._DELETE_STATEMENTS` 에 한 줄). 산 사람 계정이 꺼져도 줄은 남는다.
- 의존: B2, B4(`require_participant`·`require_member`·`can_manage`·`bump_version`), B20(`item`·`charge`·`catalog`)
- (2026-12-11 4차, F54) 애완동물이 빠진다.
  - `MAX_PLACED = {"furniture": 8}`, `buy_for_room` 에 동물을 보내면 400(`NOT_ROOM_ITEM_MSG`), `decor_of`·`room_items` 에 동물 없음.
  - `pets_in_room(conn, project_id) -> list[{owner_id, item_id, variant}]` — 승인된 참여자들의 `inventory` 동물을 사람(참여 순)마다 산 순서로 줄 세운 뒤 **돌아가며 하나씩** 골라 `MAX_ROOM_PETS = 8` 마리까지. 순수 부분 `round_robin(groups, limit)` 은 따로 시험한다.
  - 보드 응답(B6 `board_view`)이 `decor` 옆에 `pets` 로 싣는다. 동물을 사거나 털색을 바꾸면 내가 참여한 모든 교실의 `bump_version`(다른 사람 화면에 3초 안에).

- (2026-12-13 6차 추가, F71) `my_room_items(conn, user_id) -> list[dict]` — 내가 승인된 참여자인 교실마다 **내가 산** `room_items` 줄(넣어 둔 것 포함)을 `[{project_id, project_name, items: [room_items 의 한 줄 모양(_item_json)]}]` 로, 교실 id 순·물건은 데이터 파일 순. 물건이 없는 교실은 뺀다. `can_manage` 는 그 교실 권한대로(산 사람이라 늘 참).

- (2026-12-13 8차 2단계, F87) 쉼터 바닥 자리.
  - 상수: `LOUNGE_COLS = 64`, `LOUNGE_ROWS = 12`, `AUTO_GAP = 1`(새로 놓을 때 다른 가구와 띄울 칸), `MAX_PLACED = {"furniture": 12}`.
  - 가구 크기는 B20 데이터 파일의 `size: [너비, 깊이]`(칸) — `Item.size: tuple[int, int] | None`(가구만, 없으면 데이터 시험이 잡는다).
  - 순수 함수 (`src/room_layout.py` 새 파일, room.py 가 300줄을 넘지 않게):
    ```
    @dataclass(frozen=True) class Box: x: int; y: int; w: int; d: int
    overlaps(a: Box, b: Box, gap: int = 0) -> bool
    inside(box: Box) -> bool                          # 0 ≤ x, x+w ≤ 64, 0 ≤ y, y+d ≤ 12
    free_spot(taken: list[Box], size: tuple[int, int]) -> tuple[int, int] | None   # 위 줄부터·왼쪽부터, AUTO_GAP 띄움
    check_layout(boxes: dict[str, Box]) -> None       # 바닥 밖이거나 서로 겹치면 ValidationError(어느 가구인지 이름)
    ```
  - 자리 정하기: `buy_for_room` 과 `set_item(placed=True)` 가 가구를 놓을 때 `free_spot` 으로 `pos_x`·`pos_y` 를 채운다. 자리가 없으면 사기는 넣어 둔 채로(`placed: false`), 꺼내 놓기는 400 '쉼터에 빈자리가 없어요. 다른 가구를 옮기거나 넣어 두세요.'. 넣어 두면 자리를 NULL 로.
  - `move_furniture(conn, actor_id, project_id, moves: list[tuple[str, int, int]]) -> list[dict]` — 한 트랜잭션: `require_participant`(교실 참여자 누구나, 2026-12-13 사용자 결정, 아니면 403) → 모두 그 교실에 **놓인 가구**인지(아니면 400, 없는 id 는 404) → 옮긴 뒤 모습을 `check_layout`(옮긴 것끼리 겹치거나 바닥 밖이면 400) → 옮기지 않은 가구와 겹치면 409 '그사이 다른 사람이 가구를 옮겼어요. 다시 불러올게요.' → 저장, `bump_version` → `decor_of`. 빈 목록·같은 id 두 번은 400.
  - `decor_of` 의 가구 줄에 `x`·`y`·`w`·`d` 를 싣는다(바닥재·벽지·러그는 없음).
- (2026-12-13 8차 3단계, F92) 가구 옆모습으로 돌리기.
  - 방향 `FACINGS = ("front", "right", "left")`. 순수 함수(`room_layout.py`): `turned(size: tuple[int, int], facing: str) -> tuple[int, int]` — 옆(`right`·`left`)이면 (깊이, 너비)로 바꾼다. 칸 묶음(`Box`)은 늘 돌린 뒤 크기.
  - `move_furniture(conn, actor_id, project_id, moves: list[Move])` — `@dataclass(frozen=True) class Move: item_id: str; x: int; y: int; facing: str | None = None`(None 이면 지금 방향 그대로). 검사 순서는 지금 그대로에 더해: 방향이 셋 밖이면 400 '방향은 앞·오른쪽·왼쪽 중 하나예요.', 앞이 아닌데 `sides` 가 없는 가구면 400 '이 가구는 돌릴 수 없어요.'. 겹침·바닥 밖 판정은 돌린 크기로(옮긴 것끼리 400, 그대로 둔 것과 409).
  - 넣어 두면 자리 NULL 과 함께 방향을 `front` 로. 사기·꺼내 놓기는 늘 앞모습으로 `free_spot`.
  - `decor_of` 의 가구 줄에 `facing` 을 더하고 `w`·`d` 는 돌린 크기로 싣는다. 판 15 → 16 이주의 `fill_positions` 는 바뀌지 않는다(모두 앞).
  - 모듈 나누기: 8차 2단계에서 room.py 가 387줄로 '300줄을 넘지 않게'를 넘었으므로, 자리·방향을 다루는 DB 함수(`_box`·`_furniture_boxes`·`_spot_for`·`_set_spot`·`fill_positions`·`_place` 의 자리 부분·`move_furniture`)를 **`src/room_spots.py`**(B21 안, 새 파일)로 옮긴다. 공개 이름은 `room.move_furniture`·`room.fill_positions` 로 그대로 다시 내보내 B2·B9·시험의 import 를 바꾸지 않는다.

### B22. ideas (2026-12-21 9차, F99)
- 책임: 교실마다 하나인 아이디어판의 선·글 상자 쓰기·옮기기·고치기·지우기·모두 지우기, 입력 검사
- 위치: `src/ideas.py`(규칙·DB), `src/routes/ideas_api.py`(API)
- 공개 인터페이스:
  ```
  BOARD_W, BOARD_H = 1600, 900            # 판 좌표 (16:9), 화면은 너비에 맞춰 줄인다
  PEN_COLORS = ("ink", "red", "blue", "green", "orange", "purple")   # 화면 팔레트 토큰 이름
  PEN_SIZES = (4, 10)                     # 가늘게·굵게 (판 좌표)
  MAX_POINTS = 500                        # 선 하나의 점 수 (화면이 넘으면 나눠 보낸다)
  MAX_TEXT_LEN = 100
  MAX_ITEMS = 2000                        # 교실마다 살아 있는 것
  check_stroke(points, color, size) -> list[list[int]]   # 점 2~MAX_POINTS 개, 정수 좌표 0~BOARD_W × 0~BOARD_H, 색·굵기 목록 안. 아니면 ValidationError
  check_text(text) -> str                                 # 앞뒤 공백 뺀 1~100자
  list_items(conn, actor_id, project_id) -> list[IdeaView]          # 살아 있는 것, id 오름차순(뒤가 위). require_member(관리자는 보기)
  add_stroke(conn, actor_id, project_id, stroke: StrokeDraft) -> IdeaView
  add_text(conn, actor_id, project_id, note: TextDraft) -> IdeaView   # TextDraft(text, x, y, color)
  edit_text(conn, actor_id, item_id, text=None, x=None, y=None) -> IdeaView   # 글 상자만, 선이면 ValidationError
  erase(conn, actor_id, item_ids: list[int]) -> int      # 지운 수. 누구 것이든(참여자), 이미 지운 것은 건너뜀, 한 번에 200개까지
  clear_board(conn, actor_id, project_id) -> int          # 담당자·관리자만(require_owner), 아니면 PermissionDenied
  IdeaView = {id, kind: "stroke"|"text", color, size?, points?, text?, x?, y?, mine: bool}
  ```
- 쓰기는 승인된 참여자만(`require_member` + 관리자는 참여하지 않은 교실이면 PermissionDenied '보기만 할 수 있어요'), 지운 것은 `removed_at`·`removed_by` 만 채우고 남긴다(메모·쓰레기통처럼), 살아 있는 것이 `MAX_ITEMS` 면 ValidationError '아이디어판이 꽉 찼어요. 조금 지운 뒤 써 주세요.'
- 바꿀 때마다 같은 트랜잭션에서 `projects.board_version + 1`(폴링이 그대로 알아챈다). 작성자 이름은 응답에 넣지 않는다(`mine` 만) — 판은 함께 쓰는 낙서장이라.
- 의존: B2, B4(require_member·require_owner·bump_version)

### B23. rewards (2026-12-21 9차, F93·F94)
- 책임: 화면을 열 때 한 번 부르는 '들어왔어요'(check-in) — 출석 코인, 끝난 스프린트 성적 굳히기와 보상
- 위치: `src/rewards.py`. 장부 쓰기는 B15 `coins` 에 함수를 더한다.
- 공개 인터페이스:
  ```
  GRADE_COINS = {"A+": 10, "A": 8, "B+": 7, "B": 6, "C+": 5, "C": 4, "D": 2, "F": 0}   # 1주 기준, 미정 64
  WEEK_DAYS = 7; MAX_REWARD_DAYS = 28                                                 # 기간 비례·상한 (미정 71)
  grade_coins(grade, days) -> int   # 0 이면 0, 아니면 max(1, floor(GRADE_COINS[grade] × min(days, 28) ÷ 7 + 0.5))
  ATTENDANCE_COINS = 1
  REWARD_FROM = date(2026, 12, 21)        # 이 날 이전에 끝난 스프린트는 주지 않음 (미정 66)
  check_in(conn, user_id, today, now) -> list[Gain]
      # 1) 출석: coins.award_once(user, 'attendance', ref=today, 1) — 하루 한 번
      # 2) 성적: 내가 완료자(completed_by)인 셈에 드는 일이 있는 스프린트 중 end_date < today 이고
      #    end_date >= REWARD_FROM 인 것마다 settle(sprint) 로 성적·기간을 굳히고, grade_coins(grade, days) > 0 이면
      #    coins.award_once(user, 'sprint_grade', ref=f"sprint:{id}:{created_at}", amount)
      # Gain = {kind: "attendance"} | {kind: "sprint_grade", room, sprint_number, grade, days}, 모두 amount 포함
      # 새로 들어간 장부 줄만 돌려준다 (이미 받았으면 빈 목록)
  settle(conn, sprint_id, now) -> SprintResult   # sprint_results 에 없으면 지금 진행률(board_rules.progress)과
      # report.grade_of, 지금 기간(종료일 − 시작일 + 1)으로 만들어 넣고(INSERT OR IGNORE — 동시에 둘이 열어도 하나), 있으면 그대로 돌려준다
  ```
- B15 `coins` 에 더함: `award_once(conn, user_id, reason, ref, amount, at) -> bool` — `INSERT OR IGNORE`(부분 UNIQUE `user_id, reason, ref`), 들어갔으면 True.
- 비활성 계정은 로그인이 안 되므로 따로 막지 않는다. 내보내진 사람도 완료한 스프린트가 있으면 받는다(교실이 아니라 완료한 일 기준).
- 성적을 굳힌 뒤 종료일을 늦춰도 결과·기간·코인은 그대로(굳힌 줄을 지우지 않는다). 기간을 굳혀야 먼저 받은 사람과 나중에 받은 사람의 코인이 같다. 판 18 전에 굳힌 줄(days 없음)은 스프린트 날짜로 센다. 교실을 없애면 sprint_results 는 CASCADE 로 지워지고 장부 줄은 남는다(코인처럼).
- 의존: B2, B5(스프린트 조회), B6(`board.sprint_tasks`, `board_rules.is_counted`·`progress`), B12(`report.grade_of`), B15

### B9. web
- 책임: Flask 앱 조립, 페이지·JSON API 라우트, 세션 로그인, CSRF 헤더 검사, 도메인 예외 → HTTP, 업로드 크기 제한, ProxyFix(터널 뒤 HTTPS 인식)
- 위치: `src/app.py`(create_app), `src/routes/pages.py`, `src/routes/api.py`(로비·보드·포스트잇·회의록·메모·담당자 관리), `src/routes/account_api.py`(계정·내 캐릭터·아바타), `src/routes/admin_api.py`, `src/routes/common.py`(DB 연결·로그인 사용자·본문 읽기), `run.py`
- 정적 파일 판 주소 (9차 고침, 비기능 '배포 반영'): Cloudflare 가 `/static/*` 에 `Cache-Control: max-age=14400` 을 붙여, 서버를 고쳐도 브라우저가 4시간 동안 예전 CSS·JS 를 새 HTML 과 섞어 쓴다(아이디어판이 화이트보드 아래에 펼쳐져 보임).
  - `src/assets.py`(새로): `asset_version(static_dir: Path) -> str` — static 아래 모든 파일의 상대 경로와 내용을 정렬해 sha256, 앞 12자. 서버가 뜰 때 한 번 센다(파일을 고치면 서비스 재시작이 이미 절차).
  - 라우트 `GET /static/v/<version>/<path:filename>` → static 폴더에서 같은 파일을 내주고 `Cache-Control: public, max-age=31536000, immutable`. 판 번호가 지금과 달라도 지금 파일을 준다(예전 HTML 이 남아 있어도 깨지지 않게). 없는 파일은 404.
  - Jinja 전역 `asset_url(filename)` → `/static/v/<지금 판>/<filename>`. 모든 템플릿의 `url_for('static', filename=…)` 을 이것으로 바꾼다(CSS·JS·그림).
  - JS 모듈의 상대 import(`./api.js`)와 CSS 의 상대 `url(../img/…)` 은 판 주소 아래에서 풀리므로 저절로 같은 판을 쓴다. JS·CSS 안에 `/static/img/…` 처럼 절대 주소로 적은 그림은 예전 주소 그대로 두되, 예전 `/static/<file>` 응답은 `Cache-Control: no-cache`(ETag 로 다시 확인)로 바꿔 캐시가 오래 남지 않게 한다.
- 공개 인터페이스: `create_app(settings: Settings, conn_factory=None) -> Flask` 와 아래 HTTP 계약
  | 메서드 경로 | 설명 |
  |---|---|
  | GET `/login` `/signup` `/` `/p/<id>` `/p/<id>/manage` `/admin` `/me` `/shop` | 페이지 (로그인 필요한 곳은 `/login` 으로, `/shop` 은 매점) |
  | POST `/api/login` `/api/logout` `/api/signup` | 인증 |
  | GET `/api/me` · PUT `/api/me/character` · POST `/api/me/character/image` · PUT `/api/me/password` | 내 정보·캐릭터 |
  | GET `/api/lobby` · POST `/api/join` `{code}` → `{project_id}` | 로비 (내 교실만) · 초대 코드로 참여 (2026-12-07, 예전 `/api/projects/<id>/join` 은 없앰) |
  | POST `/api/hall/here` → `{people}` · POST `/api/hall/leave` | 복도 신호와 지금 복도에 있는 사람들 (F25) |
  | GET/POST/DELETE `/api/projects/<id>/invite` | 초대 코드 보기·새로 만들기·끄기 (담당자·관리자) |
  | GET `/api/projects/<id>/board?sprint=<sid>` · GET `/api/projects/<id>/board/version` | 보드·폴링 |
  | POST `/api/sprints/<sid>/tasks` · PATCH `/api/tasks/<tid>` · POST `/api/tasks/<tid>/move` · `/discard` · `/restore` · GET `/api/tasks/<tid>/history` | 포스트잇 |
  | GET `/api/sprints/<sid>/trash` · POST `/api/sprints/<sid>/trash/empty` | 쓰레기통 · 비우기(담당자) |
  | POST `/api/projects/<id>/memos` · DELETE `/api/memos/<mid>` | 메모판 (목록은 보드 응답의 `memos`) |
  | POST `/api/sprints/<sid>/minutes/parse` · POST `/api/sprints/<sid>/minutes/commit` | 회의록 |
  | GET `/api/projects/<id>/members` · POST `/api/projects/<id>/members/<uid>/remove` · POST `/api/projects/<id>/sprints` · PATCH `/api/sprints/<sid>` | 담당자 관리 (승인·거절은 없앰) |
  | GET/POST/PATCH `/api/admin/users…` `/api/admin/projects…` | 관리자 |
  | DELETE `/api/me/character/image` | 사진 얼굴 빼기 |
  | GET `/api/me/coins` | 내 코인 수 `{coins}` (`/api/me`·move 응답에도 `coins`) |
  | GET `/p/<id>/sprints/<sid>/report[?ai=1]` | 스프린트 정리 보고서 페이지(A4 인쇄용, 서버에서 그림). ai=1 이면 LLM 총평 시도 — `Sec-Fetch-Site` 가 cross-site·same-site 면 무시(다른 사이트 링크로 호출 유도 방지) |
  | GET `/avatars/<user_id>.png` | 업로드 얼굴 (같은 프로젝트 멤버 또는 본인만) |
  | (2026-12-10) GET `/forgot` `/reset?token=` · POST `/api/password/forgot {email}` → 늘 같은 답 · POST `/api/password/reset {token, password}` | 비밀번호 찾기 (F26, 로그인 없이) |
  | POST `/api/signup` 에 `email` (선택) · PUT `/api/me/email {password, email}` | 이메일 (F26) |
  | GET `/api/notes?box=inbox\|sent&before=` · POST `/api/notes {to, body}` · POST `/api/notes/<id>/read` · DELETE `/api/notes/<id>` · GET `/api/notes/unread` → `{unread, notices}` · GET `/api/notes/recipients` | 쪽지 (F27). `unread` 폴링 응답에 공지 새 점(`notices: bool`)도 함께 |
  | GET `/api/notices` · POST `/api/admin/notices` · PATCH/DELETE `/api/admin/notices/<id>` | 공지사항 (F31) |
  | GET `/join/<code>` | 초대 링크 확인 화면 (F33). 로그인 안 했으면 `/login?next=/join/<code>` |
  | (2026-12-10 2단계) GET `/api/shop` → `shelf` · POST `/api/shop/buy {item_id}` → `{coins, item_id, paid}` | 상점 (F35·F36·F39) |
  | PUT `/api/me/character {look}` (바뀜: 예전 `{preset_key, colors, accessory}` 대신) · PUT `/api/me/desk {desk}` · GET `/api/me` 에 `owned`·`look_catalog` | 바탕·옷장·책상 (F34·F37·F38) |
  | (2026-12-10 3단계) POST `/api/shop/buy {item_id, project_id?, variant?}` — 교실 칸 상품이면 `project_id` 필수(B21), 아니면 지금처럼(B20). GET `/api/shop` 에 `rooms`·`in_rooms`(B21 `shelf_rooms`) | 교실 상품 사기 (F40) |
  | GET `/api/projects/<id>/room` → `room_items` · PATCH `/api/projects/<id>/room/<item_id> {placed?, variant?}` | 교실 꾸미기 창 (F40) |
  | GET `/api/me/room-items` → `{rooms: my_room_items}` (로그인 필요, 2026-12-13 F71) | 내 교실 물건 |
  | (2026-12-13 8차 2단계) PUT `/api/projects/<id>/room/layout {moves: [{item_id, x, y}]}` → `{decor}` (B21 `move_furniture`, 로그인·CSRF, x·y 는 정수만) · 보드 응답 `decor` 의 가구에 `x, y, w, d` | 쉼터 가구 옮기기 (F87) |
  | (2026-12-13 8차 3단계) 같은 PUT 의 moves 줄에 `facing?`(`front`·`right`·`left`, 글자가 아니면 400) · 보드 응답 decor 가구에 `facing` | 가구 돌리기 (F92) |
  | (2026-12-21 9차) POST `/api/me/check-in {}` → `{coins, gains: [Gain]}` (B23, 로그인·CSRF). 모든 화면의 `initTopbar` 가 한 번 부른다 | 출석·성적 보상 (F93·F94) |
  | (2026-12-21 9차) 스프린트 응답(`board.sprints[]`·PATCH 응답)에 `end_editable` | 종료일 칸 (F98) |
  | (2026-12-21 9차) GET `/api/projects/<id>/ideas` → `{items, can_write, can_clear}` · POST `/api/projects/<id>/ideas {kind: "stroke", points, color, size}` 또는 `{kind: "text", text, x, y, color}` → `{item}` (201) · PATCH `/api/ideas/<id> {text?, x?, y?}` → `{item}` · POST `/api/projects/<id>/ideas/erase {ids: [..]}` → `{erased}` · POST `/api/projects/<id>/ideas/clear {}` → `{erased}` (모두 로그인·CSRF, 400·403·404 는 지금 오류 모양) | 아이디어판 (F99) |
  | 보드 응답에 `decor: [{item_id, slot, variant}]` | 교실에 놓인 것 (F41~F44) |
  | (2026-12-11 4차) POST `/api/shop/buy {item_id, variant?}` — 동물은 `variant` 필수, `project_id` 는 교실 칸(가구·바닥·벽·러그)만 · PATCH `/api/me/pets/<item_id> {variant}` · GET `/api/me` 에 `pets` | 애완동물 사기·털색 (F54) |
  | 보드 응답에 `pets: [{owner_id, item_id, variant}]`·`trash_emptied_at` | 따라온 동물·청소부 (F54·F47) |
  | POST `/api/hall/here {place?: "hall"\|"shop", browsing?: bool}` → `{people}` (같은 장소 사람, 사람마다 `browsing`·`pets`) · POST `/api/hall/leave` 그대로 | 매점에 함께 있기 (F56). 본문이 없으면 지금처럼 복도 |
  | `/login`·`/signup` 의 `next` | 같은 사이트 경로(`/` 로 시작, `//`·`\\` 아님)만 따른다. 가입 뒤에는 `/me?welcome=1&next=…` (F2) |
- CSRF: 상태를 바꾸는 `/api/*` 는 `Content-Type: application/json`(업로드는 multipart) **과** `X-Requested-With: sprintboard` 헤더가 없으면 403. 세션 쿠키 SameSite=Lax·HttpOnly, Secure 는 설정값.
- 실행: `run.py` 가 waitress 로 `0.0.0.0` 이 아닌 `127.0.0.1:5006` 에 띄운다(외부는 터널로만).
- 의존: B1~B8, B11, B12, (2026-12-10) B17, B18, B19, B20, B21
- 위치 더함: `src/routes/room_api.py`(교실 꾸미기 창 API)
- (2026-12-21 9차) 위치 더함: `src/routes/ideas_api.py`(B22). check-in 은 `account_api.py` 에. 의존에 B22·B23 을 더한다.
- (2026-12-21 9차 고침 4) 실패한 요청 기록: 사용자 보고 '종료일 저장 → 문제가 생겼어요. 다시 해 주세요'(우리 서버의 JSON 오류가 아닌 응답, 서버 기록에는 오류 없음 — 서버 재시작 중 Cloudflare 502 등으로 추정, 재현 안 됨). `app.py` after_request 에서 `/api/` 응답이 400 이상이면 WARNING 한 줄(방법·경로·상태 코드만, 본문·사용자 이름은 남기지 않음)을 남겨 다음에 같은 일이 있으면 서버까지 왔는지 가린다.
- (2026-12-21 9차 고침 5) 요청 방식 바꿔 보내기: 사용자 네트워크가 PATCH 를 막아 종료일 저장이 서버에 닿기 전에 403(서버 기록 없음, 휴대폰 데이터로는 됨). 길 24개(PATCH·PUT·DELETE)를 하나씩 POST 로 옮기지 않고, 새 모듈 `src/method_override.py` 의 WSGI 미들웨어 `MethodOverride` 가 라우팅 전에 풀어 준다: **POST** 이고 경로가 `/api/` 로 시작하고 헤더 `X-HTTP-Method-Override` 가 `PATCH`·`PUT`·`DELETE` 중 하나면 `REQUEST_METHOD` 를 그 값으로 바꾼다. 그 밖(GET 에 붙은 헤더, 다른 값, `/api/` 밖)은 그대로 둔다 — GET·HEAD 로 바꾸지 못하게 해 CSRF 검사(안전한 방식은 건너뜀)를 비켜 가지 못한다. 바뀐 방식으로 CSRF·라우트·권한이 지금과 똑같이 돈다. `create_app` 에서 ProxyFix 안쪽에 감싼다. 라우트·응답은 바뀌지 않고, 원래 방식으로 오는 요청도 계속 받는다.

### B10. frontend
- 책임: 로비(복도의 방 문들), 사무실 장면(화이트보드·책상·캐릭터), 포스트잇 드래그·상세·완료 입력·쓰레기통, 진행률, D-day, 폴링, 캐릭터 꾸미기, 관리 화면
- 위치: `src/templates/*.html`, `src/static/css/{tokens,base,office,board,character}.css`, `src/static/js/{api,board,drag,office,character,minutes,manage,auth,lobby,me,admin,report}.js`, `src/templates/report.html`, `src/static/css/report.css`, `src/static/fonts/`
- 화면 배치 (사무실 `/p/<id>`):
  ```
  ┌ 머리: 방 이름 · 스프린트 고르기(지난 것은 "읽기 전용" 표시) · 진행률 막대 · [회의록] [+할 일] ┐
  │ ┌──────────────── 화이트보드 (화면의 약 70%) ───────────────── D-8 ┐ │
  │ │ 해야할일      │ 진행중              │ 완료          │ │
  │ │ ─높음─────    │ ─🐱 수진─────       │ 결과 한 줄    │ │
  │ │ ─보통─────    │ ─🐻 민수─────       │ ✔ 완료자      │ │
  │ │ ─낮음─────    │                     │          🗑   │ │
  │ └───────────────────────────────────────────────────────────┘ │
  │   ↑ 화이트보드 오른쪽 벽에 세로로 긴 코르크 메모판(📌 메모, [+메모])   │
  │  (보드 앞) 일이 없는 캐릭터들이 서서 보드를 바라봄               │
  │  (바닥) 책상 줄: 진행중 일이 있는 캐릭터가 앉아서 타자           │
  └ 방 테마: 사무실(나무 바닥·화분·커피) / 교실(칠판 틀·교탁·창문) ┘
  ```
- 캐릭터(F21 도트): 16×22 칸 픽셀 스프라이트(위 두 줄은 토끼 귀·똥머리 자리)를 SVG `<rect>` 격자로 그린다(`shape-rendering: crispEdges`). 프리셋(종·머리 모양)·색 3가지·소품은 지금 데이터 그대로 쓰고, 부품별 픽셀 지도(문자열 격자)를 겹쳐 칠한다. 자세 2개(서서 보드를 보는 뒷모습, 앉아서 노트북 치는 앞모습) + 얼굴만(이름표). 움직임은 2프레임을 `steps()` 애니메이션으로 번갈아(숨쉬기·타자), `prefers-reduced-motion` 이면 멈춤. 올린 사진은 canvas 로 16×16 으로 줄인 뒤 확대(`image-rendering: pixelated`)해 머리 칸에 넣는다.
- 드래그: Pointer Events 로 직접 구현(마우스·터치 같음). 놓은 곳(칸·줄·쓰레기통)에 따라 move/discard API. 완료 칸에 놓으면 결과 입력 창, 취소하면 원래 자리. 실패(409 등)면 원래 자리로 되돌리고 안내 후 보드 다시 받기.
- 메모판: 화이트보드 오른쪽 벽의 코르크판에 작은 포스트잇(압정)으로 붙음. [+메모] 창에 글·색·"익명" 체크(기본 켬). 익명이면 서명 자리에 "익명의 동료", 아니면 이름. 내 메모·떼기 권한이 있으면 ✕ 단추. 좁은 화면에서는 보드 아래로 내려가고 접을 수 있다. 할 일 포스트잇과 섞이지 않게 모양(작은 정사각·압정)과 판을 따로 둔다.
- 프린터기(F20): 사무실 바닥 왼쪽에 작은 책상 위 프린터(SVG). 누르면 종이가 나오는 짧은 움직임 뒤 지금 보고 있는 스프린트의 보고서를 새 탭으로 연다. 스프린트가 없으면 흐리게.
- 보고서 페이지: 목록은 한 항목 한 줄(넘치면 …), 종이는 높이를 고정하지 않고 min-height(넘쳐도 잘라 버리지 않음) — 분량 상한(분류 6·남은 일 8·사람 10)으로 한 장에 들어가게. `@page { size: A4; margin: 12mm }`, 화면에서는 A4 비율 종이 한 장처럼 보이고 위쪽에 'AI 총평 넣기'(키 있을 때만, 외부 전송 안내), 오른쪽 위에 인쇄·저장 아이콘(저장은 문서 제목을 파일 이름으로 바꾸고 window.print → 'PDF로 저장'), 인쇄할 때는 단추를 숨긴다. 뽑은 날짜는 종이 오른쪽 위·왼쪽 아래에 날짜만. 구성: 머리(방·스프린트 번호·기간·진행 중이면 '중간 정리' 표시) → 숫자 비교 표(이전 대비 ▲▼) → 분류별 완료 목록 → 넘어갈 일 → 참여자별 완료 수 → (AI 총평이면) 총평·핵심 3줄. 귀여운 톤은 유지하되 인쇄용이라 색을 옅게.
- 일 가져오는 모션(F22): `office.js` 의 순수 함수 `pickups(oldBoard, newBoard)` 가 이전 보드에서 todo 였고 새 보드에서 doing 인 일을 찾아 `[{taskId, assigneeId, wasWorking}]` 로 돌려준다(사람마다 하나). 새 보드를 그린 직후, 그 사람의 새 자리(책상 캐릭터)를 잠깐 숨기고 화면 위 층(`position: fixed`)에 움직임용 캐릭터를 띄워 이전 위치(보드 앞 서 있던 자리, 없으면 포스트잇이 있던 칸)에서 새 책상 위치로 `steps()` 로 옮긴 뒤(약 1.5초) 지우고 책상 캐릭터를 보인다. wasWorking 이면 캐릭터 대신 작은 도트 포스트잇만 날아간다. `prefers-reduced-motion` 이면 건너뛴다. 움직임 중에 다시 그려지면 진행 중인 움직임을 지우고 새 상태를 그대로 보인다. `character.js` 에 자세 "carrying"(앞모습, 두 팔을 들어 머리 위에 노란 포스트잇, 다리 2프레임 걷기) 추가. 서버·API·데이터 변경 없음.
- 이름표(F23): `.person`(보드 앞)과 `.desk` 를 `tabindex=0` 으로 두고 이름표·진행 글을 말풍선(캐릭터 머리 위 absolute, 최대 폭·말줄임)으로 기본 숨김. 보이는 조건: 마우스는 `:hover`(단 `@media (hover: hover)` 기기만 — 터치는 누른 뒤 :hover 가 남는다), 키보드는 `:focus-visible`, 터치는 office.js 가 pointerup 의 `pointerType === "touch"` 일 때 `.show-name` 토글(혼합 기기 포함), 바깥을 누르면 지움. 3초 다시 그리기 전에 초점·`.show-name` 을 기억했다가 되살린다. 이름과 진행 수는 캐릭터 SVG aria-label("이름, 할 일 n개 진행 중")에 늘 있고 말풍선은 aria-hidden.
- 확인 창: 브라우저 `window.confirm` 은 쓰지 않는다. `base.html` 의 `#confirm-dialog`(도트풍, 머리줄 X)를 `api.js` 의 `askConfirm({title, message, hint, ok, danger, icon})` 가 채워 열고 Promise<boolean> 으로 답한다 (새 초대 코드 만들기·쓰레기통 비우기·메모 떼기·내보내기).
- 위 막대: 화면 이름 TeamSchool, 내 캐릭터는 얼굴(`initTopbar` 가 `/api/me` 로 받아 `miniAvatar` 로 그림, 꾸미기에서 바꾸면 `setTopbarFace`), 내 코인 칸(`#coin-chip`, 처음 수는 `pages.py` 의 `coin_count(user)` 로 서버가 그림, 완료 이동 응답의 `coins` 로 `setTopbarCoins` 가 고치고 늘면 동전이 돌며 `코인 +n` 알림), 나가기는 도트 아이콘 단추.
- 코인(`src/coins.py`): 할 일이 완료가 아니다가 완료로 옮겨지면 `move_task` 가 같은 트랜잭션에서 완료한 사람(`completed_by` = 옮긴 사람)에게 1개(`coin_ledger`). 한 일에 한 번: 이월 사슬의 처음 일(`chain_root`)을 `task_id` 로 쓰고 완료 코인은 `task_id` 부분 UNIQUE 라 `INSERT OR IGNORE`. 버리기·되돌리기로 걷지 않고, 방을 없애면 `task_id` 만 NULL(코인은 남음). `coins_of` 는 합계. API: `/api/me` 의 `coins`, `GET /api/me/coins`, `POST /api/tasks/<id>/move` 응답의 `coins`.
- 매점(`/shop`, `shop.html`·`shop.js`): 복도(`lobby.html`) 첫머리 — 첫 쪽 복도 맨 왼쪽, 첫 교실 앞 — 의 내려가는 계단 `#to-shop`(lobby.js `stairsItem`)으로 간다. 옆에서 본 계단: 맨 위 계단참(`--landing`)과 6단(`span.stair-step`, `--i` 단마다 복도와 같은 벽·굽도리·바닥 선·바닥 무늬를 `--stair-rise` 만큼 내려 그림, 왼쪽 가장자리 테두리 = 한 단 위 디딤판 끝, 내려갈수록 디딤판을 `color-mix` 로 어둡게)이 왼쪽 아래로 내려가 복도 아래 끝 밖으로 이어지고, 벽에 같은 기울기(3/4)의 쇠 난간 `stair-rail.svg`, 그 위에 글자 없이 아래쪽 초록 화살표(`exit-arrow.svg` 를 돌린 것). 교실이 늘면 복도가 오른쪽으로 길어지므로 계단은 첫머리에 두고, `doorsOf(0)` 의 맨 앞 칸(`li.hall-start`, `.classrooms` 왼쪽 여백 `--hall-start` 안에 절대 위치)이라 옆 복도로 넘어가면 첫 쪽 문들과 함께 밀려 간다. 다음 쪽부터는 그 왼쪽 여백이 앞 복도 화살표 자리. 벽·굽도리·바닥 무늬는 가로로 같아 `.hallway` 에 한 번 칠한다. 한 쪽의 문 수는 `--hall-start`·`--hall-side` 를 뺀 너비로 센다. 이 자리 때문에 로비 화면은 `max-width: 80rem`(1440px 에서도 한 쪽 교실 3개). 내 캐릭터는 계단참까지 걸어가 옆모습으로 계단 기울기대로 왼쪽 아래로 내려가 복도 아래 끝 밖으로 사라진 뒤 이동(`.hallway` 가 `overflow: hidden` 이라 잘림), 돌아오면 `/?from=shop` 으로 복도 아래 끝 밖에서 계단을 따라 올라와 계단 옆 바닥에 서서 앞을 본다. 매점 장면은 복도와 같은 벽·굽도리·바닥 위에 왼쪽 계단(`stairs-up.svg`, 위 화살표, 누르면 계단을 올라가 복도로)과 가게 앞(`shop-front.svg`: 간판·줄무늬 차양·내려진 셔터, 간판 글자 `매점`과 셔터에 테이프로 붙인 `준비중..` 쪽지만 HTML). 상품·가격·사기 기능은 아직 없다 (사용자가 상품을 정해 주면 넣는다).
- 복도 내 교실만·초대 코드(F3·F4, 2026-12-07): 복도에는 `/api/lobby` 가 돌려준 내 교실 문만 있다(불 꺼진 교실·자물쇠·`승인 대기` 쪽지·참여 요청 창은 지운다). 복도 그림 바로 아래 오른쪽 `프로젝트 추가` 왼쪽에 같은 모양의 `프로젝트 참여` 단추 → 도트풍 창(`_dialog.html` 형식)에 코드 한 칸(8자, `ABCD-EFGH` 자리표시, 대소문자 상관없음) → `POST /api/join` → 성공하면 창을 닫고 복도를 새로 그린 뒤 '나'가 그 교실 문으로 걸어가 들어간다. 틀리면 창 안에 안내, 막혔으면 남은 분. 참여한 교실이 하나도 없으면 복도 가운데 안내 쪽지("초대 코드를 받아 `프로젝트 참여`를 누르거나 `프로젝트 추가`로 새 교실을 만드세요"). 담당자 관리(`manage.html`·`manage.js`)의 '참여 요청' 칸은 '초대 코드' 칸으로: 지금 코드(크게, 복사 단추), `새 코드 만들기`(있으면 확인 창: 예전 코드는 더 안 됨), `코드 끄기`. 관리자는 모든 교실 문이 열려 있고 참여한 교실이 먼저 놓인다(2026-12-07 사용자 결정).
- 복도에 함께 있기(F25, `hall-people.js`): 복도 화면은 3초마다(탭이 보일 때만) `POST /api/hall/here` 로 신호를 보내고 지금 복도의 다른 사람들을 받는다. 교실 문·계단으로 떠날 때는 `POST /api/hall/leave`(`fetch keepalive`). 받은 사람을 복도 쪽(페이지)마다 번갈아 나눠 한 쪽에 최대 12명. 새 사람은 지금 쪽의 왼쪽·오른쪽 끝 중 가까운 데서 걸어 들어오고, 목록에서 빠진 사람은 가까운 끝으로 걸어 나가 사라진다. 각자 복도 바닥 띠(문 앞, '나'의 걷는 줄과 같은 높이 범위) 안에서 `idle`(서 있기·두리번)·`walk`(좌우로 몇 걸음~한쪽 끝까지)·`chat`(한가한 둘이 서로에게 걸어가 옆모습으로 마주 보고 말풍선 점을 번갈아, 교실 `wander.js` 의 chat 모양·CSS 를 같이 씀)를 몇 초~십몇 초씩 무작위로 한다. 걷기는 `walk.js`(placeAt·stepTo·walkFacing)로 옆모습, 한꺼번에 걷는 사람은 1/3 정도. 문·계단·화살표·`프로젝트` 단추를 가리지 않게 캐릭터는 `pointer-events` 를 이름 보기에만 쓴다. 이름은 F23 과 같은 말풍선(올리기·초점·터치). 화면 폭이 바뀌면 자리를 다시 고른다. `prefers-reduced-motion` 이면 걷지 않고 자리에 서 있기만. 다른 사람의 자리·이야기는 화면마다 따로 정한다(서버는 누가 있는지만).
- 클릭: 포스트잇 상세 창(`task-detail.js`, 오른쪽 위 X 로 닫기) — 내용·요청자(ALL 또는 이름)·하는 사람·결과·붙인 사람과 `+N Day`(붙인 날부터 달력 날짜로 센 날 수), 담당자만 `담당자 지정하기`(얼굴·이름 단추, move API 로 그 사람 진행중 줄), 제목·설명은 글자를 눌러 그 자리에서 고치기(PATCH, Enter·바깥 누르기 저장, Esc 그만두기), 댓글(B14), 이력은 X 옆 시계 단추로 여는 따로 창(옮김은 빼고). 상태 바꾸기·버리기 단추는 없다 — 상태는 끌어서만, 버리기는 쓰레기통으로 끌어서.
- 할 일 붙이기 창: `하나씩 쓰기` / `막 적고 정리하기`(`task-organize.js`) 탭. 정리하기는 `POST /api/sprints/<id>/tasks/organize {text}` 로 후보 `{candidates:[{title, description, priority}], used:'llm'|'lines', reason}` 를 받아 고친 뒤 `POST /tasks/bulk {items}` 로 한 트랜잭션에 붙인다(하나라도 틀리면 하나도 안 붙음, 50개까지).
- AI 키: 내 정보에서 등록한 사용자 키(`users.ai_key`, FLASK_SECRET_KEY 에서 나눈 열쇠로 HMAC-SHA256 키 흐름 XOR + HMAC 꼬리표, 표준 라이브러리만)를 먼저, 없으면 서버 `ANTHROPIC_API_KEY`. 회의록·정리하기·보고서 총평이 모두 같은 `my_ai_key()` 를 쓴다. API 는 등록 여부와 끝 네 글자만 돌려준다.
- 복사기: 보고서를 `?embed=1`(위 막대·방으로 링크 없음)로 교실 위 `<dialog>` 의 iframe 에 띄운다. 그래서 `X-Frame-Options: SAMEORIGIN`, `frame-ancestors 'self'`(다른 사이트는 못 넣음).
- 폴링: 3초마다 `board/version`, 바뀌었을 때만 보드 전체를 다시 받음. 탭이 안 보이면 멈춤.
- (2026-12-10 1단계)
  - 가입 뒤 꾸미기(F2): `auth.js` 가입 성공 → `/me?welcome=1[&next=]`. `me.html` 위에 환영 쪽지("캐릭터를 꾸며 볼까요?")와 `복도로 가기`(또는 `교실로 가기`) 단추, 저장해도 그 자리에 남고 단추로 넘어간다.
  - 완료자(F12): 완료 결과 창에 담당자가 나 아니면 '○○ 이름으로 완료돼요'. 코인 알림은 받은 사람이 나일 때만.
  - 메모 옮기기 버그(F19): 화면에서 재현해 원인을 찾아 `memo-board.js` 를 고친다(서버 `PATCH /api/memos/<id>` 계약은 그대로). 메모 글자는 `.memo` 글자 크기 토큰을 한 단계 내린다(14px 밑으로는 안 내림).
  - 쪽지(F27): 위 막대 코인 칸 왼쪽에 편지 아이콘(`#notes-btn`, 안 읽은 수 뱃지). `notes.js` 가 15초마다(탭이 보일 때만) `/api/notes/unread`, 늘면 편지가 흔들리고 `쪽지가 왔어요` 알림. 창(`_dialog.html` 형식): `받은 쪽지`·`보낸 쪽지` 탭, 쪽지 한 장은 편지지 모양(보낸 사람 얼굴·이름·시각·글), 누르면 읽음, `답장`·`지우기`. `쓰기`: 받는 사람 고르기(얼굴·이름 목록) + 200자 글칸 + 남은 글자 수.
  - 공지사항(F31): 위 막대 편지 왼쪽에 확성기 아이콘(`#notices-btn`, 새 공지면 빨간 점 — 쪽지 폴링 응답의 `notices`). 창에 공지 목록(제목·날짜·본문 접기/펴기). 관리자 화면(`admin.html`)에 `공지사항` 칸: 쓰기·고치기·내리기.
  - 새 일 알림(F28): `lobby.js` 문 위 반 표지판 옆에 도트 쪽지 `새 일 n`(깜박 2프레임, 움직임 줄이기면 멈춤), 문 aria-label 에 '새로 맡은 일 n개'.
  - 메모판 블라인드(F29): 메모판(`#memo-board`) 위 가장자리에 말린 블라인드(픽셀 SVG), 오른쪽에 줄+손잡이 단추(`#memo-blind-cord`, aria-pressed, aria-controls). 누르면 블라인드가 `steps(6)` 으로 내려와(약 0.5초) 메모 목록을 덮고 `[+메모]` 패드는 보인다. 다시 누르면 말려 올라감. `localStorage["memo-blind:<project_id>"]`. 가린 동안 메모 목록은 `inert`·aria-hidden.
  - 진행 표정(F30): `완료도` 글자 자리에 `#progress-face`(16×16 픽셀 SVG, `character.js` 와 같은 픽셀 지도 그리기 도우미). `progressMood(progress)` → `"calm"|"party"|"anxious"|"tired"|"happy"`, 바뀔 때 한 번 통통 튀고, 각 표정은 2프레임(깜박임·땀방울) `steps()`. title·sr 문장은 지금 진행 수 문장.
  - 초대 링크(F33): 담당자 관리 초대 코드 칸의 `복사` 옆 `링크 복사`(`location.origin + /join/코드`). `join.html`: 도트 교실 문 그림 + '○○ 교실에 참여할까요?' + `참여하기`(→ `POST /api/join` → `/p/<id>`) / `복도로`. 틀린 링크·잠금은 안내만.
- (2026-12-10 2단계)
  - 그리기(`character.js`): 바탕은 지금처럼 부품 픽셀 지도를 겹친다 — 머리 모양 6개(긴 생머리·포니테일·양갈래·삐침·까까·바가지)와 동물 4종(햄스터·펭귄·여우·판다: 귀·주둥이·몸 색 규칙)을 앞·뒤·옆 지도로 더하고, 눈 4·안경 4 는 얼굴 줄 지도, 무늬는 털 칸(H)을 규칙(얼룩·줄무늬·양말)으로 다시 칠한다. **옷은 자세마다 따로 그리지 않는다** — 몸 칸(옷 색 C)을 다시 칠하는 규칙(줄무늬·체크 등)과 작은 덧그림(후드·넥타이·멜빵·옷깃·공룡 가시)으로 서기·앉기·옆·걷기에 한꺼번에 입힌다. 모자는 지금 소품처럼 앞·뒤·옆 지도. 상품 id 마다 그림이 없으면 화면에 기본값으로 그리고 Block 시험이 잡는다.
  - 주변 이펙트: 캐릭터 둘레의 별도 SVG 층(`.char-effect`), 2~3프레임 `steps()`. 음표는 앉아서 일할 때만. 걸음 자국: `walk.js` 의 걷기(`stepTo`)가 지나간 자리에 자국 요소를 찍고 0.6초 뒤 지운다(한 사람 최대 8개). 복도·교실 돌아다니기·매점 모두.
  - 책상(`office.js` `computerDesk`): 책상 색은 CSS 변수, 모니터·피규어·마실 것·먹을 것·장식은 책상 위 픽셀 SVG. 일하기 모션(`DESK_MOODS`)에 `drink`·`eat`·`look2`·`figure` 를 더해 가진 것이 있을 때만 뽑는다(지금 하던 모션 고르기 규칙 그대로).
  - 꾸미기 화면(`me.html`·`me.js`): 탭 `바탕`(사람/동물, 머리 모양·눈·안경 또는 종·무늬, 색 3, 빠른 시작 8) · `옷장`(옷·모자·이펙트·자국, 가진 것만, `상점에서 더 보기` 링크) · `내 책상`(책상 미리보기 + 칸별 가진 것). 저장은 탭마다 한 단추(`캐릭터 저장`·`책상 저장`).
  - 매점(`shop.html`·`shop.js`): 셔터가 말려 올라가는 짧은 움직임 뒤 진열대(칸 탭 5개, 상품 카드: 도트 그림·이름·가격·할인 꼬리표·`가짐`). 카드를 누르면 확인 창(`_dialog.html` 형식: 내 캐릭터가 입은/책상에 놓은 미리보기, 가격, 남을 코인, `사기`). 사면 위 막대 코인이 줄고 `입어 보기` 단추(꾸미기 화면 해당 탭). 시즌이면 간판에 리스·눈. '준비중..' 쪽지는 지운다. 내 캐릭터가 계단을 내려오는 장면은 그대로.
  - 시즌 장식: `/api/shop`·로비 응답의 `season` 으로 매점·복도에 눈 내림 층(CSS `steps()`, 움직임 줄이기면 멈춤).
- (2026-12-10 3단계)
  - 쉼터(F42): `office.html` 의 `#room-lower` 안, 책상 바닥(`#floor`) 아래에 `#lounge`(바닥 띠, 가구가 바닥 선에 맞춰 서는 flex 줄, 좁은 화면이면 줄바꿈). `lounge.js` 가 보드 응답의 `decor` 로 가구·어항을 데이터 파일 순서로 세우고, `#room` 에 `floor-<id>`·`wall-<id>` 클래스, `#floor` 안 책상 무리 뒤에 러그 요소를 둔다. 쉼터의 가구 자리(가구 id·가운데 x·바닥 y·쓰는 자리)를 재서 돌아다니기·동물에게 넘긴다.
  - 그림(`room-art.js`): 동물(고양이·강아지 털색 4, 햄스터, 금붕어, 순록)과 가구 11(+🎄4)의 픽셀 지도. 동물은 옆모습 기준(왼쪽은 좌우 뒤집기) 자세 — 걷기 2프레임·앉기·식빵·자기 2프레임(숨)·꾹꾹이 2프레임·하품·꼬리 흔들기 2프레임(강아지)·쳇바퀴 2프레임(햄스터)·헤엄 2프레임(금붕어)·코 반짝(순록). 가구 움직임(TV 화면 깜박·트리 불빛·벽난로 불꽃·커피 김)은 2프레임 `steps()`. 그리기는 `character.js` 의 `pixelSvg`(CSSOM) 를 쓴다.
  - 동물(F41, `pets.js`): `createPets({layer, places, lounge, desks, reduced})` — `wander.js` 와 같은 바닥 길(가로 통로·세로 통로, 쉼터 앞 통로를 하나 더함)로 다니고, 동물마다 행동 목록 `[[행동, 무게, 조건]]` 에서 무작위로 고른다(조건: 소파·캣타워·강아지 집·햄스터 케이지가 놓였는지, 일하는 사람이 있는지, 돌아다니는 사람이 있는지, 고양이·강아지가 함께 있는지). 층은 `#pets`(`.people-layer`, `#wander` 바로 아래). 고양이가 책상에 오를 때는 그 책상 상판 위 자리, 소파·캣타워는 쉼터 가구 위 자리. 움직임 줄이기면 각자 집(케이지·강아지 집·소파·쉼터 바닥)에 자는 모습으로 가만히.
  - 사람 모션(F42·F44, `wander.js`): 할 일 고르기에 `use`(가구 쓰기)와 `pet`(동물 쓰다듬기)을 더한다(쓸 가구·동물이 있을 때만, 한 가구는 한 사람, 소파는 둘). 가구마다 `{자리, 자세, 머무는 시간, 다음}` 표: 소파·빈백 `lounging`(앞모습 앉기, 빈백은 낮게), TV 가 있으면 소파에서 TV 쪽으로 고개(`look2` 처럼), 탕비실 뒷모습 서기 + 김 → `sipping`(앞모습, 컵 든 팔 — 책상 마시기 팔 지도를 서기에 씀), 정수기 옆모습 + 컵, 책장 뒷모습 → `reading`(앞모습, 책), 화분 옆모습 + 물뿌리개, 벽난로 뒷모습 + 손 쬐기(팔 2프레임), 동물 옆모습 + 하트 풍선. 새 자세 `lounging`·`sipping`·`reading` 은 `character.js` 의 몸 자세 표(`BODY_POSES`)에 더한다.
  - 교실 꾸미기 창(F40, `decor.js`): 머리줄 `담당자 관리` 옆 `교실 꾸미기` 단추 → `_dialog.html` 형식 창. 칸별(애완동물·가구·바닥과 벽·장식) 목록: 그림·이름·`산 사람 · 날짜`·놓임/넣어 둠, 권한 있으면 `넣어 두기`/`꺼내 놓기`, 털색 견본 단추. 아래에 `매점에서 더 보기`(`/shop?tab=room`).
  - 매점(F40): 진열대 탭 `교실` 을 더한다(여섯 째, 칸 안을 애완동물·가구·바닥과 벽·장식 소제목으로 나눔). 카드에 `n곳에 있음`(내 교실 중). 확인 창에 교실 고르기(내 교실, 이미 있는 교실은 꺼짐 '이미 있어요', 교실이 없으면 '교실에 먼저 참여해요' 로 사기 꺼짐), 털색 견본, 미리보기(동물·가구 그림). 사면 `교실에 가 보기`(`/p/<id>`).
  - 움직임 줄이기: 동물 정지, 가구 움직임 멈춘 한 장, 사람 가구 쓰기 없음. CSP 때문에 자리·크기는 CSSOM 으로만 넣는다(2단계와 같음).
- (2026-12-11 4차 피드백)
  - 눈 대신 장식(F45, `season.js`): 눈 층(`snowLayer`·`.snow`·`.snowflake`·`snow-fall`)을 지우고 `seasonDecor(scene: "hall"|"shop", container, season)` 으로 바꾼다. 장식 그림은 `room-art.js` 처럼 픽셀 지도(`season-art.js`: 전구 줄 2프레임, 양말, 산타 오림, 루돌프 오림, 트리 2프레임, 가랜드). 복도: 창문(`.hall-window`)마다 위·양옆 테두리를 따라 전구 줄, 교실 문(`li.classroom`) 사이 벽마다 양말 하나(문 수만큼 번갈아 색), 한 쪽 복도에 산타·루돌프 오림을 하나씩(문·창문과 겹치지 않는 벽 빈자리, 쪽마다 번갈아). 매점: 가게 오른쪽 바닥에 트리, 차양 아래 가랜드. 장식은 `pointer-events: none`·aria-hidden. 시즌이 아니면 아무것도 넣지 않는다(시즌 정의의 id 로 장식 묶음을 고르므로 다른 시즌은 그림만 더하면 됨).
  - 블라인드(F46, `memo-board.js`·`board.css`): 줄 단추 높이를 메모판의 약 1/3(`height: 33%`, 최소 4.5rem)으로, 손잡이 색은 천 색 토큰(`--paper` 계열, 내려온 상태도 같은 계열의 진한 색). 천은 픽셀 SVG `blind-doodle.svg`(크레파스 낙서: 해·꽃·하트·집·별·구불 선, 테두리가 1~2칸씩 어긋난 거친 선)를 살 무늬 위에 `background` 로 겹친다. 끌기: 손잡이에 Pointer Events — 누른 채 아래로 움직인 거리 `dy` 로 `--drop`(0~1, 순수 함수 `blindDrop(dy, sheetHeight, wasDown)`)을 CSSOM 으로 넣어 천 높이를 바로 따라오게 하고(`transition` 끔), 놓으면 `settleBlind(drop)`(0.5 넘으면 내림) 결과로 `show(down)`. 4px 넘게 움직이지 않았으면 지금처럼 클릭(토글). 내려온 상태에서 끌면 손잡이만 따라 내려왔다 놓을 때 올라감(실제 당김 블라인드처럼).
  - 청소부(F47, `janitor.js` 새 파일): `janitorDue(oldBoard, newBoard)` — 같은 스프린트이고 `trash_emptied_at` 이 null·예전 값에서 더 새 값으로 바뀌었을 때만 true(첫 그리기·스프린트 바꿈은 false). 그리기는 `.people-layer` 에 청소부(`character.js` 의 사람 그리기에 고정 모습: 두건·앞치마 옷 그림을 `NPC_LOOKS.janitor` 로, 옷장 상품 아님)를 올려 `walk.js` 로 나가기 화살표 자리 → 쓰레기통 앞 → (쓰레기통 `.trash-dumping`: 뚜껑 열림·종이 뭉치가 봉투로 1초) → 봉투 멘 자세(`carrying` 을 봉투 그림으로)로 화살표 자리까지 걷고 사라진다. 진행 중에 다시 오면 처음부터 하지 않고 지금 것을 끝까지. 움직임 줄이기면 건너뜀.
  - 보고서(F48, 2026-12-11 사용자 결정: 스프린트에 도장 하나, `report.html`·`report.css`·`report.js`): `함께한 사람` 칸은 얼굴 32px 격자(이름은 title·aria-label), 오른쪽에 `.grade-stamp`(빨간 이중 테두리 원 대신 각진 도트 도장, 글자 `A+` 등 크게, `rotate(-8deg)`, 화면에서 처음 한 번 `stamp` 키프레임 — 커졌다 쿵, 인쇄·움직임 줄이기는 멈춘 모습), 진행 중이면 도장 아래 작은 `중간`.
  - 복합기 메뉴(F49, `office.js`): `#printer` 를 누르면 `#copier-menu`(`role="menu"`, `회의록 스캔`·`스프린트 정리 뽑기` 두 `menuitem`, 복합기 위 말풍선, 화살표키·Esc·바깥 누르기). `회의록 스캔`은 복합기 위 종이가 스캐너 칸으로 빨려 드는 `steps(4)` 뒤 지금 `openMinutes()`, `스프린트 정리 뽑기`는 지금 프린터 동작. 지난 스프린트면 `회의록 스캔` 꺼짐(aria-disabled). 머리줄 `#open-minutes` 는 지운다.
  - `관리`(F50): `office.html` 머리줄 단추와 `manage.html` 제목 글자.
  - 복도(F51): 문(`.classroom-door`) 높이와 `bottom` 을 바닥 선(`--hall-floor`)에 맞춰 고치고, `#hall-page` 요소와 `lobby.js` 의 쪽 번호 쓰기를 지우며, `.stairs-down-arrow` 의 `rotate(-90deg)` 를 뺀다(그림은 원래 왼쪽 화살표).
  - 매점 가게(F52, `shop.html`·`office.css`·`shop-art.js`): `shop-front.svg` 진열장의 색 네모 줄을 상품 픽셀 그림 줄(과자 봉지·음료 병·컵라면·우유갑·사탕 병·삼각김밥, `shop-art.js` 의 `SNACKS` 지도로 그림)로 바꾸고, 가게 앞에 `.shop-counter`(가판대 그림)와 그 뒤 `.shop-keeper`(`NPC_LOOKS.shopkeeper`: 뽀글 머리·두건·앞치마, 2프레임 고개 까딱·가끔 손 흔들기). 사기 성공 때 `.shop-keeper` 에 '고마워요!' 말풍선 2초.
  - 진열대(F53, `shop.html`·`shop.js`·`shop-art.js`·`office.css`): 설명 글 `<p>` 를 지움. 탭 단추는 글자 대신 16×16 픽셀 아이콘(`TAB_ICONS`) + `aria-label`·`title`, 최소 44px. 탭은 `옷·모자·이펙트·자국·책상·애완동물·교실` 일곱. 걸음 자국 카드·확인 창 미리보기: 작은 캐릭터를 카드 안에서 `walk.js` 로 왼→오 걷게 하고 지금 자국 찍기(`stepTo` 의 자국)를 그대로 써서 되풀이(카드가 화면에 보일 때만 — `IntersectionObserver`), 움직임 줄이기면 자국 다섯 개가 찍힌 멈춘 그림. 카드 클래스 `.on-sale`(빨간 픽셀 테두리)·`.seasonal`(초록 테두리 + 금색 안쪽 선), 둘 다면 둘 다 붙어 빨간 바깥·초록 안쪽.
  - 따라다니기(F54, `pet-follow.js` 새 파일): 복도·매점에서 주인 캐릭터 뒤를 따라가는 작은 행렬 — 주인이 걸으면 동물마다 한 칸(약 1.5rem)씩 뒤에서 주인의 지나간 길을 따라 걷고(`walk.js` 의 `walkPath`), 주인이 서면 옆에 자리 잡고 그 동물의 쉬는 자세(앉기·식빵·꼬리 흔들기, 앵무새는 주인 머리 옆), 주인이 계단으로 내려가거나 교실 문으로 들어가면 같이 사라진다. 복도의 다른 사람 동물도 `hall-people.js` 가 그 사람에게 같은 행렬을 붙인다(한 쪽 8마리 상한, 내 동물 먼저 그다음 사람마다 돌아가며 — B21 `round_robin` 과 같은 규칙을 JS 에 작게). 움직임 줄이기면 주인 옆에 앉은 모습으로 순간 이동. 그림은 `room-art.js` 동물 그림을 그대로.
  - 매점에 함께 있기(F56, `shop-people.js` 새 파일, `hall-people.js` 의 신호·들고 나기 코드를 함께 쓰도록 공통 부분 `presence-loop.js` 로 뺀다): 매점 화면은 3초마다 `POST /api/hall/here {place: "shop", browsing}` — `browsing` 은 마지막 진열대 조작(탭·카드·사기 창) 뒤 10초 안이면 true. 장면에 테이블 두 개(`.shop-table`, 의자 둘씩, `shop-art.js` 픽셀 그림)와 자리 표: `front`(가게 앞 서기 자리 여럿)·`seats`(의자 4)·`standby`(테이블 옆 서기). 사람마다 상태를 고른다 — browsing 이면 `front` 로 걸어가 뒷모습 서기 + 고개 갸웃(새 자세 `tilt`, 2프레임), 아니면 빈 의자로 가서 앉기(`lounging` 앉은 자세를 옆모습으로) + 먹기(책상 `eat` 팔 지도), 같은 테이블 두 의자가 다 찼으면 둘이 `chat`(복도 말풍선 점). 의자가 없으면 `standby` 에서 서서 먹기. 내 캐릭터('나')도 내 `browsing` 으로 같은 규칙(누른 곳으로 걷기는 매점에서는 없앰). 들고 나기는 계단(복도와 같은 계단 길). 동물은 `pet-follow.js` 로 주인 옆. 움직임 줄이기면 자리에 바로 놓고 멈춘 모습.
  - 애완동물(F54): 매점 `애완동물` 탭(확인 창에 털색 견본 — 교실 고르기 없음), 꾸미기 `me.html` 에 `애완동물` 탭(내 동물 그림·털색 견본, 저장하면 `PATCH /api/me/pets/<id>`). 교실 꾸미기 창(`decor.js`)에서 동물 칸을 뺀다. `pets.js` 는 `decor` 대신 보드 응답 `pets` 로 동물을 만들고, 동물마다 `ownerId` 를 받아 주인 행동을 더한다: 강아지 `follow-owner`(주인이 돌아다니는 중일 때 무게 큼), 고양이 `owner-desk`(주인이 일하는 중일 때 그 책상), 앵무새 `shoulder`(주인 캐릭터 머리 옆 자리에 앉아 있다가 가끔 날아 한 바퀴). 주인이 없는(내보내진) 동물은 오지 않는다(서버가 참여자 것만 보냄).
  - 장식 더함(F45, 사용자 요청): `season-art.js` 에 눈사람(당근 코·목도리) — 매점 트리 옆, 복도 첫 쪽 계단 옆.
  - 둘째 묶음(F55): 그림을 `look-art.js`(옷·모자·이펙트·자국)·`office.js` 책상 그림 표(모니터·피규어·마실 것·먹을 것·`lamp`)·`room-art.js`(토끼·앵무새·게임기·사물함·지구본·양말 걸이)·`room.css`(러그·바닥재·벽지)에 더한다. 게임기 쓰기는 `wander.js` 의 가구 표에 `{seats: 2, pose: "lounging", 화면 깜박}` 으로, 둘이 함께일 때만 고른다. 불꽃 이펙트는 그 사람의 진행중 일이 3개 넘을 때만 그린다(보드 응답 members 의 `doing_count`).
- (2026-12-12 5차 피드백)
  - 눈사람(F57, `season.js`·`office.css`·`lobby.js`): 시즌이면 복도에 클래스 `.season-christmas` 를 달고 그때 `--hall-start` 를 눈사람 너비만큼 넓힌다. 눈사람은 `.hall-start` 안 오른쪽 끝(계단 오른쪽)에 서고, 계단 칸 밖으로 걸치던 `left: calc(100% + …)` 규칙을 지운다. 문 자리·한 쪽 문 수(`doorsPerPage`)·사람 걷는 범위는 모두 `--hall-start` 를 읽으므로 자동으로 물러난다(시즌 클래스를 단 뒤 한 번 다시 잰다).
  - 매점 창구(F58, `shop.html`·`shop-art.js`·`office.css`·`shop.js`): `.shop-window` 안 층 순서 — 뒤 선반(`#shop-inside`, 2단 작은 상품 줄) → 아주머니(`#shop-keeper`, 창 아랫부분에 서서 가슴 위만 보임) → 매대(`#shop-counter`, 창 너비 전체, `shop-art.js` 의 `COUNTER` 픽셀 지도: 나무 몸통 + 앞으로 기운 진열 칸 셋 + 가격표) → 셔터. 창은 셔터 때문에 넘친 부분을 자르므로 말풍선 `#keeper-bubble` 은 창 밖(가게 층)에서 아주머니 머리 위 자리에 둔다. `#shop-stand`·`#sale-note` 요소와 `shop.js` 의 할인 개수 쓰기를 지운다.
  - 매점 설비(F59): `shop-art.js` 에 `VENDING`(불빛 2프레임)·`RECYCLE_BINS`·`MICROWAVE`(장 포함) 픽셀 지도, `shop.html` 의 `.shop-hall` 에 `.shop-props` 자리 셋(`aria-hidden`). 사람 자리 표(`shop-people.js` 의 front·seats·standby)는 그대로이고 테이블은 설비 앞 바닥. ≤768px 에서 전자레인지 장 숨김, 설비 칸 크기 줄임. 움직임 줄이기면 불빛 멈춤.
  - 진열대(F60): `shop.js` 에 `shelfOrder(items)`(안정 정렬, `season` 있는 것 먼저)를 두고 칸 탭·책상 탭이 쓴다. `shop-room.js` 의 `roomShelf` 는 시즌 상품을 `🎄 시즌` 묶음으로 맨 위에. office.css 의 `.shop-shelf .mode-tab[aria-selected="true"]` 에서 옆·위 테두리 그림자(`box-shadow`)를 없앤다(board.css 의 다른 탭 규칙은 그대로).
  - 책상 물건(F61): office.css `.desk-items` 에 `--item-cell: calc(var(--cell) * 0.6)`, `.desk-item` 너비를 `var(--item-cell) * var(--cells)` 로(김 높이도 함께 줄어듦). 진열대 카드(`.shelf-art`)의 상품 그림 규칙은 그대로.
  - 모니터 위(F62): `desk-view.js` 의 `deskTopNode` 가 모니터를 `.monitor-slot`(relative)으로 감싸고 topper 그림(`drawDeskItem`, `DESK_ITEMS` 표에 함께)을 `bottom: 100%` 로 얹는다. 크기는 `--topper-cell: calc(var(--cell) * 0.45)`, 가로 자리는 모니터 종류 클래스별(`.monitor-two` 는 오른쪽 모니터 가운데, 나머지는 가운데에서 조금 오른쪽). `NO_DESK` 에 `topper: "none"`, `me.js` 의 `DESK_TITLES`·`DESK_ORDER` 에 `topper`(`모니터 위`). 꼬마전구는 2프레임(`steam` 처럼 두 그룹).
  - 셋째 묶음(F63): `look-art.js` 에 옷 10·모자 11·이펙트 14(2~3프레임 그룹)·자국 14 그림, `character.css` 에 새 `.trail-<id>` 모양(CSS 도형 또는 작은 픽셀 그림). 움직임 줄이기 규칙은 지금 이펙트·자국 규칙을 그대로 탄다.
  - 자국 미리보기(F64): `walk.js` 의 `stepTo(node, from, to, speed, trail = {})` — `trail.lifeMs`(기본 지금 600)·`trail.max`(기본 지금 값)를 `leaveTrail`·`dropMark` 에 넘긴다. `shop-art.js` 의 `walkAcross` 는 `{lifeMs: 한 번 건너는 시간, max: 24}` 를 넘긴다. `character.css` 의 `.trail-stage .trail-mark` 는 카드 글자 크기를 따르는 `em` 크기(발 너비쯤)이고 사라지는 시간은 CSS 변수 `--trail-life` 로 같게 맞춘다. 잔상은 지금처럼 그림 너비.
  - 갸웃(F65): office.css `@keyframes head-tilt` 을 `0–35% translateX(-1px)` → `35–50% 0` → `50–85% translate(1px, 1px)` → `85–100% 0` 으로(SVG 안이라 1px = 그림 칸 하나, 위로는 올리지 않음).
- (2026-12-13 6차 피드백) 서버(B8·B20·B9)는 바뀌지 않는다 — 화면(B10)만.
  - 책상 물건 실제 크기(F66, `look-art.js`·`character.js`·`office.css`): `look-art.js` 에 `DESK_ITEM_HEIGHT`(물건 id → 모니터 칸 단위 높이, 미정 50 의 표)를 둔다. `drawDeskItem` 은 그림 줄 수로 나눈 비율을 SVG 에 CSS 변수 `--item-scale`(CSSOM `style.setProperty`, CSP 그대로)로 단다. `office.css` 는 책상 안의 물건(`.desk-items .desk-item`, `.monitor-slot .desk-topper`) 너비를 `var(--cell) * var(--item-scale) * var(--cells)` 로 — 일괄 `--item-cell`(F61)·`--topper-cell`(F62)을 지운다. 표에 없는 id 는 예전 60% 비율. 물건 사이 간격은 고정 `calc(var(--cell) * 0.5)`. 진열대 카드(`.shelf-art`)·꾸미기 고르기 칸(`.choice-grid`)의 그림 규칙은 그대로(그쪽이 더 구체적인 선택자). 모니터 위 장식의 자리 규칙(오른쪽 귀퉁이)은 그대로이고 크기만 표를 따른다.
  - 피규어·인형(F67, `look-art.js`): `DESK_ITEMS` 의 `figure_cat`·`figure_duck`·`topper_cat` 지도를 다시 그린다(가로 8~10칸). 피규어 둘은 맨 아래 두 줄이 받침대(`K` 밝은 회색 윗면 + `D` 어두운 옆면), 몸에 밝은 면 한 줄. 새 색이 필요하면 `ART_COLORS` 에 글자를 더한다(지금 글자와 겹치지 않게).
  - 사기 창(F68, `shop.js`): `fillBuy` 의 `#buy-left` 를 막힘 안내가 없으면 `내 코인 ${coins}` 로, 모자라면 `#buy-ok` 의 글을 `코인이 모자라요`(아니면 `사기`)로 바꾸고 disabled. 산 뒤(`buy()`)의 '○코인에 샀어요!' 는 그대로.
  - 내 정보 한 장(F69, `account.html`·`account.js`·`base.css`·`office.html`): 카드 하나에 `<dl class="account-rows">` — 줄마다 `dt`(이름표)·`dd`(값)·연필 단추(`button.edit-pencil`, 안에 8×8 도트 연필 `<svg>`, `aria-label="이름 고치기"` 등, `aria-expanded`). 연필을 누르면 그 줄 아래 숨겨 둔 `<form>`(지금 쓰는 name·password·email 폼과 입력 id 그대로)이 열리고 값 줄은 숨는다. 다른 줄을 열면 열린 줄은 닫히고 입력은 비운다. `취소`·Esc 로 닫는다. 저장하면 지금 API(`PUT /api/me/name`·`/password`·`/email`) 그대로 부르고, 값 줄을 새 값으로 바꾼 뒤 닫는다. 오류는 그 폼 안 `.error-text`. AI 키 카드(`#ai-key`)와 `account.js` 의 키 함수들을 지운다(서버 API 는 남김, 미정 51). `office.html` 의 `#organize-key-hint`·`#minutes-key-hint` 는 링크 없이 'AI 정리를 쓸 수 없어 한 줄을 할 일 하나로 나눠요' 같은 글로.
- (2026-12-13 6차 추가)
  - 모니터 위 장식 자리(F70, `desk-view.js`·`character.js`·`look-art.js`·`office.css`): `desk-view.js` 에 `TOPPER_PLACES = {topper_notes: "side", topper_lights: "span"}`(나머지 `corner`). `monitorSlot` 이 장식에 `topper-<자리>` 클래스를 단다. `side` 는 모니터 위쪽 한 칸 아래에서 오른쪽 테두리에 반쯤 걸치게(`top`·`right` 음수, `bottom` 없음), 2대면 오른쪽 모니터의 오른쪽 끝. `span` 은 `left: 0` 부터 모니터 너비 전체, 맨 윗줄(전선)이 모니터 윗변 테두리와 겹치게. 꼬마전구 그림은 `look-art.js` 의 4칸 무늬 `SPAN_ITEMS.topper_lights`(전선이 전구 사이에서 늘어지는 3줄)와 두 깜박 프레임 무늬를 `drawDeskItem(itemId, { span })` 이 `span` 칸까지 되풀이해 그린다 — `span` 은 `desk-view.js` 가 `MONITORS[종류].rows[0].length` 로 넘기고, 진열대·고르기 칸·사기 창처럼 모니터가 없으면 12칸. 포스트잇은 노랑·분홍 두 장 지도로 다시 그린다. 높이 표(미정 50)의 포스트잇 3·꼬마전구 3(= 줄 수라 모니터와 같은 칸 크기).
  - 내 교실 물건(F71, `me.html`·`me.js`·`room-view.js`·`decor.js`·`office.js`·`shop-room.js`): `me.html` 탭 다섯째 `교실`(`#tab-room`·`#panel-room`), 이 탭에서는 미리보기·저장 단추를 숨긴다(애완동물 탭처럼). `me.js` 는 탭을 처음 열 때 `GET /api/me/room-items` 를 받아 교실마다 `<section>`(교실 이름 + `교실 꾸미기에서 모두 보기` 링크 `/p/<id>?decor=1`)과 물건 줄을 그린다. 물건 한 줄(그림·이름·산 사람·날짜·놓임/넣어 둠·단추)은 `decor.js` 의 줄 그리기와 넣어 두기 요청을 `room-view.js` 의 `decorRow(item, onToggle)`·`toggleRoomItem(projectId, item)` 로 옮겨 둘이 함께 쓴다. `decor.js` 는 주소에 `decor=1` 이 있으면 보드를 받은 뒤 꾸미기 창을 연다. 매점 교실 상품을 산 뒤 보이는 링크(`#buy-visit`)는 지금처럼 그 교실로 간다.
  - 걸음 자국 흩날리기(F72, `walk.js`·`look-art.js`·`character.js`·`character.css`·`shop-art.js`):
    - `look-art.js` `TRAILS` 에 21종 모두 `{ motion, a, b? }` — `motion` 은 `puff`·`rise`·`fall`·`streak` 중 하나, 그림은 3~6칸의 2~3색 픽셀 지도(테두리·밝은 점). 예전 CSS 도형 자국 7개(`footprints`·`dust`·`rainbow`·`snow_steps`·`petals`·`shooting_star`, 잔상 제외)도 픽셀 지도로 옮기고 character.css 의 `.trail-<id>` 도형 규칙은 지운다. 필요한 색은 `ART_COLORS` 에 더한다.
    - `walk.js` `leaveTrail` 이 걷는 방향 단위 벡터(from→to)를 구해 `dropMark` 에 넘긴다. 자국 자리 = 지금 발 자리 − 방향 × `BEHIND`(0.6rem) + 옆으로 흔들림(±0.2rem, 무작위), 위로 0.2rem. 자국마다 CSSOM 으로 `--drift-x`·`--drift-y`(뒤쪽 = −방향 × `DRIFT` 1.2rem, 옆 흔들림 ±0.4rem) 와 `--turn`(−30~30deg)을 넣는다. 클래스는 `trail-mark trail-<id> trail-<motion>`, 둘에 하나는 `trail-small`(0.75배). 상수: 찍는 간격 0.15초·수명 0.7초·최대 10(미정 55).
    - `character.css`: `.trail-mark` 는 `trail-fly` 애니메이션(`steps(6)`) — 0% 제자리·크기 1·불투명 → 100% `translate(var(--drift-x), var(--drift-y))`·크기 0.3·투명. 움직임별로 덧붙임: `puff` 는 처음에 1.4배로 부풀었다 작아짐, `rise` 는 위로 0.8rem 더, `fall` 은 아래로 0.5rem·`--turn` 만큼 회전, `streak` 는 흩날림을 반으로 줄이고 가로로 1.5배 늘어진 채 옅어짐. 그림 한 칸 = 캐릭터 한 칸(3rem ÷ 16 = 0.1875em, `--trail-cell`). 매점 미리보기(F64)는 지금처럼 `--trail-life`·글자 크기를 따른다. 견본(`trailSample`)은 움직임 없이 크기만 다른 셋.
    - 데이터 파일(B20): `footprints` 이름 `흙먼지`, `snow_steps` 이름 `눈가루`, `puddles` 이름 `물방울`(미정 53). id·값·시즌 그대로.
  - 잔상 다시(F73, `walk.js`·`character.css`): 잔상은 0.15초마다가 아니라 0.1초마다·최대 2·수명 0.3초. 자리는 발 자리 − 방향 × 0.5 몸 너비(뒤쪽, 같은 발 높이). `.trail-afterimage svg :is(rect, path)` 의 `fill` 을 CSS 로 `--afterimage`(옅은 보라 `#c7b0f5`) 하나로 덮어 실루엣으로, 투명도 0.4 → 0, 크기 0.9 → 0.7. 견본은 지금처럼 하늘색 사람 그림자를 보라로.
  - 잔상 제 색으로(F76, 7차 추가, `walk.js`·`character.css`): F73 의 실루엣 칠하기(`fill` 덮어쓰기)를 지우고 베낀 캐릭터를 제 색 그대로 쓴다. `GHOST = {everyMs: 110, lifeMs: 440, max: 4}`, 자리는 뒤로 미루지 않고 지나간 발 자리 그대로(`GHOST_BEHIND` 없앰). `ghost-fade`: 투명도 0.55 → 0, 걷는 반대쪽으로 몸 너비의 45% 밀려남, 크기는 그대로. 밀리는 방향은 위·아래·비스듬히 걸을 때도 뒤가 되게(7차 추가 재승인) `placeGhost` 가 걷는 방향(`dir`)과 원본 너비로 `--ghost-x`·`--ghost-y`(px, = −dir × 너비 × `GHOST_SLIDE` 0.45)를 CSSOM 으로 넣고, 키프레임은 `translate(var(--ghost-x), var(--ghost-y))` 로 간다. 왼쪽으로 걸으면 `ghost-left` 의 개별 `scale: -1 1` 이 밀림까지 뒤집으므로 그때만 가로 값의 부호를 한 번 더 바꿔 넣는다(화면에서는 뒤쪽). 견본(옷장·매점 카드)은 그림이 없으므로 지금처럼 사람 모양 상자 셋이되, 보라 한 색 대신 옅은 분홍(`--rug-pink`)으로 앞에서 뒤로 갈수록 옅게(투명도 0.7·0.45·0.25).
  - 매점 자국 미리보기 빨리(F75, 7차 추가, `shop-art.js`): `walkAcross` 가 `stepTo(..., PREVIEW_SPEED_REM)` 를 자국 선택값 없이 불러 교실·복도와 같은 수명 0.7초·최대 10 을 쓴다(F64 의 `lifeMs`·`max` 계산을 지운다). 움직임 줄이기의 멈춘 견본(`trailSample(kind, STILL_MARKS)`)은 그대로.
  - 걸음 자국 간격 고르게(F77, 7차 추가 2, `walk.js`): `leaveTrail` 의 자국 타이머 간격을 고정 0.15초(`TRAIL_EVERY_MS`) 대신 걸은 거리로 정한다 — `trailEveryMs(speedPxPerMs) = clamp(TRAIL_GAP_REM(0.8) × remPx() ÷ 빠르기, TRAIL_MIN_MS 150, TRAIL_MAX_MS 400)`, 빠르기 = 이 구간 길이 ÷ `duration`. `TRAIL_EVERY_MS` 는 지운다. 잔상은 `GHOST.everyMs`(0.11초) 그대로, 수명 0.7초·최대 10 그대로. 시험 화면(스크래치 ui_gap9.py)에서 0.8·1.1·1.4rem 을 비교: 1.1 이상은 교실 걸음에서 자국이 하나뿐이고 느린 걸음에서는 안 보여, 0.8rem + 0.4초 상한을 고름. **재승인(짧은 구간 이어 세기)**: stepTo 마다 타이머를 새로 시작하면 구간이 간격보다 짧을 때 자국이 0개, 꺾이는 곳에서 사이가 벌어지므로, 간격 타이머 대신 `TRAIL_TICK_MS`(50ms)마다 지금 발 자리를 보고 사람(node)마다 `trailWalked`(WeakMap: `{ walked: 지난 자국 뒤 걸은 px, lastAt: 지난 자국 시각 }`)를 구간 너머로 이어 간다. 틱마다 걸은 거리를 더하고, 지난 자국 뒤 `TRAIL_MIN_MS` 이상 지났고 (걸은 거리 ≥ 0.8rem 이거나 `TRAIL_MAX_MS` 이상 지났으면) 자국을 찍고 걸은 거리를 0 으로. `trailEveryMs` 는 지운다. 잔상은 지금처럼 `GHOST.everyMs` 타이머.
- (2026-12-13 8차 1단계) 그림 퀄리티·모니터 장식 자리·책상 옆 가구·크리스마스 상품. 교실 가구 배치·충돌·상호작용은 2단계(다음 설계).
  - 옷 다리까지(F78, `look-art.js`·`character.js`):
    - 옷 한 벌 = `OUTFITS[id] = { rule, over? }`. `rule(x, y, view)` 은 지금처럼 글자나 null 을 돌려주되 **옷 칸(C)과 다리 칸(P) 모두**에 쓴다(`dressGrid` 가 P 칸에도 규칙을 부른다). null 이면 그 칸 그대로(다리면 지금 바지). 다리 규칙이 없는 옷은 `legs: "keep"` 으로 표시해 일부러 그대로임을 드러낸다.
    - `over = { front, side, back }` 은 `layer(y, rows)` 하나씩(16칸 너비, 몸 좌표) — 몸 밖으로 나오는 천(후드·코트 자락·치마 폭·멜빵·넥타이·꼬리·등 가시)을 몸 다음, 머리 앞에 칠한다. 머리 위로 올라가는 것(잠옷 후드 귀·뿔)은 `overHead = { front, side, back }` 로 머리 다음·모자 앞에 칠한다(모자를 쓰면 모자가 덮는다).
    - 걷기 프레임(LEGS_A/B·LEGS_SIDE_A/B)과 앉기·일하기 자세는 규칙이 칸 좌표(y ≥ 19 다리, 앉기는 그 자세의 P 칸)를 보고 칠하므로 따로 그리지 않는다. 덧그림이 다리 위로 오는 옷(가운·치마·우비)은 걷기에서도 같은 자락을 덮어 다리가 아래로만 보인다.
    - 옷마다의 표시는 FEATURES 미정 56. 바꾸기 전·후 화면을 나란히 찍어 고른다.
  - 명암·색(F79, `character.js`·`look-art.js`·`me.html`·`me.js`·`base.css`): `palette` 에 고른 옷 색의 밝은 면(+0.6)·진한 선(−0.5) 두 단계를 더한다(글자는 `FIXED_COLORS`·`ART_COLORS`·지금 palette 와 겹치지 않는 대문자, 구현 때 정해 PROGRESS 에 적음). 단색 옷(후드티·줄무늬 니트·체크 셔츠·체육복·멜빵바지)의 규칙은 고정색 대신 이 네 단계(밝은 면·C·V·진한 선)만 쓴다. 노란 우비는 고른 색과 상관없이 고정 노랑 네 단계(밝은 노랑 `Y`·노랑 `g`·그림자 주황 `y`·진한 겨자 — 겨자는 `FIXED_COLORS` 에 비어 있는 글자 하나를 더함, 2026-12-13 사용자 결정). 내 캐릭터 화면 옷 색 입력(`#color-outfit`) 옆에 견본 단추 12개(`.color-swatches`, 단추마다 44px·`aria-label="옷 색 ○○"`, 누르면 입력 값을 바꾸고 미리보기 갱신). 서버·저장 형식(colors.outfit hex)은 그대로.
  - 모자(F80, `look-art.js`): `HATS_EXTRA` 의 10종을 머리 위 3~6줄로 다시 그리고 front·side·back 을 모두 둔다(뒤에서 보면 뒤통수 쪽 모양). 밝은 면·그림자 글자를 쓴다. 다른 모자는 그대로.
  - 이펙트(F81, `look-art.js`·`character.css`): 7종을 다시 그린다 — 반짝 전구(몸을 감는 줄 + 전구가 번갈아 켜짐, `worn` 유지), 번개(지그재그 둘 `twinkle`), 낙엽(잎맥 있는 5×5 잎 셋 `fall`), 반딧불(노란 점 + 둘레 빛 번짐 1칸 `float`), 도는 별(5×5 별 둘 `orbit`), 코인 비(옆에서 본 동전·반짝임 `fall`), 오라(몸 둘레 테두리가 두 프레임으로 일렁, `worn`). **불꽃**은 `worn` 에서 `bob` 으로 바꾸고 입자 자리를 몸 칸에서 2칸 이상(왼쪽 −5·오른쪽 17 근처)으로, `busyOnly` 그대로. 7차 시험(입자 2칸 규칙)이 불꽃에도 걸린다.
  - 자국(F82, `look-art.js`): `TRAILS` 의 `coin_trail`·`lightning`·`candy_cane` 그림을 다시(움직임 값은 그대로).
  - 책상 물건(F83, `look-art.js`): `DESK_ITEMS` 의 `snack_bag`·`bubble_tea`·`cup_noodle` 지도를 다시, 높이 표(미정 50)는 그대로.
  - 모니터 위 장식(F84, `desk-view.js`·`office.css`): `TOPPER_PLACES` 에 모든 장식을 적는다 — `topper_notes: "side"`, `topper_lights: "span"`, `topper_santa: "cap"`, 나머지(인형·선인장·리스) `"sit"`. `sit`: 바닥이 덮개 윗변(top 0)에 닿고 오른쪽 끝이 `lid-end − 1` 칸(덮개 안쪽), 모니터 2대면 오른쪽 모니터 덮개 기준. `cap`: 덮개 오른쪽 위 모서리에 씌우듯 한 칸 겹침. 예전 `corner`(모서리 밖 −1.5칸)는 지운다.
  - 책상 옆 가구(F85, `desk-view.js`·`look-art.js`·`office.css`·`shop.js`): `DESK_SIDES` 와 따로 `side` 를 책상 오른쪽 바깥 바닥에 놓는다(`.desk-side`, 책상 그림 오른쪽 끝에 붙고 바닥선 맞춤, 높이는 높이 표). 그림 4종을 `DESK_ITEMS` 에, 높이를 `DESK_ITEM_HEIGHT` 에. 매점 책상 칸·꾸미기 미리보기·사기 창은 지금 책상 그리기를 그대로 써서 함께 보인다. 교실에서 옆 책상과 겹치지 않게 책상 칸 너비 안에서 그린다(390 에서 확인).
  - 크리스마스 상품(F86, `look-art.js`·`room-art.js`): 미정 57 의 12개 그림. 옷은 F78 방식, 이펙트·자국은 7차 방식(움직임 값), 가구는 지금 `FURNITURE` 형식(앉는 자리는 2단계에서).
  - 주변 이펙트 다시(F74, `look-art.js`·`character.js`·`character.css`):
    - `EFFECTS` 항목에 `motion` — `float`·`fall`·`twinkle`·`bob`·`orbit`·`worn`(불꽃·오라·반짝 전구: 몸에 붙는 것, 지금처럼 두 프레임만). `a`·`b` 두 자리 목록 대신 입자 자리 목록 `at: [[x, y], ...]`(캐릭터 칸, 몸 밖은 음수·16 이상). 입자 자리는 몸 칸(가로 1~14, 세로 0~21)에서 **2칸 이상** 떨어진 곳에 둔다(`worn` 제외).
    - `character.js` `effectParts`: 입자마다 바깥 `<g transform="translate(x y)">` 안에 움직이는 `<g class="fx-particle fx-<motion> fx-delay-<n>">`(n = 입자 순번 0~3)를 둔다 — 바깥 g 가 자리, 안쪽 g 가 CSS `transform` 애니메이션이라 서로 덮지 않는다. `spriteB` 가 있으면 안쪽에 두 프레임 그룹(지금 `fx-frame-a`·`b` 깜박임 규칙 그대로). `worn` 은 지금처럼 프레임 a·b 그룹.
    - `character.css`: `fx-float` 2.4초(아래 → 위로 4칸, 끝에서 투명), `fx-fall` 3초(위 → 아래로 5칸, 좌우 1칸 흔들림), `fx-twinkle` 1.2초(크기 0 → 1 → 0, `transform-box: fill-box; transform-origin: center`), `fx-bob` 1.6초(위아래 1칸), `fx-orbit` 4초(몸 둘레 네 자리를 차례로), 모두 `steps()` 로 도트답게. `fx-delay-0..3` 은 주기의 1/4 씩 늦게 시작. 움직임 줄이기면 애니메이션 없이 첫 모습.
    - 그림: 입자 그림을 2~3색으로 다시(반짝이 4갈래 별 + 흰 가운데, 하트 테두리 + 밝은 점, 눈송이 6갈래, 비눗방울 테두리 + 반사광, 나비 날개 두 색, 낙엽·벚꽃 다섯 잎, 동전 테두리 + 반짝, 먹구름 아래로 떨어지는 빗방울 등).
    - 반짝 전구: 몸통에 사선으로 두 번 감긴 줄 — 앞모습은 왼쪽 어깨 → 오른쪽 옆구리, 그 아래 한 줄 더(같은 기울기), 줄 칸은 몸 테두리 안에서만 칠한다. 전구는 줄 위 3칸마다, 색 넷(빨강·노랑·하늘·초록)이 두 프레임에 번갈아 켜진다. 뒷모습·옆모습·앉은 자세도 같은 줄(앉으면 보이는 윗부분만).
    - 음표: `workingOnly` 를 지우고(미정 54), 그림 셋(8분음표·잇단음표·8분음표, 분홍·하늘·민트) — `float` 으로 머리 양옆 바깥(가로 −3·17)에서 시차를 두고 떠오른다.
    - 이펙트가 몸 밖으로 나가므로 `svg.char` 의 `overflow: visible` 은 그대로, 매점 카드·꾸미기 미리보기 칸이 잘리지 않는지 화면으로 확인하고 잘리면 그 칸의 안쪽 여백을 늘린다.
  - (F66 구현 때 정한 것, 리뷰 권고로 적음) 책상 물건 자리 — 스탠드가 모니터만큼 커져 먹을 것 칸을 왼쪽에서 오른쪽 묶음으로(`DESK_SIDES = {left: [lamp, deco], right: [food, drink, figure]}`). 진열대 카드 `.shelf-art :is(.monitor, .desk-item)` 는 쓰이지 않던 너비 규칙 대신 `max-height: 3.6em`(세로로 긴 그림이 이름을 덮지 않게).
- (2026-12-13 8차 2단계) 쉼터 바닥에 가구 끌어서 놓기·가구를 통과하지 않기·상호작용·가구 10종·바닥과 벽 칸 나누기.
  - 쉼터 바닥(F87, `lounge.js`·`room.css`·`office.html`): `#lounge` 를 flex 줄 대신 **칸 바닥**으로 — 넓은 화면은 `width: 64rem; height: 12rem` 가운데 정렬(바깥은 지금 바닥 무늬), 가구마다 `.lounge-piece` 를 `left: x rem`, `bottom: (12 − y − d) rem` 으로 놓고(그림 바닥선 = 차지한 칸의 아랫줄), 앞(아래)에 있는 가구가 위에 그려지게 `z-index = y + d`. 쉼터의 그릴 너비가 64rem 보다 좁으면 **접은 모습**: 열 수 = `floor(너비 / 1rem)`, 가구를 저장된 자리 순서(y, x)로 `packLayout(pieces, cols)`(왼쪽·위부터 첫 빈자리, 한 칸 띄움, 줄이 모자라면 아래로 늘림)에 다시 놓는다. 가구가 없으면 지금처럼 숨김.
  - 칸 계산 모듈(`lounge-grid.js` 새 파일, 순수 함수만): `blockedCells(pieces, cols, rows)` → 막힌 칸 집합, `packLayout(pieces, cols)`, `findPath(blocked, cols, rows, from, to)` → 칸 목록(4방향 A*, 같은 거리면 꺾임이 적은 쪽), `corners(path)` → 꺾이는 칸만, `nearestFree(blocked, cell)`, `useSpots(piece, art, blocked)` → 앉는 자리·앞·옆 칸(막혔으면 빼고). 칸 ↔ 층 좌표(px) 바꾸기는 `lounge.js` 의 `measure()` 가 칸 크기(1rem px)와 쉼터 왼쪽 위 자리로.
  - 옮기기 모드(F87, `decor.js`·`lounge-edit.js` 새 파일·`office.html`·`room.css`): 꾸미기 창의 가구 묶음 위에 `가구 옮기기` 단추(교실 참여자에게만, 접은 모습이면 `disabled` + '넓은 화면에서 옮길 수 있어요'). 누르면 창을 닫고 `#room` 에 `.lounge-editing` — 쉼터에 1rem 칸 선(`background` 격자), 쉼터 위에 띠 `#lounge-edit-bar`(안내 글 + `저장`·`취소`, 단추 44px), 사람·동물 층의 쉼터 안 사람은 숨기고(`wander`·`pets` 의 `pause()`), 보드 폴링은 계속하되 옮기는 동안 쉼터는 다시 그리지 않는다. 가구는 `button` 처럼 고를 수 있게(`tabindex=0`, `aria-label="<이름> 옮기기, 가로 x 세로 y"`). 포인터: `pointerdown` → `setPointerCapture` → 움직이는 동안 칸에 맞춰 옮김 → 놓으면 그 자리, 겹치거나 밖이면 `.lounge-bad`(빨간 픽셀 테두리)로 보이고 놓으면 처음 자리로. 키보드: 고른 가구를 화살표로 한 칸씩(막히면 그대로), `Escape` 는 취소. `저장` → PUT `/room/layout`(옮긴 것만) → 응답 `decor` 로 다시 그리고 모드 끝, 409 면 오류 알림 후 보드를 다시 받아 모드를 다시 연다, 400 은 오류 칸에. `취소` 는 처음 자리로. 움직임 줄이기와 상관없이 같은 동작.
  - 통과하지 않기(F88, `wander.js`·`pets.js`·`lounge.js`): 쉼터 줄·틈(`levels`·`gates`)과 `routeAll` 의 쉼터 부분을 지우고, `places().lounge` 를 `{ cols, rows, cell, origin, blocked, entries, pieces }` 로 — `entries` 는 맨 윗줄의 빈 칸들. 책상 바닥 ↔ 쉼터: `routeBetween` 으로 맨 뒤 통로의 입구 칸 위까지 → 입구 칸 → `findPath` → `corners` 로 꺾이는 곳만 이어 걷는다(가로·세로 걸음이라 지금 걷기 모습 그대로). 쉼터 안 → 안도 `findPath`. 길이 없으면(null) 그 자리·가구는 고르지 않는다. 동물도 같은 `routeAll` 을 쓰므로 함께 바뀐다(고양이 올라가는 자리 `perches` 는 가구 칸 위라 길의 끝만 가구 칸으로 허락). 저장 뒤 다시 잴 때 막힌 칸에 있는 사람·동물은 `nearestFree` 로 순간 이동.
  - 상호작용(F89, `wander.js`·`room-art.js`·`room.css`): `USES` 에 미정 60 의 가구를 더하고 `CHOICES` 의 `use` 3 → 5. 새 필드 — `face: true`(둘이 마주 봄: 탁구대·둥근 테이블, `together` 처럼 둘째 사람을 기다림), `chat: true`(둘 다 앉으면 말풍선 점), `inPlace: "walking-side"`(러닝머신: 자리에서 걷는 자세), `then` 은 지금처럼(자판기 → sipping, 냉장고 → eating). 쓰는 중 움직임은 지금 TV·김처럼 가구 노드 `.in-use` + 그림의 `anim` 두 프레임(사물함 문·지구본·선물 흔들림·피아노 음표·탁구공·오락기 화면·러닝머신 벨트). 안락의자는 `TV_WITH` 를 소파와 함께 본다(`["sofa", "armchair"]`). 고양이 `perches` 를 안락의자에.
  - 가구 10종(F90, `room-art.js`·`shop_items.json`): 미정 59 의 그림을 지금 `FURNITURE` 형식(`rows`·`seats`·`perches`·`anim`)으로, 4픽셀 칸에 맞춘 너비. 데이터 파일 가구마다(예전 20종 포함) `size: [w, d]`(미정 61).
  - 바닥과 벽(F91, `room-view.js`): `ROOM_SECTIONS = [["furniture", "가구"], ["floor", "바닥"], ["wall", "벽"], ["deco", "장식"]]`, `roomSection` 은 floor·rug → `floor`, wall → `wall`. 꾸미기 창(`decor.js`)과 매점 교실 칸(`shop-room.js`)이 이 표를 그대로 쓴다.
- (2026-12-13 8차 3단계, F92) 가구 옆모습으로 돌리기.
  - 그림(`room-art.js`): 미정 62 의 4종에 `side: { rows, seats?, perches?, anim? }` — 옆모습 너비 = 앞모습 깊이 × 4픽셀(소파 12·안락의자·TV·피아노 8), 세로는 바닥 칸(앞모습 너비 × 4) + 높이. `seats`·`perches` 는 옆모습에서는 `[x, y]` 그림 점(자리가 위아래로 늘어서므로). `왼쪽 보기` 는 같은 그림을 뒤집는다 — `drawFurniture(id, { facing })` 가 옆이면 `side.rows` 로 그리고, 노드에 `facing-left` 클래스면 CSS `transform: scaleX(-1)`(CSSOM·인라인 없음, 픽셀 그대로).
  - 쉼터(`lounge.js`): 보드 decor 의 `facing`·돌린 `w`·`d` 로 놓는다(그 밖은 그대로). 자리를 재는 `useSpots(piece, art, ok)` 가 옆모습이면 `side` 의 점을 쓰고, 왼쪽 보기는 x 를 거울로(그림 너비 − 1 − x). 앉는 사람이 내려서는 칸은 보는 쪽 옆 칸(같은 줄), 막혔으면 그 자리는 뺀다.
  - 쓰기(`wander.js`): `USES` 의 소파·안락의자·피아노에 옆모습일 때의 값 `sideways: { pose: "sitting-side", seats? }` — 보는 방향(`facing`)으로 `left` 를 정한다(소파·안락의자는 보는 쪽, 피아노는 건반 쪽을 봄). TV 는 그대로(쓰는 사람 없음, 소파·안락의자에 앉으면 켜짐). 고양이(`pets.js`)는 옆모습 `perches` 로 올라간다.
  - 옮기기 모드(`lounge-edit.js`·`office.html`): 띠에 `돌리기` 단추(`#lounge-edit-turn`, 44px, 고른 가구가 돌릴 수 있을 때만 켜짐, `aria-label="<이름> 돌리기"`)와 `R` 키. 앞 → 오른쪽 → 왼쪽 → 앞. 그 자리(왼쪽 위 칸 그대로)에서 돌린 크기가 `fits` 하지 않으면 돌리지 않고 띠 오류 칸에 '여기서는 돌릴 수 없어요. 빈 곳으로 옮긴 뒤 돌려 주세요.'. 돌릴 때는 그 노드의 그림만 바꿔 그린다(`drawFurniture` 다시). 저장은 자리나 방향이 바뀐 것만 `{item_id, x, y, facing}`. 가구 `aria-label` 에 방향을 더한다('소파 옮기기, 오른쪽 보기, 가로 3 세로 2').
- (2026-12-22 10차) F100~F104.
  - 진열대 쪽(F100, `shop.js`·`shop.html`·`shop.css`): 순수 함수 `shelfPage(items, page, size) -> {items, page, pages}`(page 를 0..pages-1 로 자르고 그 쪽 상품만), `shop.page` 상태, 탭을 바꾸면 0. 쪽 크기는 `matchMedia("(max-width: 768px)")` 로 28(7×4) 또는 16(4×4), 화면 너비가 바뀌면 지금 쪽의 첫 상품이 든 쪽으로 다시 그린다. `#shelf-grid` 는 `grid-template-columns: repeat(var(--shelf-cols), 1fr)`·`grid-template-rows: repeat(4, auto)` 에 빈칸 자리 `.shelf-slot.empty`(보이지 않는 카드 크기 상자)로 28칸을 채워 높이를 고정. 양옆 `#shelf-prev`·`#shelf-next`(◀▶ 도트 아이콘 단추, 44px, `aria-label` '이전 진열대'·'다음 진열대', 끝에서 `disabled`), 아래 `#shelf-page`(`aria-live=polite`, '2 / 3'). 한 쪽이면 셋 다 `hidden`. `교실` 탭은 `roomShelf` 의 소제목을 없애고 `roomOrder(items)`(시즌 → 가구 → 바닥 → 벽 → 러그)로 줄 세워 같은 쪽 나누기.
  - (고침, 구현 중 발견) 순수 함수 `shelfPage`·`roomOrder` 는 DOM 없이 node 로 불러 시험하려고 `shop.js` 대신 `shop-room.js`(이미 `splitSeason` 이 있는 순수 쪽)에 둔다. `doneWeeks` 는 마지막 주차를 알려고 `doneWeeks(done, startDate, endDate)` 로 종료일도 받는다. 매점 리스(`#shop-wreath`)는 지금 '시즌이 있으면' 걸려 1월(신년만)에도 크리스마스 리스가 보이므로 `season.id === "christmas"` 일 때만.
  - 시즌 아이콘(F102, `shop.js`): `SEASON_ICONS = {christmas: "🎄", newyear: "🧧"}`, 모르는 시즌은 ✨. 카드·사기 창의 시즌 꼬리표가 이것을 쓴다.
  - 완료 칸 주차(F101, `board.js`): 순수 함수 `doneWeeks(done, startDate) -> [{week, from, to, tasks}]` — 완료 시각(`completed_at`)을 이 화면 날짜로 바꿔 `week = floor((날짜 - 시작일) / 7) + 1`, 1 미만·시각 없음은 1, 마지막 주차(종료일이 든 주) 뒤는 마지막 주차. 주차 큰 것부터, 줄 안 순서는 받은 순서. `renderColumns` 의 완료 칸이 주차마다 `lane({drop: "done"}, label, tasks)` — 진행중 칸의 사람 줄과 같은 `lane` 과 선, 머리 `3주차 · 12-25~12-31`(`lane-label`). 칸 머리의 개수는 전체 완료 수 그대로. 스프린트 정보(`start_date`·`end_date`)는 보드 응답에 이미 있다.
  - 그림(F102·F103): 옷 `outfit-art.js`, 모자·이펙트·자국·책상 물건(마실 것·먹을 것·스탠드·피규어·모니터 위·장식·책상 옆) `look-art.js`(책상 물건 높이 표 F66 에도 더함), 책상 색 `office.css`, 벽지·바닥 `room-view.js`·`office.css`, 교실 가구 `room-art.js`(크기는 데이터 `size` 와 맞춤 — 지금 시험), 애완동물 `pets.js`·`room-art.js`·`look-art.js`(지금 동물과 같은 틀: 서기·걷기 2프레임·앉기, 털색 없음). 이펙트·자국 움직임은 2~3프레임, 움직임 줄이기면 멈춤(지금 규칙).
  - 요청 방식 (9차 고침 5, `api.js`): `api()` 는 `PATCH`·`PUT`·`DELETE` 를 `POST` 로 보내고 원래 방식을 `X-HTTP-Method-Override` 헤더에 적는다(B9 `MethodOverride` 가 되돌림). 부르는 쪽 코드(`method: "PATCH"` 등)는 그대로.
  - 오류 문구 (9차 고침 4, `api.js`): 응답에 우리 JSON `error` 가 없으면(Cloudflare 오류 페이지 등) '서버에 닿지 못했어요 (HTTP <코드>). 잠시 뒤 다시 해 주세요.', `fetch` 자체가 실패하면(연결 끊김) '인터넷 연결을 확인하고 다시 해 주세요.'. 예전 '문제가 생겼어요. 다시 해 주세요.' 는 원인을 가릴 수 없었다.
  - 출석·성적 알림(F93·F94, `api.js`): `initTopbar` 가 `/api/me` 와 함께 `POST /api/me/check-in` 을 한 번 부르고, 받은 `gains` 마다 알림 — '출석 +1', '스프린트 2 성적 A · 코인 +8'(교실 이름이 다르면 앞에 교실 이름). 위 막대 코인은 응답의 `coins` 로(`setTopbarCoins(coins, false)` 다음 알림은 gains 로만, 같은 알림을 두 번 내지 않게). 실패해도 화면은 그대로 쓴다(알림 없이 오류만 콘솔).
  - 산 물건(F96, `shop.js`·`office.css`): `cardClass` 에 `owned` 를 더하고 `.shelf-card.owned` 는 그림·이름에 `filter: grayscale(1)` 과 흐림(opacity 0.55), 가격 자리 `owned-tag` 는 체크 아이콘(도트 SVG, 1em) + `가짐`. 할인·시즌 테두리보다 회색이 앞선다(가진 것은 할인 테두리를 그리지 않음). 눌러서 여는 사기 창은 그대로(`이미 가지고 있어요`·입어 보기).
  - 메모(F97, `memo-board.js`·`board.css`): `placeMemos` 의 번호순 정렬을 빼고 서버 순서(stack)대로 그린다. 놓을 수 있는 칸: `.memo-list` 에 블라인드 줄이 덮는 오른쪽 폭만큼 `margin-right`, `메모 쓰기` 단추가 덮는 아래 폭만큼 `margin-bottom` 을 준다(메모 자리는 0~1 비율이라 있던 메모는 줄어든 칸 안으로 그대로 옮겨짐). 옮기는 중 메모는 지금처럼 맨 위(`.moving`), 놓으면 서버가 맨 위로.
  - 종료일(F98, `manage.js`): `sprintItem` 은 `sprint.end_editable` 일 때만 날짜 칸·`종료일 저장`, 아니면 그 줄에 '다음 스프린트가 있어 날짜를 바꿀 수 없어요' 힌트. 저장 실패 글은 그 줄 아래 `role="alert"` 칸에.
  - 뒤집기(F99, `board-flip.js` 새로): `#whiteboard` 를 `.wb-card`(앞면 = 지금 보드, 뒷면 = `#idea-board`) 로 감싸 CSS 3D(`perspective`, `transform-style: preserve-3d`, `backface-visibility: hidden`). 오른쪽 나무 테두리 자리의 보이지 않는 끌기 띠 `button#wb-flip`(앞·뒤 공통 하나, `aria-pressed`, `aria-label="화이트보드 뒤집기"`, 보드 높이 전체·폭 44px, 배경·그림 없음, `cursor: grab`, 마우스를 올리거나 키보드 초점이면 테두리 자리에 옅은 빛(`:hover`·`:focus-visible`), 2026-12-21 사용자 결정으로 노란 손잡이·`flip-corner.svg` 없앰). pointerdown → 끄는 동안 `--flip-deg` = clamp(끈 거리 ÷ 보드 너비 × 180, 0, 180)(뒷면에서는 180 에서 빼며 반대로), 놓을 때 90 넘으면 끝까지(0.3초 steps 4), 아니면 제자리. 6px 안 움직이고 놓으면 아무 일도 하지 않는다(보이지 않는 자리라 잘못 눌러 뒤집히지 않게). 키보드는 버튼 기본(Enter·Space) — click 의 `event.detail === 0`(키보드로 누름)일 때만 뒤집는다. `prefers-reduced-motion` 이면 바로 바뀜. 뒤집힌 동안 앞면 끌기·포스트잇 단추는 `inert`.
  - 아이디어판(F99, `idea-board.js` 새로): 뒷면에 도구 띠(펜·지우개·글·색 6·굵기 2·되돌리기·모두 지우기 — 모두 아이콘 단추 44px, `aria-pressed`/`aria-label`)와 판 `div.idea-surface`(16:9, `aspect-ratio`) 안의 `canvas`(선) + 글 상자 층(DOM `div.idea-text`, 도트 글꼴, 판 좌표 → `left/top` 비율 CSS 변수). 선 그리기: pointer 를 판 좌표로 바꿔 4 판 좌표 이상 움직일 때만 점을 더하고, 그리는 동안은 내 화면에 바로 그리고 놓으면 POST(500점 넘으면 나눠 보냄). 캔버스는 `imageSmoothingEnabled = false`, `lineCap = "square"`, 기기 픽셀 비율 반영. 지우개: 지나가는 자리에서 (굵기/2 + 지우개 반지름) 안의 선 점·글 상자를 찾아 모아 `erase` 한 번(놓을 때). 글: 판을 누르면 그 자리에 입력 칸(`textarea`, 100자, Enter 로 저장·Esc 취소), 글 상자는 글 도구에서 끌어 옮기기(놓을 때 PATCH), 두 번 눌러 고치기. 되돌리기: 이 화면에서 내가 쓴 것 id 를 쌓아 두고 마지막 것을 `erase`. 함께 보기: 뒷면이 보이는 동안 보드 폴링이 버전 바뀜을 알리면 `GET /ideas` 로 다시 그림(그리는 중이면 놓은 뒤에). 쓸 수 없으면(관리자 보기만) 도구 띠를 숨기고 '보기만 할 수 있어요'.
  - CSP: 인라인 스타일 없이 CSSOM(`style.setProperty`)만, 캔버스는 스크립트로 그린다.
- 도트 화면(F21): 둥근 모서리 없음, 테두리는 `box-shadow` 계단식 픽셀 테두리 토큰(`--px`, `--pixel-border`), 그림자도 픽셀 단위로 어긋나게, 그라데이션 대신 체크무늬·디더 패턴(바닥·코르크판). 팔레트는 16색 안팎의 따뜻한 파스텔 도트 팔레트(토큰으로만). 화이트보드·포스트잇(핀 포함)·쓰레기통·프린터기·책상·방 소품·로고는 픽셀 SVG(`static/img/`)로 다시 그린다. 단추는 누르면 1픽셀 내려가는 게임 단추. 보고서(F20)도 같은 도트풍이되 인쇄용으로 배경색을 빼고 선만 남긴다.
- 디자인 토큰: CLAUDE.md "UI 비율과 타이포그래피"(`--font-base:16px`, 1.25배 스케일, `--space-1..6`, 아이콘·버튼 em). 좁은 화면(≤ 768px)은 `--font-base` 를 줄이고 보드 칸을 가로 스크롤.
- 의존: B9 API

### 실행 스크립트
- `run.sh`: `.venv/bin/python run.py`
- `tunnel.sh`: `CLOUDFLARE_TUNNEL_TOKEN` 이 있으면 `cloudflared tunnel run --token …`(고정 주소, 터널의 서비스 대상은 Cloudflare 대시보드에서 `http://localhost:5006`), 없으면 `cloudflared tunnel --url http://localhost:5006` (임시 주소 출력). 토큰은 `.env` 에서 읽는다 (스크립트는 값을 화면에 찍지 않는다).

## 4. 데이터
SQLite 표 (모든 시각은 UTC ISO8601, 날짜는 `YYYY-MM-DD`):
```
users(id PK, login_id UNIQUE, password_hash, display_name, is_admin, is_active, created_at)
login_failures(login_id PK, count, locked_until)
characters(user_id PK→users, kind 'preset'|'upload', preset_key, colors_json, accessory, image_png BLOB, updated_at)
projects(id PK, name UNIQUE, room_theme 'office'|'classroom', board_version, created_by→users, created_at)
         -- 판 6 에서 더했던 desk_layout(줄·모둠)은 판 7 에서 뺐다 (책상은 줄 배치 하나)
memberships(project_id, user_id, role 'owner'|'member', status 'pending'|'approved'|'rejected',
            requested_at, decided_by, decided_at, PK(project_id, user_id))
            -- 판 10: 'pending' 은 더 만들지 않고 판 올릴 때 지운다. 'rejected' = 내보냄(코드로 다시 들어올 수 있음)
projects.invite_code TEXT, projects.invite_created_at, projects.invite_created_by
            -- 판 10: 초대 코드(정규화한 8자, 부분 UNIQUE WHERE invite_code IS NOT NULL)
join_failures(user_id PK→users, count, window_start, locked_until)   -- 판 10: 틀린 초대 코드 잠금
hall_presence(user_id PK→users, entered_at, seen_at)                 -- 판 10: 지금 복도에 있는 사람 (15초)
sprints(id PK, project_id, number, start_date, end_date, created_by, created_at, UNIQUE(project_id, number))
users.ai_key           -- 판 5: 내 AI API 키(감춘 값, 없으면 NULL)
task_comments(id PK, task_id→tasks, author_id→users, body, created_at)   -- 판 5: 할 일 댓글
tasks(id PK, sprint_id→sprints, title, description, status 'todo'|'doing'|'done' (판 5부터 'review' 안 씀),
      priority 1|2|3, position REAL, requester_kind 'user'|'all', requester_id, created_by, created_at,
      assignee_id, result, completed_by, completed_at, discarded_by, discarded_at, discard_reason,
      carried_from_id, carried_to_id, minutes_id→minutes, version,
      purged_at)   -- 판 8: 쓰레기통 비우기(지우지 않고 시각만)
coin_ledger(id PK, user_id→users, amount, reason 'task_done', task_id→tasks ON DELETE SET NULL, created_at)
      -- 판 9: 코인 장부. 완료 코인은 task_id(이월 사슬의 처음 일) 부분 UNIQUE. 판 9 로 올릴 때 이미 완료한(버리지 않은) 일도 1개씩
task_history(id PK, task_id, actor_id, action 'create'|'edit'|'move'|'discard'|'restore'|'carry',
             from_status, to_status, from_priority, to_priority, from_assignee, to_assignee, detail, at)
memos(id PK, project_id→projects, author_id→users, anonymous, text, color, created_at, removed_by, removed_at)
minutes(id PK, sprint_id, uploaded_by, filename, content, parser 'rule'|'llm', created_at)
-- 판 11 (2026-12-10, 1단계)
users.email TEXT              -- 소문자로 정규화, 부분 UNIQUE(WHERE email IS NOT NULL). 예전 계정은 NULL(내 정보에서 넣기)
users.notices_seen_at TEXT    -- 공지 목록을 마지막으로 연 시각 (F31)
memberships.board_seen_at TEXT  -- 그 교실 보드를 마지막으로 받은 시각 (F28), 판 올릴 때 지금 시각으로 채워 예전 일은 '새 일'로 안 셈
password_resets(id PK, user_id→users, token_hash UNIQUE, created_at, expires_at, used_at)   -- F26
notes(id PK, sender_id→users, recipient_id→users, body, created_at, read_at, sender_hidden 0|1, recipient_hidden 0|1)  -- F27
notices(id PK, author_id→users, title, body, created_at, updated_at, removed_at)          -- F31
coin_ledger.amount            -- 완료 코인이 우선순위별 3·2·1 (칸은 그대로, 판 11 전 기록은 1)
-- 판 12 (2026-12-10, 2단계)
characters.look_json TEXT     -- F34·F37 모습. 판 올릴 때 예전 preset_key·colors·accessory 로 채움
characters.desk_json TEXT     -- F38 책상 (없으면 무료 기본)
inventory(user_id→users, item_id TEXT, price_paid, bought_at, PK(user_id, item_id))   -- F35 가진 상품
coin_ledger.reason 'task_done'|'purchase', coin_ledger.item_id TEXT   -- 사면 amount 가 음수. CHECK 를 바꾸려고 표를 새로 만들어 옮긴다(SQLite)
-- 판 13 (2026-12-10, 3단계)
room_items(project_id→projects ON DELETE CASCADE, item_id TEXT, variant TEXT, bought_by→users, price_paid,
           bought_at, placed 0|1, PK(project_id, item_id))   -- F40 교실 공용 치장. 교실 상품 사기도 장부에는 purchase 줄
-- 판 14 (2026-12-11, 4차)
inventory.variant TEXT        -- F54 동물 털색 (동물 말고는 NULL). room_items 의 동물 줄은 산 사람의 inventory 로 옮기고 지운다
hall_presence.place TEXT 'hall'|'shop', hall_presence.browsing 0|1   -- F56 매점에 함께 있기
-- 판 15 (2026-12-13, 8차 2단계)
room_items.pos_x INTEGER, room_items.pos_y INTEGER   -- F87 쉼터 바닥 자리(칸, 64×12). 놓인 가구만, 나머지는 NULL
-- 판 16 (2026-12-13, 8차 3단계)
room_items.facing TEXT NOT NULL DEFAULT 'front'   -- F92 'front'|'right'|'left'. 넣어 두면 front
-- 판 17 (2026-12-21, 9차)
coin_ledger.reason 'task_done'|'purchase'|'attendance'|'sprint_grade', coin_ledger.ref TEXT
      -- 출석 'YYYY-MM-DD', 성적 'sprint:<id>:<created_at>'. 부분 UNIQUE(user_id, reason, ref) WHERE ref IS NOT NULL (F93·F94)
sprint_results(sprint_id PK→sprints ON DELETE CASCADE, grade TEXT NULL, percent INTEGER, total INTEGER, settled_at, days INTEGER  -- 판 18)
      -- 종료일이 지난 뒤 처음 정한 성적 (일이 0개면 grade NULL, F93)
memos.stack INTEGER NOT NULL DEFAULT 0   -- 쌓는 순서(큰 것이 위). 판 올릴 때 id 로 채움 (F97)
idea_items(id PK, project_id→projects ON DELETE CASCADE, kind 'stroke'|'text', author_id→users, color TEXT,
           size INTEGER NULL, points TEXT NULL (JSON [[x,y],..], 판 좌표 정수), text TEXT NULL,
           pos_x INTEGER NULL, pos_y INTEGER NULL, created_at, updated_at, removed_by→users NULL, removed_at NULL)
      -- 교실마다 하나인 아이디어판 (F99). 인덱스 (project_id, removed_at)
```
- 담당자(owner)는 `memberships.role='owner'` 이며 status 는 approved.
- 이월: 원래 일은 그대로 두고 `carried_to_id` 를 채운다(지난 보드에 흐리게 "→ 다음 스프린트"). 새 일은 같은 상태·우선순위·담당자·요청자로 만들고 `carried_from_id` 로 잇고 이력 `carry` 한 줄.
- 진행률: 해당 스프린트에서 `discarded_at IS NULL AND carried_to_id IS NULL` 인 일만.
- 보드 응답(`GET /board`) 요약:
  ```json
  {"project": {"id", "name", "room_theme"}, "sprint": {"id", "number", "start_date", "end_date", "dday", "past", "editable"},
   "sprints": [...], "version": 42, "me": {"id", "role"},
   "members": [{"id", "name", "character": {...}, "working": true, "doing_count": 2}],
   "columns": {"todo": {"1": [task], "2": [...], "3": [...]}, "doing": {"<user_id>": [...]}, "done": [...]},
   "progress": {"todo": 5, "doing": 4, "done": 6, "total": 15, "percent": 40},
   "llm_available": true,
   "trash_count": 2,
   "memos": [{"id", "text", "color", "created_at", "author": null, "mine": true, "removable": true}]}
  ```
  task 는 `{id, title, description, status, priority, requester: {"kind": "all"} | {"kind": "user", "name"}, assignee, result, completed_by, completed_at, version, carried_to}`.

## 5. 에러 처리
| 상황 | 어디서 | 알림 |
|---|---|---|
| 필수 환경변수 없음·잘못됨 | B1 시작 시 | SystemExit + 빠진 이름 |
| 입력 형식(빈 제목, 날짜, 색, 결과 없음) | 도메인 블록 경계 | ValidationError → 400, 화면은 입력칸 옆 안내 |
| 권한 없음(미승인, 담당자 아님, 지난 스프린트 수정) | 도메인 블록 | PermissionDenied → 403, 화면은 "담당자 승인을 기다리는 중" 등 |
| 동시에 같은 포스트잇 이동 | B6 version 비교 | Conflict → 409, 화면은 되돌리고 "다른 분이 먼저 옮겼어요" 후 다시 받기 |
| 업로드 크기 초과·이미지 아님 | B9(MAX_CONTENT_LENGTH)·B8 | 413/400 |
| LLM 호출 실패·형식 틀림·키 없음 | B7 | 규칙 파서로 대체, 응답 `fallback_reason` 으로 화면에 표시 (예외 삼키지 않고 로그에 종류만) |
| 로그인 실패·잠금 | B3 | 같은 메시지(아이디 존재 여부 노출 안 함), 잠금은 남은 분 표시 |
| 비밀번호 찾기 닫힘(`RESET_BY_MAIL_OPEN = False`, 2026-12-10) | B9·B19 | 찾기·다시 정하기 화면과 API 는 404, 로그인 화면에 링크 없음 |
| 메일 서버 설정 없음·보내기 실패 | B19 | 화면은 늘 같은 안내(주소 등록 여부 노출 안 함), 설정이 없으면 찾기 화면에 '관리자에게 초기화를 부탁하세요', 실패는 로그에 종류만 |
| 상품 사기: 없는 상품·진열 안 됨·이미 가짐·코인 모자람 (2026-12-10) | B20 | 404·400·409·400, 화면은 확인 창 안에 안내('n코인 더 필요해요' 등), 코인은 안 빠짐 |
| 안 가진 상품을 입기·놓기, 없는 바탕 값 | B8 | 400 '아직 가지고 있지 않아요' / '없는 모양이에요' |
| 상품·시즌 데이터 파일 형식 틀림 | B20 시작 시 | SystemExit + 틀린 줄 |
| 교실 상품 사기: 그 교실 참여자 아님·교실 안 고름·털색 틀림·그 교실에 이미 있음 (3단계) | B21 | 403·400·400·409, 확인 창 안에 안내, 코인은 안 빠짐 |
| 넣어 두기·꺼내기 권한 없음, 가구 8·동물 4 넘게 꺼내기 | B21 | 403 '산 사람이나 담당자만 바꿀 수 있어요' / 400 '하나를 넣어 두고 놓아 주세요' |
| 가구 옮기기·돌리기: 참여자 아님·겹침·바닥 밖·그사이 다른 사람이 옮김·돌릴 수 없는 가구·이상한 방향 (8차 2·3단계) | B21 | 403·400·400·409·400·400, 옮기기 띠 오류 칸(409 는 알림 후 다시 불러와 모드 다시 열기) |
| 동물 사기·털색: 털색 없음·틀림, 안 가진 동물 털색 바꾸기, 동물을 교실 칸으로 사기 (4차) | B20·B21 | 400·404·400, 확인 창·꾸미기 칸 안에 안내 |
| 예상 못 한 오류 | B9 errorhandler | 500 + "잠시 후 다시", 로그에 스택 (요청 본문·비밀번호는 로그에 남기지 않음) |

## 6. 기능 ↔ 블록 매핑
| 기능 | 블록 |
|---|---|
| F1 계정 | B3, B9, B10 |
| F2 캐릭터 | B8, B9, B10 |
| F3 프로젝트 사무실 | B4, B9, B10 |
| F4 초대 코드 참여 | B4, B9, B10 |
| F25 복도에 함께 있기 | B13, B9, B10 |
| F5 스프린트 | B5, B6, B9, B10 |
| F6 D-day | B5, B10 |
| F7 화이트보드 | B6, B10 |
| F8 직접 등록 | B6, B9, B10 |
| F9 회의록 등록 | B7, B6, B9, B10 |
| F10 이동·이력 | B6, B9, B10 |
| F11 진행중 담당 | B6, B10 |
| F12 완료 결과 | B6, B10 |
| F13 쓰레기통 | B6, B9, B10 |
| F14 진행률 | B6, B10 |
| F15 캐릭터 상태 | B6(working), B10 |
| F16 함께 쓰기 | B6(version), B10(폴링) |
| F17 외부 접속 | B1, B9(ProxyFix·쿠키), tunnel.sh |
| F18 귀여운 화면 | B10 |
| F21 8비트 도트 화면 | B10 |
| F22 일 가져오는 모션 | B10 |
| F23 이름은 올렸을 때만 | B10 |
| F19 메모판 | B11, B9, B10 |
| F20 스프린트 정리 | B12, B9, B10 |
| F26 이메일·비밀번호 찾기 | B3, B19, B1, B2, B9, B10 |
| F27 쪽지 | B17, B9, B10 |
| F28 새 일 알림 | B4, B6(보드를 받을 때 mark_board_seen), B10 |
| F29 메모판 블라인드 | B10 |
| F30 진행 표정 | B10 |
| F31 공지사항 | B18, B9, B10 |
| F33 초대 링크 | B4, B9, B10 |
| F34 캐릭터 바탕 고르기 | B8, B2(판 12), B9, B10 |
| F35 상점 | B20, B9, B10 |
| F36 오늘의 할인 | B20, B10 |
| F37 캐릭터 치장 입기 | B8, B20, B9, B10 |
| F38 내 책상 치장 | B8, B20, B9, B10 |
| F39 시즌 | B20, B10 |
| F40 교실 치장 사기·관리 | B21, B20, B4, B9, B10 |
| F41 애완동물 | B21(decor), B10 |
| F42 교실 가구와 모션 | B21(decor), B10 |
| F43 바닥·벽지·러그 | B21, B10 |
| F44 크리스마스 교실 장식 | B20(시즌), B21, B10 |
| F45 눈 대신 크리스마스 장식 | B10 |
| F46 블라인드 다듬기 | B10 |
| F47 청소부 | B6(trash_emptied_at), B10 |
| F48 보고서 얼굴·성적 도장 | B12, B10 |
| F49 복합기 메뉴 | B10 |
| F50 `관리` | B10 |
| F51 복도 다듬기 | B10 |
| F52 매점 가게 | B10 |
| F53 진열대 다듬기 | B10 |
| F54 애완동물은 내 것 | B20, B21, B13(복도 사람의 pets), B2(판 14), B6, B9, B10 |
| F55 상품 둘째 묶음 | B20(데이터), B8(lamp 칸), B10 |
| F56 매점에 함께 있기 | B13(장소·browsing), B2(판 14), B9, B10 |
| F57 복도 눈사람 자리 | B10 |
| F58 매점 창구 | B10 |
| F59 매점 설비 | B10 |
| F60 진열대 순서와 탭 | B10 |
| F61 책상 물건 크기 | B10 |
| F62 모니터 위 꾸미기 | B20(칸), B8(desk), B10 |
| F63 상품 셋째 묶음 | B20(데이터), B10 |
| F64 걸음 자국 미리보기 | B10 |
| F65 갸웃거리기 | B10 |
| F66 책상 물건 실제 크기 | B10 |
| F67 피규어·인형 다시 그리기 | B10 |
| F68 사기 창 코인 | B10 |
| F69 내 정보 한 장 | B10 |
| F70 포스트잇·꼬마전구 자리 | B10 |
| F71 내 교실 물건 보기 | B21, B9, B10 |
| F72 걸음 자국 흩날리기 | B20(데이터 이름), B10 |
| F73 잔상 다시 | B10 |
| F74 주변 이펙트 다시 | B10 |
| F75 매점 자국 미리보기도 빨리 | B10 |
| F76 잔상을 제 색으로 | B10 |
| F77 걸음 자국 간격 고르게 | B10 |
| F78 옷 다시 그리기 + 다리까지 | B10 |
| F79 옷 색 명암·색 고르기 | B10 |
| F80 모자 다시 그리기 | B10 |
| F81 이펙트 다시 그리기 | B10 |
| F82 자국 다시 그리기 | B10 |
| F83 책상 물건 다시 그리기 | B10 |
| F84 모니터 위 장식 자리 | B10 |
| F85 책상 옆 가구 | B8·B20·B10 |
| F86 크리스마스 상품 더 | B20·B10 |
| F87 쉼터 바닥에 가구 끌어서 놓기 | B2·B20(size)·B21·B9·B10 |
| F88 가구를 통과하지 않기 | B10 |
| F89 가구 상호작용 더 | B10 |
| F90 가구 종류 더 | B20·B10 |
| F91 바닥과 벽 칸 나누기 | B10 |
| F92 가구 옆모습으로 돌리기 | B2·B20(sides)·B21·B9·B10 |
| F93 스프린트 성적 보상 | B2·B12(grade_of)·B15·B23·B9·B10 |
| F94 출석 코인 | B2·B15·B23·B9·B10 |
| F95 할인을 칸마다 | B20 |
| F96 산 물건은 회색으로 | B10 |
| F97 메모 옮기기 고침 | B2·B11·B10 |
| F98 스프린트 종료일 고침 | B5·B10 |
| F99 화이트보드 뒤집기와 아이디어판 | B2·B22·B9·B10 |
| F100 진열대 7×4 넘기기 | B10 |
| F101 완료 칸 주차별 | B10 |
| F102 신년맞이 시즌 상품 | B20(데이터)·B10(그림·아이콘) |
| F103 일반 상품 넷째 묶음 | B20(데이터)·B10(그림) |
| F104 가격 30% 내림 | B20(데이터) |

## 7. 테스트 계획
테스트는 실제 `.env` 를 쓰지 않고 `monkeypatch.setenv`·임시 DB(`tmp_path`)를 쓴다. LLM 은 가짜 client.
| 구분 | 대상 | 위치 | 주요 케이스 |
|---|---|---|---|
| Unit | config | `tests/unit/test_config.py` | 필수 누락 SystemExit, bool·TZ 해석, ports.json·FRONTEND_PORT 우선 |
| Unit | 상태 전이 규칙 `board_rules` | `tests/unit/test_board_rules.py` | todo→doing 담당자 기본값, done 결과 공백 거부, 우선순위 범위, 역방향 허용 |
| Unit | 진행률·D-day·시작일 계산 | `tests/unit/test_progress_dday.py` | 0개 0%, 버린·이월 제외, D-1/D-DAY/D+1, 시간대 경계 |
| Unit | 규칙 파서 | `tests/unit/test_rule_parser.py` | 체크박스·TODO·절 제목 아래 글머리표, 우선순위 표시, 중복 제거, 빈 회의록, 200KB 초과 |
| Unit | LLM 파서 | `tests/unit/test_llm_parser.py` | 가짜 client 정상 JSON, 형식 틀림 ParseError, 키 없을 때 규칙으로 대체 |
| Unit | 이미지 처리 | `tests/unit/test_image.py` | PNG·JPEG·WebP 통과→256 PNG, 텍스트 파일·GIF 거부, 2MB·픽셀 상한 초과 거부 |
| Unit | 비밀번호·아이디 검증·잠금 계산 | `tests/unit/test_accounts_rules.py` | 길이·문자 규칙, 5회 실패 후 잠금·5분 뒤 해제 |
| Block | B1 config | `tests/block/test_b1_config.py` | `.env` 없는 환경에서 setenv 로 Settings 생성 |
| Block | B2 db | `tests/block/test_b2_db.py` | 스키마 생성·재실행 무해, 외래키, 트랜잭션 롤백 |
| Block | B3 accounts | `tests/block/test_b3_accounts.py` | 가입→로그인, 중복 아이디, 비활성 거부, 관리자 초기화, 해시만 저장 |
| Unit | 초대 코드 | `tests/unit/test_invite_code.py` | 8자·허용 글자만, 정규화(소문자·하이픈·공백), 너무 짧거나 긴 입력 거부 |
| Block | B4 projects | `tests/block/test_b4_projects.py` | 로비는 참여 교실만(남의 교실 이름 없음)·관리자는 모든 교실, 담당자만 코드 만들기·보기·끄기(일반 멤버 403), 다시 만들면 예전 코드 거부, 코드로 참여→require_member 통과·보드 버전 오름, 이미 참여면 같은 id, 내보낸 뒤 코드로 다시 참여, 10분 5번 틀림 잠금·풀림, 판 10 올릴 때 pending 줄 지움, 내보내기 후 require_member 실패 |
| Block | B13 presence | `tests/block/test_b13_presence.py` | (더함) 복도 신호→다른 사람 목록에 보임·나는 없음, 15초 뒤 빠짐, leave 면 바로 빠짐, 비활성 제외, 같은 방 아닌 사람은 photo_url 없음 |
| Block | B9·B10 복도·초대 | `tests/block/test_b9_web.py`·`test_b10_frontend.py` | `/api/join`·`/api/hall/*`·`/api/projects/<id>/invite` 권한·CSRF, 예전 join·승인 경로 404, lobby.html 에 `프로젝트 참여` 단추, hall-people.js 에 reduced-motion 처리 |
| Block | B5 sprints | `tests/block/test_b5_sprints.py` | 첫 스프린트 시작일 필요, 다음 시작일 자동, 종료일 수정은 마지막만, 이월 |
| Block | B6 board | `tests/block/test_b6_board.py` | 등록 requester, 이동마다 이력·이동자, version 충돌 409, done 결과·완료자, 버리기·되살리기, 지난 스프린트 수정 거부, 보드 묶음·working·progress |
| Block | B15 coins | `tests/block/test_b15_coins.py` | 완료한 사람에게 1개, 완료 칸 안 옮기기·되돌렸다 다시 완료·버렸다 되살려 완료는 더 안 줌, 이월된 일은 같은 일, 방을 없애도 코인 남음, `/api/me`·`/api/me/coins`·move 응답의 coins, 위 막대 코인 칸 |
| Block | B7 minutes | `tests/block/test_b7_minutes.py` | 파싱→등록 시 requester ALL·원문 저장·올린 사람, LLM 실패 대체 |
| Block | B8 characters | `tests/block/test_b8_characters.py` | 프리셋 저장·색 검증, 업로드 저장·조회 |
| Unit | 보고서 규칙 | `tests/unit/test_report_rules.py` | 낱말 분류(버그·개선·새 기능·기타, 겹칠 때 순서), 증감 계산(첫 스프린트·0 나누기), 분류별 6개 넘침 '외 n건' |
| Unit | LLM 총평 | `tests/unit/test_report_llm.py` | 가짜 client 정상 JSON, 형식 틀림·거절은 ParseError, 키 없음·실패는 원래 보고서 + 사유 |
| Block | B12 report | `tests/block/test_b12_report.py` | 두 스프린트로 비교 숫자, 이월된 원래 일·버린 일 제외, 참여자별 완료 수, 다른 방 사용자 403, 지난 스프린트 보고서도 열림 |
| Block | B11 memos | `tests/block/test_b11_memos.py` | 익명 메모 응답에 author_id·이름 없음(직렬화 결과 문자열 검사), 실명 메모는 이름, `mine`·`removable` 판정, 남의 메모 떼기는 담당자·관리자만, 미승인·다른 프로젝트 403, 빈·200자 초과·51장째 거부, 변경 시 board_version 증가, 뗀 메모는 목록에서 빠지고 removed_by 기록 |
| Block | B9 web | `tests/block/test_b9_web.py` | Flask test client: 로그인 흐름, 미승인 403, CSRF 헤더 없으면 403, 예외→상태코드, 업로드 413, 아바타 권한, 페이지 렌더 |
| Block | B9·B10 보고서 화면 | `tests/block/test_b9_web.py`·`test_b10_frontend.py` | 보고서 페이지 200(참여자)·403(바깥)·`?ai=1` 키 없을 때 사유 표시, 사무실에 프린터기 요소, report.html 에 `@page` A4·인라인 스크립트 없음 |
| Block | B10 이름표 | `tests/block/test_b10_frontend.py` | office.css 에 이름표 기본 숨김과 :hover(hover 기기)·:focus-visible·.show-name 표시 규칙, office.js 의 사람·책상 요소에 tabindex |
| Block | B10 일 가져오는 모션 | `tests/block/test_b10_frontend.py` | character.js 에 carrying 자세, office.js 에 pickups 함수, character.css 에 걷기 steps 애니메이션과 prefers-reduced-motion 처리 (pickups 계산은 JS 시험 도구가 없어 화면 스크립트로 확인) |
| Block | B10 도트 화면 | `tests/block/test_b10_frontend.py` | tokens.css 에 도트 글꼴·`--px`, 둥근 모서리(`border-radius` 0 아닌 값) 없음, 캐릭터·그림에 crispEdges/pixelated, 사진 얼굴 canvas 축소 함수가 CSP(data: 이미지)와 맞음 |
| Block | B10 frontend | `tests/block/test_b10_frontend.py` | 페이지 HTML 에 보드 뼈대·스크립트·토큰 CSS 가 실리고 `|safe` 없음(템플릿 검사). 드래그·애니메이션은 아래 수동 확인 |
| Unit | 이메일·토큰 | `tests/unit/test_accounts_rules.py` | (더함) 이메일 형식·정규화, 토큰 만료 계산 |
| Unit | 메일 | `tests/unit/test_mailer.py` | 재설정 메일 제목·받는 사람·링크·HTML 아님, 설정 빠지면 mail_ready False |
| Block | B3 accounts | `tests/block/test_b3_accounts.py` | (더함) 가입 이메일 선택(없어도 가입)·형식·겹침, set_email 빈 값이면 지움, set_email 비밀번호 확인, 재설정 요청·1시간 3번·없는 주소, 토큰으로 바꾸기·예전 세션 끊김·잠금 풀림·두 번 못 씀·만료, DB 에 토큰 원문 없음 |
| Block | B6 board | `tests/block/test_b6_board.py` | (더함) 남이 대신 완료하면 completed_by = 담당자·이력 actor = 옮긴 사람, 담당자 없이 완료면 옮긴 사람 |
| Block | B15 coins | `tests/block/test_b15_coins.py` | (바꿈) 우선순위 1·2·3 → 3·2·1개, 대신 완료하면 담당자에게, 판 11 전 기록 그대로 |
| Block | B4 projects | `tests/block/test_b4_projects.py` | (더함) new_for_me: 남이 나를 담당 → 1, 보드 받으면 0, 내가 스스로 맡음·버림·완료는 0. invite_preview: 맞으면 이름·참여 안 됨, 틀리면 틀림 횟수 |
| Block | B17 notes | `tests/block/test_b17_notes.py` | 같은 교실만(관리자 예외)·비활성 X·나 자신 X, 200자, 30통 제한, 읽음은 받은 사람만, 지우기는 내 목록만, 안 읽은 수, 받는 사람 목록 |
| Block | B18 notices | `tests/block/test_b18_notices.py` | 관리자만 쓰기·고치기·내리기, 길이, has_unread → 목록 열면 False, 내린 공지 빠짐 |
| Block | B9 web | `tests/block/test_b9_web.py` | (더함) `/api/password/*` 같은 답·CSRF, `/join/<code>` 로그인 이동·확인 화면·next 안전 검사(`//evil` 무시), 가입 뒤 `/me?welcome=1`, 쪽지·공지 API 권한 |
| Block | B10 frontend | `tests/block/test_b10_frontend.py` | (더함) office.html 에 `완료도` 글자 없음·`#progress-face`·`progressMood`, 블라인드 단추 aria-pressed·reduced-motion, 위 막대 쪽지·공지 단추, lobby.js 에 `new_for_me`, manage 에 `링크 복사`, me.html 환영 쪽지 |
| Unit | 상점 규칙 (2단계) | `tests/unit/test_shop_rules.py` | daily_sales 같은 날 같음·30일 중 25일 이상 다름·2~3개·무료/시즌 밖 제외, sale_price 내림·최소 1, season_on 경계·해 넘김, 데이터 파일 검사(겹친 id·틀린 칸 SystemExit) |
| Unit | 모습·책상 검사 (2단계) | `tests/unit/test_look_rules.py` | check_look 없는 값 거부·안 가진 상품 거부·사람/동물 무시 규칙·무료 값 통과, check_desk 같은 규칙 |
| Block | B20 shop | `tests/block/test_b20_shop.py` | 사면 코인 줄고 장부 purchase 줄·inventory, 이미 가짐 409·코인 모자람 400·없는 상품 404·시즌 밖 400, 할인 날 값, shelf 의 owned·sale, 산 뒤 coins_of |
| Block | B8 characters | `tests/block/test_b8_characters.py` | (더함) save_look·save_desk 저장·조회, 가진 것만, get_character 의 look·desk |
| Block | B2 db | `tests/block/test_b2_db.py` | (더함) 판 11 → 12: 예전 캐릭터가 look 으로(종·머리·색·소품), 장부 줄 그대로, purchase 줄 넣기 |
| Block | B9 web | `tests/block/test_b9_web.py` | (더함) `/api/shop`·`/api/shop/buy` 로그인·CSRF·상태 코드, PUT `/api/me/character {look}`·`/api/me/desk`, 보드·로비 응답에 look·desk |
| Block | B10 frontend | `tests/block/test_b10_frontend.py` | (더함) 상품 데이터의 모든 id 가 그림 표(character.js·office.js)에 있음, 바탕 값 모두 그림 있음, me.html 탭 3개, shop.html 에 '준비중' 없음·진열대, 이펙트·자국·눈 내림 CSS 에 prefers-reduced-motion |
| Unit | 교실 규칙 (3단계) | `tests/unit/test_room_rules.py` | check_variant(털색 있는 상품은 필수·목록 밖 거부·털색 없는 상품에 값 거부), to_put_away(같은 바닥재·벽지·러그 칸은 넣어 둠, 가구 8·동물 4 넘으면 ValidationError, 다른 칸은 그대로), 데이터 파일의 variants 검사 |
| Block | B21 room | `tests/block/test_b21_room.py` | 참여자만 사기(바깥 사람·참여 안 한 관리자 403), 같은 교실 409·다른 교실 됨, 코인 한 번만·장부 purchase, 털색 400, 사면 놓임·바닥재는 먼저 것 넣어 둠, 가구 9개째는 넣어 둔 채, 산 사람·담당자·관리자만 바꾸기(다른 참여자 403), 바뀌면 보드 버전 오름·decor 에 놓인 것만, 시즌 밖 교실 상품 못 삼·산 것은 꺼내기 됨, 교실 없애면 줄도 지워짐, shelf_rooms 는 내 교실만 |
| Block | B20 shop | `tests/block/test_b20_shop.py` | (더함) 교실 칸 상품을 캐릭터용 buy 로 사면 400, charge 는 바깥 트랜잭션에서 진열·잔액 검사 |
| Block | B2 db | `tests/block/test_b2_db.py` | (더함) 판 12 → 13: room_items 표, 다른 표·줄 그대로 |
| Block | B9 web | `tests/block/test_b9_web.py` | (더함) `/api/shop/buy` 의 project_id·variant, `/api/projects/<id>/room` GET·PATCH 로그인·CSRF·권한·상태 코드, 보드 응답 decor |
| Block | B10 frontend | `tests/block/test_b10_frontend.py` | (더함) 교실 칸 모든 상품·털색이 room-art.js 그림 표에 있음, 픽셀 지도 너비, pets.js·wander.js·lounge.js 의 reduced-motion 처리, office.html 에 `#lounge`·`#pets`·`교실 꾸미기` 단추·창, room.css 에 바닥재·벽지·러그 클래스 모두, shop.js 의 `교실` 탭, CSSOM 으로만 style |
| Unit | 성적·동물 고르기 (4차) | `tests/unit/test_report_rules.py`·`tests/unit/test_room_rules.py` | grade_of 경계(95·94.9·88·80·70·62·55·40·39.9·일 0개 None), round_robin(사람마다 돌아가며·8 상한·빈 사람 건너뜀), shop.check_variant 옮긴 뒤 같은 동작 |
| Block | B20 shop | `tests/block/test_b20_shop.py` | (더함) 동물 사기 털색 필수·틀림 400·이미 가짐 409·inventory.variant, set_pet_variant 본인 것만(안 가짐 404), my_pets, 동물을 교실 칸 사기로 400, lamp 칸 상품 |
| Block | B21 room | `tests/block/test_b21_room.py` | (바꿈) 동물 관련 시험은 pets_in_room 으로: 참여자 것만(내보낸 사람 X)·8 상한·돌아가며, decor·room_items 에 동물 없음, 동물을 사면 내 교실들 버전 오름 |
| Block | B6 board | `tests/block/test_b6_board.py` | (더함) trash_emptied_at: 비우기 전 null, 비운 뒤 그 시각, 다른 스프린트와 섞이지 않음 |
| Block | B12 report | `tests/block/test_b12_report.py` | (바꿈) members 에 character·done_count 없음, grade |
| Block | B13 presence | `tests/block/test_b13_presence.py` | (더함) 복도 사람마다 pets(그 사람이 가진 동물·털색), 동물이 없으면 빈 목록, 장소 나눔(매점 사람은 복도 목록에 없음·반대도·장소를 옮기면 예전 장소에서 빠짐), browsing 값 전달, 틀린 장소 400 |
| Block | B2 db | `tests/block/test_b2_db.py` | (더함) 판 13 → 14: inventory.variant, 교실 동물 줄이 산 사람 inventory 로·room_items 에서 빠짐, 같은 사람 두 교실 같은 동물은 하나, 가구 줄 그대로 |
| Block | B9 web | `tests/block/test_b9_web.py` | (더함) `/api/shop/buy` 동물 variant, PATCH `/api/me/pets/<id>` 로그인·CSRF·상태 코드, `/api/me` 의 pets, 보드 응답 pets·trash_emptied_at |
| Block | B10 frontend | `tests/block/test_b10_frontend.py` | (더함) office.html 에 `#open-minutes`·`담당자 관리` 없음·`#copier-menu`, lobby.html 에 `#hall-page` 없음, shop.html 진열대 설명 글 없음·탭 aria-label 일곱, shop.css `.on-sale`·`.seasonal`, janitor.js·memo-board.js 끌기·자국 미리보기·도장의 reduced-motion, 새 상품 id·NPC 모습이 그림 표에 모두 있음, 눈 층 코드·CSS 없음·시즌 장식 요소와 reduced-motion, pet-follow.js reduced-motion |
| Unit | 책상 검사 (5차) | `tests/unit/test_look_rules.py` | (더함) check_desk 가 topper 를 받음·안 가진 topper 거부·빠지면 none |
| Block | B8 characters | `tests/block/test_b8_characters.py` | (더함) default_desk 에 topper none, 예전 desk_json(topper 없음)을 읽으면 none, save_desk 의 topper |
| Block | B20 shop | `tests/block/test_b20_shop.py` | (더함) topper 칸 상품 사기, 옷·모자·이펙트·자국 칸이 21개씩 |
| Block | B10 frontend | `tests/block/test_b10_frontend.py` | (더함) shop.html 에 `#sale-note`·`#shop-stand` 없음·아주머니와 매대가 `.shop-window` 안·설비 셋, shop.js 에 할인 개수 글 없음·`shelfOrder`, 진열대 고른 탭에 옆줄 그림자 없음, `.desk-item` 이 `--item-cell`, 새 상품·topper id 가 그림 표에, `NO_DESK` 의 topper, `stepTo` 의 trail 선택값·`.trail-stage .trail-mark`, `head-tilt` 에 `var(--px)` 없음, 눈사람이 계단 칸 밖으로 걸치는 규칙 없음, 새 움직임의 reduced-motion |
| Block | B10 frontend (6차) | `tests/block/test_b10_round6.py` (새) | 높이 표에 `DESK_ITEMS` 의 모든 id·스탠드 ≥ 11·`drawDeskItem` 이 `--item-scale` 을 닮·office.css 에 `--item-cell`·`--topper-cell` 없음, 피규어 둘의 받침대 줄·세 그림 줄 길이 고름, shop.js 에 `남아요` 없고 `내 코인`·`코인이 모자라요`, account.html 카드 하나·`#ai-key` 없음·연필 단추 셋(aria-label)·account.js 에 `/api/me/ai-key` 없음, office.html 에 `#ai-key` 링크 없음 |
| Block | B10 frontend | `tests/block/test_b10_frontend.py`·`test_b10_round5_desk.py` | (바꿈) AI 키 화면 시험(account 에 `#ai-key` 있음)은 F69 로 '없음'으로, F61 의 `--item-cell` 시험은 F66 의 높이 표 시험으로 |
| Block | B21 room (6차 추가) | `tests/block/test_b21_room.py` | (더함) my_room_items: 내가 산 것만(같은 교실의 남이 산 것 X)·넣어 둔 것 포함·교실별 묶음·나간 교실 X·물건 없는 교실 X |
| Block | B9 web (6차 추가) | `tests/block/test_b9_web.py` | (더함) GET `/api/me/room-items` 로그인 없으면 401·응답 모양 |
| Block | B10 frontend (6차 추가) | `tests/block/test_b10_round6.py` | (더함) 장식 자리 표(notes side·lights span), `drawDeskItem` span 되풀이, office.css `.topper-side`·`.topper-span`, me.html `#tab-room`·`#panel-room`, me.js `/api/me/room-items`, decor.js `decor=1`, room-view.js `decorRow`·`toggleRoomItem` 을 decor.js·me.js 가 씀 |
| Block | B10 frontend (7차) | `tests/block/test_b10_round7.py` (새) | `TRAILS` 에 자국 21종(잔상 제외) 모두·`motion` 이 넷 중 하나·줄 길이 고름, character.css 에 예전 도형 규칙(`.trail-footprints` 등 6개) 없음·`trail-fly`·움직임 넷 규칙, walk.js 가 방향으로 `--drift-x`·`--drift-y` 를 넣음·간격·수명·최대 상수, 잔상 `fill` 덮어쓰기·최대 2, `EFFECTS` 모두 `motion`·입자 자리가 몸 칸에서 2칸 이상(`worn` 제외), 반짝 전구 줄이 사선(줄마다 칠한 칸의 가로 자리가 아래로 갈수록 옮겨 감), 음표 `workingOnly` 없음·그림 셋, 새 움직임 CSS 모두 prefers-reduced-motion 안에서 멈춤 |
| Block | B10 frontend (7차 추가) | `tests/block/test_b10_round7.py`·`test_b10_round5_trails.py` | (바꿈) 잔상: `fill` 덮어쓰기 없음·`ghost-fade` 투명도 0.55·`var(--ghost-x)`·`var(--ghost-y)` 로 밀려남, walk.js 가 `--ghost-x`·`--ghost-y` 를 CSSOM 으로 넣고 `GHOST_SLIDE = 0.45`·왼쪽이면 가로 부호 뒤집기, GHOST 간격·수명·최대 0.11·0.44·4, 복사본 선택자가 `.shelf-art svg.char` 보다 강함. 미리보기: shop-art.js `walkAcross` 에 `lifeMs`·`max` 없음(F64 시험의 미리보기 수명 단언을 바꿈) |
| Block | B10 frontend (7차 추가 2) | `tests/block/test_b10_round7.py` | (바꿈·더함) walk.js 상수 `TRAIL_GAP_REM = 0.8`·`TRAIL_MIN_MS = 150`·`TRAIL_MAX_MS = 400`, `TRAIL_EVERY_MS` 없음, 자국 간격 계산이 상·하한으로 묶임, 잔상은 `GHOST.everyMs` (재승인: `TRAIL_TICK_MS = 50`, `trailWalked` WeakMap, 찍는 조건 = MIN 이상 && (거리 ≥ GAP || MAX 이상), `trailEveryMs` 없음) |
| Block | B20 shop (7차) | `tests/block/test_b20_shop.py` | (더함) 데이터 파일의 `footprints`·`snow_steps`·`puddles` 이름이 `흙먼지`·`눈가루`·`물방울` |
| Block | B10 frontend (8차 1단계) | `tests/block/test_b10_round8.py` (새) | 옷 21종 모두 다리 규칙(P 칸에 글자를 돌려줌) 또는 `legs: "keep"`, 짚은 17종에 `over`(또는 `overHead`), 덧그림 줄 너비 16; palette 명암 두 단계·단색 옷 규칙이 고정색 글자 없음·노란 우비는 옷 색 글자(X·C·V·Z) 없음; me 견본 12개(aria-label); 모자 10종 front·side·back; 불꽃 `worn` 아님·입자 2칸 규칙, 7종 이펙트 프레임 둘; 자국 3종·책상 물건 3종 그림이 예전과 다름(줄 수·색 수); `TOPPER_PLACES` 에 모든 장식 id, `corner` 없음, CSS `.topper-sit`·`.topper-cap`; 책상 옆 가구 `.desk-side`·그림 4종·높이 표; 크리스마스 12개 그림 |
| Block | B10 frontend (8차 1단계, 바꿈) | `test_b10_round6.py`·`test_b10_round7.py`·`test_b10_frontend.py` | (바꿈) 장식 자리 단언(`TOPPER_PLACES` 줄, corner CSS), 불꽃 `worn` 단언, 옷 규칙 단언을 새 모양으로 |
| Block | B8 characters (8차 1단계) | `tests/block/test_b8_characters.py` | (더함) desk `side` 기본 none·가진 것만·저장값 없을 때 none |
| Block | B20 shop (8차 1단계) | `tests/block/test_b20_shop.py` | (더함) `side` 칸 상품 4종, 크리스마스 12개 시즌 진열. (바꿈) 입는 칸 21개 정확히 → 21개 이상 |
| Unit | room_layout (8차 2단계) | `tests/unit/test_room_layout.py` (새) | `overlaps`(맞닿음은 겹침 아님, gap), `inside` 경계 4방향, `free_spot`(빈 바닥 (0,0)·한 칸 띄움·꽉 차면 None), `check_layout`(겹침·밖이면 이름이 든 오류) |
| Block | B21 room (8차 2단계) | `tests/block/test_b21_room.py` | (더함) `move_furniture`: 참여자 됨·관람자(참여자 아님) 403·옮긴 것끼리 겹침 400·옮기지 않은 것과 겹침 409·바닥 밖 400·넣어 둔 것·바닥재 400·없는 id 404·빈 목록 400·버전 오름. 사기·꺼내기에 자리 생김(겹치지 않음), 넣어 두면 NULL, 자리 없으면 사기 placed false·꺼내기 400, 가구 12개 상한, `decor_of` 가구에 x·y·w·d |
| Block | B2 db (8차 2단계) | `tests/block/test_b2_db.py` | (더함) 판 14 → 15: 놓인 가구 자리가 채워지고 서로 겹치지 않음, 넣어 둔 것·바닥재는 NULL, 다른 줄 그대로 |
| Block | B9 web (8차 2단계) | `tests/block/test_b9_web.py` | (더함) PUT `/room/layout` 로그인 401·CSRF 403·x 가 정수 아님 400·성공 응답 decor, 보드 응답 decor 의 x·y |
| Block | B20 shop (8차 2단계) | `tests/block/test_b20_shop.py` | (더함) 가구 30종 모두 `size` 두 정수(1 ≤ 깊이 ≤ 3, 너비 = 그림 너비 ÷ 4 올림 — room-art.js 에서 읽어 비교), 새 가구 10종 |
| Block | B10 frontend (8차 2단계) | `tests/block/test_b10_round9.py` (새) | `lounge-grid.js` 의 내보내는 함수(`blockedCells`·`packLayout`·`findPath`·`corners`·`nearestFree`·`useSpots`), wander·pets 에 `levels`·`gates` 없음·`findPath` 씀, `lounge-edit.js` 의 포인터·키보드·`/room/layout`, 옮기기 띠 단추·aria-label, `.lounge-bad`·`.lounge-editing` CSS, `USES` 에 미정 60 가구·자세가 그릴 수 있는 것(`BODY_POSES` 의 이름 또는 서기 `standing`·`front`), 쓰는 중 움직임 가구에 `anim`, `ROOM_SECTIONS` 넷·러그는 바닥, 새 가구 그림 10종 |
| Unit | room_layout (8차 3단계) | `tests/unit/test_room_layout.py` | (더함) `turned`: 앞은 그대로·오른쪽·왼쪽은 가로·세로 바뀜 |
| Block | B21 room (8차 3단계) | `tests/block/test_b21_room.py` | (더함) 소파를 오른쪽으로 돌려 저장하면 decor 의 facing·w·d 가 바뀜, facing 없이 옮기면 방향 그대로, `sides` 없는 가구 돌리기 400, 이상한 방향 400, 돌린 크기로 바닥 밖 400·그대로 둔 것과 겹침 409, 넣어 두면 front 로·꺼내면 앞모습 자리 |
| Block | B2 db (8차 3단계) | `tests/block/test_b2_db.py` | (더함) 판 15 → 16: 있던 가구 줄 facing 'front', 자리 그대로 |
| Block | B9 web (8차 3단계) | `tests/block/test_b9_web.py` | (더함) PUT `/room/layout` 의 facing 이 글자가 아니면 400, 돌린 응답 decor, 보드 응답 decor 의 facing |
| Unit | assets (9차 고침) | `tests/unit/test_assets.py` (새) | 같은 내용이면 같은 판, 파일 하나 내용이 바뀌거나 파일이 늘면 판이 바뀜, 12자 16진수 |
| Block | B9 web (9차 고침) | `tests/block/test_b9_assets.py` (새) | 페이지(로그인·교실)의 CSS·JS 주소가 `/static/v/<판>/` 로 시작, 그 주소는 200·`immutable`, 다른 판 번호도 지금 파일, 없는 파일 404, 예전 `/static/<file>` 은 200·`no-cache`, 템플릿에 `url_for('static'` 이 남지 않음 |
| Block | B9 web (9차 고침 4) | `tests/block/test_b9_web.py` (더함) | `/api/` 4xx·5xx 응답이면 WARNING 기록에 방법·경로·상태가 남고 본문은 없음, 200 이면 기록 없음 |
| Unit | B9 web (9차 고침 5) | `tests/unit/test_method_override.py` (새) | `MethodOverride`: POST + `/api/` + PATCH·PUT·DELETE(소문자도) → 그 방식, GET·HEAD·다른 값·헤더 없음·`/api/` 밖·POST 가 아닌 요청 → 그대로 |
| Block | B9 web (9차 고침 5) | `tests/block/test_b9_web.py` (더함) | POST + 헤더 PATCH 로 `/api/sprints/<id>` 종료일이 바뀜(PATCH 와 같은 응답), 헤더 DELETE 로 쪽지 지우기, 헤더 GET 은 무시돼 405, CSRF 헤더 없으면 지금처럼 403 |
| Block | B10 frontend (9차 고침 5) | `tests/block/test_b10_round11.py` (더함) | `api.js` 가 PATCH·PUT·DELETE 를 POST + `X-HTTP-Method-Override` 로 보냄 |
| Block | B20 shop (10차) | `tests/block/test_b20_shop.py` (더함) | 신년 시즌: 12-25 진열 안 됨·12-26·01-01·02-14 진열·02-15 안 됨, 12-26·12-31 에는 크리스마스와 신년 상품이 함께 진열되고 응답 `season` 은 크리스마스, 01-01 은 신년, 신년 14개·일반 새 21개가 칸별로(옷 2·모자 2·… / 마실 것 3·…), 대표 가격(후드티 7·왕관 56·커피 4), 새 가격으로 사면 그만큼 빠짐, 새 가구 크기 = 그림 크기(지금 시험이 덮음) |
| Block | B10 frontend (10차) | `tests/block/test_b10_round12.py` (새) | node(PATH 에 없으면 venv 의 playwright 에 딸린 node, 둘 다 없으면 실패)로 `shop-room.js` 의 `shelfPage`·`roomOrder`(시즌 → 가구 → 바닥·러그 → 벽)(28개 → 1쪽, 29개 → 2쪽·둘째 쪽 1개, 넘는 쪽은 마지막 쪽, 빈 목록 1쪽)·`doneWeeks`(7일째 1주차·8일째 2주차, 최근 주차 먼저, 빈 주차 없음, 시작 전·시각 없음 1주차, 종료일 뒤 마지막 주차) 실행, shop.html 에 `#shelf-prev`·`#shelf-next`·`#shelf-page`, shop.css 7열·768px 이하 4열·빈칸 자리, `SEASON_ICONS` 에 newyear, 새 상품 id 가 모두 그림 표에(지금 그림 표 시험이 덮음) |
| Block | B10 frontend (9차 고침 4) | `tests/block/test_b10_round11.py` (더함) | `api.js` 가 JSON error 없는 실패에 HTTP 코드를 넣은 문구, fetch 실패에 연결 문구 |
| Block | B20 shop (8차 3단계) | `tests/block/test_b20_shop.py` | (더함) `sides` 는 가구에만, 미정 62 의 4종, 옆모습 그림이 있고 그 너비 = 깊이 × 4(room-art.js 에서 읽어 비교), 가구 아닌 줄의 `sides` 는 데이터 오류 |
| Block | B10 frontend (8차 3단계) | `tests/block/test_b10_round10.py` (새) | 4종 `side` 그림(줄 너비 같음), `drawFurniture` 의 facing, `.facing-left` 의 `scaleX(-1)`, 옮기기 띠 `#lounge-edit-turn`·`R` 키·'여기서는 돌릴 수 없어요', 저장 본문에 facing, `USES` 의 `sideways` 자세가 그릴 수 있는 것 |
| Unit | B23 rewards (9차) | `tests/unit/test_rewards_rules.py` (새) | `GRADE_COINS` 가 `report.GRADE_STEPS` 의 모든 성적과 F 를 덮음, 성적이 높을수록 코인이 같거나 많음 / (고침 4) `grade_coins`: 7일은 표 값, 14일 2배, 28·35일 4배(상한), 3일 A+ 4·1일 D 1(최소 1)·F 0, .5 올림 |
| Unit | B22 ideas (9차) | `tests/unit/test_ideas_rules.py` (새) | `check_stroke`: 점 1개·501개·판 밖·소수·이상한 색·굵기 거부, 경계(0·1600·900) 받음 / `check_text`: 빈칸·공백만·101자 거부, 앞뒤 공백 제거 |
| Unit | B20 shop (9차) | `tests/unit/test_shop_rules.py` (더함) | `daily_sales`: 칸 7개마다 2~3개, 같은 날 같은 결과, 날이 바뀌면 다른 결과가 있음, 상품이 1개뿐인 칸은 1개, 진열 안 된 시즌·가격 0 은 안 고름, 모든 slot 이 한 묶음에 듦 |
| Block | B23 rewards (9차) | `tests/block/test_b23_rewards.py` (새) | 출석: 같은 날 두 번 1개·다음 날 또 1개·설정 시간대 날짜 / 성적: 종료일 다음 날 완료한 사람만 성적 코인·두 번 불러도 한 번·나중에 완료를 더해도 굳은 성적 그대로·F 는 장부 줄 없음·일 0개 스프린트는 없음·REWARD_FROM 이전 종료는 없음·내보내진 완료자도 받음·두 사람이 열어도 sprint_results 한 줄·교실을 없앤 뒤 같은 id 를 다시 받은 스프린트도 성적 코인을 받음 / `/api/me/check-in` 응답 gains·coins, 로그인 안 하면 401, CSRF 헤더 없으면 403 |
| Block | B23 rewards (9차 고침 4) | `tests/block/test_b23_rewards.py` (더함) | 10일 스프린트 A+ 는 14코인·gain 에 days, 굳힌 뒤 종료일을 바꿔도 다른 사람도 같은 코인 / B2: 판 17 → 18 에 `sprint_results.days` 칸 |
| Block | B22 ideas (9차) | `tests/block/test_b22_ideas.py` (새) | 참여자 선·글 쓰기·목록(mine)·옮기기·고치기(선 고치기 400)·지우기(남의 것도, 지운 사람·시각 남음)·모두 지우기(담당자·관리자만, 참여자 403)·다른 교실·안 참여 403·관리자 비참여 교실은 보기만(쓰기 403)·2000개 넘으면 400·바꿀 때마다 board_version 오름·API 의 400(이상한 kind·점)·404 |
| Block | B11 memos (9차) | `tests/block/test_b11_memos.py` (더함) | 옮긴 메모·새 메모가 목록 끝(맨 위), 예전 순서는 그대로 |
| Block | B5 sprints (9차) | `tests/block/test_b5_sprints.py` (더함) | 다음 스프린트를 미리 만들면 앞 것 `end_editable` false·`editable` true, 마지막 것 true, PATCH 응답에도 |
| Block | B2 db (9차) | `tests/block/test_b2_db.py` (더함) | 판 16 → 17: 장부 줄 그대로(reason·amount·task_id·item_id), 새 reason 들어감, 같은 ref 두 번은 UNIQUE, memos.stack = id, sprint_results·idea_items 표 있음 |
| Block | B10 frontend (9차) | `tests/block/test_b10_round11.py` (새) | `initTopbar` 가 check-in 을 부르고 gains 알림, `.shelf-card.owned` 흑백·체크 아이콘, `placeMemos` 번호순 정렬 없음·`.memo-list` 여백, `manage.js` 가 `end_editable` 로 칸을 그림, `#wb-flip` 버튼(aria-pressed·aria-label, 그림·노란 배경 없음, 보드 높이 전체)·`board-flip.js` 의 reduced-motion·inert·키보드 click 만 뒤집기, 아이디어판 도구 단추 aria·`imageSmoothingEnabled = false`·인라인 스타일 없음 |
| Block | B10 frontend | `tests/block/test_b10_frontend.py`·`test_b10_round5*.py` | (바꿈) 예전 CSS 도형 자국·이펙트 두 자리(`a`·`b`)·음표 일할 때만을 단언하던 시험은 F72~F74 모양으로 |
- 수동 확인(PROGRESS.md 에 결과 기록): 1440px·390px 화면, 마우스·터치 드래그, 완료 결과 창·취소, 쓰레기통 드래그, 두 브라우저 동시 반영, 캐릭터 두 자세, 터널 주소로 LTE 접속.
- 5차 화면 확인(Playwright, PROGRESS.md 에 기록): 눈사람과 문 상자가 1920·1440·1280·1024·768·390 에서 겹치지 않음, 매점 창구·설비 1440·390, 진열대 순서·탭, 책상 물건 크기, 모니터 다섯 종류 위 topper, 자국 21종 미리보기, 갸웃 확대 캡처.
- 8차 1단계 화면 확인(Playwright, PROGRESS.md 에 기록): 옷 21종 × 앞·옆·뒤·걷기·앉기(바꾸기 전·후), 같은 옷 × 색 셋, 모자 21종 × 앞·옆·뒤, 이펙트 21종 × 서 있기·일하기, 걷는 중 자국, 책상 확대(모니터 다섯 × 장식, 책상 옆 가구), 매점 책상·입는 칸·교실 칸 1440·390, 내 캐릭터 색 견본 1440·390.
- 8차 2단계 화면 확인(Playwright, PROGRESS.md 에 기록): 1440 에서 옮기기 모드(끌기·화살표·겹침 빨간 테두리·저장·취소), 두 브라우저에서 저장 뒤 같은 자리, 사람·동물 30초 걷기 동안 발 자리가 가구 칸 안에 들어가지 않음(스크립트로 재어 0 건), 가구마다 쓰는 모습, 새 가구 10종, 꾸미기 창·매점 바닥·벽 묶음 1440·390, 390 접은 쉼터와 막힌 단추. JS 길 찾기는 자동 시험 대신 화면 스크립트에서 `findPath` 를 불러 막힌 칸을 지나지 않는지 몇 가지 바닥으로 확인한다(위 'JS 자동 시험' 결정 그대로).
- 8차 3단계 화면 확인(Playwright, PROGRESS.md 에 기록): 1440 옮기기 모드에서 4종 × 앞·오른쪽·왼쪽(단추·R 키), 막힌 자리에서 돌리기 안내, 저장 뒤 다른 사람 화면에 같은 방향, 소파를 TV 쪽으로 돌려 사람이 옆으로 앉는 모습·고양이, 돌린 가구 칸을 30초 걷기 동안 지나지 않음, 390 접은 쉼터에 돌린 가구.
- 9차 화면 확인(Playwright, PROGRESS.md 에 기록): 1440·390 에서 — 메모 네 모서리·가운데에 놓고 9점 누르기(그 메모가 잡힘)·겹친 메모 옮기면 위로, 관리 화면 두 스프린트(앞 줄에 칸 없음)·마지막 종료일 저장 후 교실 D-day, 매점 칸마다 할인 테두리·가진 카드 회색, 화면을 열 때 출석 알림·성적 알림(종료일을 어제로 둔 임시 DB), 화이트보드 끌어 뒤집기(반 넘게·반 안 되게)·손잡이 누르기·되돌아오기·움직임 줄이기, 펜·지우개·글·되돌리기·모두 지우기, 두 브라우저에서 3초 안에 보임. 실제 DB 복사본으로 메모 덮임 다시 재기(0 건).
- 7차 화면 확인(Playwright, PROGRESS.md 에 기록): 이펙트 21종 × 서 있기·일하기 확대(바꾸기 전·후 나란히), 걷는 중 자국 21종·잔상 확대, 교실·매점 카드·꾸미기 미리보기에서 이펙트가 잘리지 않음, 1440·390.
- 6차 화면 확인(Playwright, PROGRESS.md 에 기록): 물건을 다 놓은 책상(모니터 1대·2대) 1440·390, 피규어·인형 확대, 사기 창(살 수 있음·모자람), 내 정보 1440·390(보기·한 줄 고치기·틀린 비밀번호 오류).
- JS 자동 시험은 이번에 두지 않는다(게이트가 Python·C 만 돌리고 Node 의존성을 늘리지 않기 위해). 드래그 판정처럼 계산이 있는 JS 는 작은 순수 함수로 나눠 두어 나중에 시험을 붙일 수 있게 한다.

## 8. 고려했지만 택하지 않은 대안
- **가격 배율을 코드에 두기** (10차 F104): 상품 파일의 가격과 실제 파는 값이 달라 다음에 상품을 더할 때 헷갈린다. 파일 값을 바꾼다.
- **진열대를 가로로 밀어 넘기기(스크롤)** (10차 F100): 사용자가 화살표를 원했고, 끝이 어디인지·몇 쪽인지 보이지 않는다.
- **완료 주차를 서버가 계산** (10차 F101): 응답 모양이 바뀌고, 쓰는 사람이 모두 한국 시간이라 화면 계산과 결과가 같다.
- **길마다 POST 로 옮기기** (9차 고침 5): 라우트 24개와 화면 호출·시험을 모두 고쳐야 하고, 주소가 겹치는 길(`POST /api/memos/<id>` 등)은 새 주소가 필요하다. 미들웨어 하나로 같은 효과. **종료일 저장만 POST 로**: 할 일 고치기·메모 옮기기 등 같은 네트워크에서 막힌 다른 기능이 남는다.
- **정적 파일 주소에 `?v=` 붙이기** (9차 고침): 템플릿이 거는 파일만 바뀌고 JS 모듈 안의 상대 import(`./api.js`)는 `?v=` 없이 풀려 예전 모듈이 남는다. 경로에 판을 넣으면 상대 주소가 모두 따라온다. **Cloudflare 캐시 규칙만 바꾸기**: 브라우저에 이미 든 예전 파일은 못 고치고, 설정이 코드 밖에 있어 다시 어긋나기 쉽다.
- **교실 전체(책상 사이)에 가구 놓기** (8차 F87): 책상 자리는 참여자 수·화면 너비에 따라 바뀌어, 저장한 자리가 책상과 겹칠 때마다 밀어내야 한다. 2026-12-13 사용자 결정으로 쉼터 바닥 안으로.
- **쉼터 칸을 화면 너비에 맞춰 늘이고 줄이기(가구도 함께 작아짐)** (8차 F87): 폰에서는 가구가 사람보다 훨씬 작아진다. 넓은 화면은 64rem 고정, 좁은 화면은 순서대로 접는 쪽을 택했다.
- **자리를 화면마다 따로 기억(localStorage)** (8차 F87): 교실 사람 모두에게 같은 자리라는 요구와 맞지 않는다. 서버에 저장한다.
- **가구 쉼터 줄·틈 규칙을 고쳐 쓰기** (8차 F88): 줄 규칙은 가구가 한 줄로 설 때만 맞고, 자유 배치에서는 가구 깊이와 앞뒤를 알 수 없다. 칸 바닥 + A* 를 택했다.
- **옮길 때마다 바로 저장(끌어 놓을 때마다 PATCH)** (8차 F87): 여러 개를 옮기는 동안 남의 화면에서 가구가 뚝뚝 바뀌고, 중간 모습에서 겹침 검사가 걸린다. 모아서 `저장` 한 번.
- **옷마다 몸 전체 그림을 자세별로 따로 그리기** (8차 F78): 자세 17개 × 옷 21벌을 손으로 그려야 해 늘 어긋난다. 칸 규칙(몸·다리 칸 다시 칠하기) + 몸 밖 덧그림이면 자세가 늘어도 옷은 그대로 맞는다.
- **옷 색을 매점에서 색별 상품(variants)으로** (8차 F79): 옷 색은 이미 자유롭게 고를 수 있어 같은 옷을 색마다 사게 하면 겹친다. 명암을 늘리고 자주 쓰는 색 견본을 두는 쪽을 택했다.
- **꼬마전구 그림 하나를 모니터 너비로 늘이기(CSS 비율 무시)** (6차 F70): 도트가 가로로 퍼져 뭉개진다. 4칸 무늬를 모니터 칸 수만큼 되풀이해 그리는 쪽을 택했다.
- **내 교실 물건을 매점 `교실` 칸에 '가짐' 표시로만** (6차 F71): 교실 상품은 교실마다 또 살 수 있어 '가짐' 이 맞지 않고, 놓임/넣어 둠과 넣어 두기를 할 곳이 없다. 내 캐릭터의 탭으로 모았다.
- **자국·이펙트를 canvas 입자 엔진으로** (7차 F72·F74): 더 부드럽지만 교실·복도·매점의 사람 층(DOM·SVG)과 그리기 방식이 둘로 갈리고, 사람마다 canvas 를 두거나 화면 전체 canvas 와 좌표를 맞춰야 한다. 지금처럼 DOM 요소 + CSS 애니메이션(`steps()`)으로 하고 자리·방향만 JS 가 정한다.
- **입자를 JS 로 프레임마다 움직이기** (7차): 사람 20명 × 자국 10개를 매 프레임 옮기면 휴대폰에서 무겁다. 처음 자리와 흩날림 값만 JS 가 넣고 움직임은 CSS 가 한다.
- **발자국 모양을 남기고 크기만 키우기** (7차 F72): 사용자가 발자국일 필요 없다고 했고, 21종이 모두 발밑 도장이라 비슷해 보이는 게 문제였다.
- **잔상을 하늘빛으로 물들이기** (7차 추가 F76): 시험 화면에서 CSS 필터(sepia·hue-rotate)로 물들인 복사본은 탁한 회색으로 보였다. 제 색 그대로의 반투명 복사본을 택했다.
- **책상 물건을 다시 일괄 비율로(60% → 80%)** (6차 F66): 컵은 맞아도 스탠드·트리는 여전히 작다. 물건마다 실제 높이가 달라 표로 정하는 쪽을 택했다.
- **내 정보를 모달 창으로 고치기** (6차 F69): 창을 하나 더 열면 '복잡하다'는 느낌이 남는다. 줄 안에서 바로 고치는 쪽이 짧다.
- **눈사람을 문보다 앞(z-index 위)에 그리기** (5차 F57): 겹침은 그대로 남고 문 손잡이·창을 가린다. 계단 칸을 넓혀 자리를 주는 쪽을 택했다.
- **매대를 가게 밖에 그대로 두고 아주머니만 창 안으로** (5차 F58): 가게 앞 바닥이 테이블·사람과 겹쳐 좁은 화면에서 붐빈다(4차 남은 문제). 매대를 창 안 아랫부분에 넣으면 바닥이 비고 실제 학교 매점 창구 모양과도 맞다.
- **React/Vue SPA + 별도 backend(8006)**: 빌드 도구·Node 의존성이 생기고 터널 주소가 둘이 된다. 화면이 몇 개뿐이라 템플릿 + 순수 JS 로 충분.
- **WebSocket/SSE 실시간**: waitress 가 장시간 연결에 약하고 터널 재연결 처리까지 필요. 3초 버전 폴링이 단순하고 요구(몇 초 안 반영)를 만족.
- **SQLAlchemy ORM·Flask-Login·Flask-WTF**: 표가 적고 권한 검사를 도메인 블록에 두려는 구조에서 얻는 것이 적어 의존성만 늘어남. 세션 + 헤더 CSRF 로 충분.
- **드래그 라이브러리(SortableJS)**: 칸·줄·쓰레기통·완료 창 같은 판정이 많아 결국 직접 다뤄야 하고, 외부 파일 하나가 는다.
- **스프린트 마감 때 보드 전체를 JSON 사진으로 저장**: 이력과 따로 놀고 사진 형식이 바뀌면 지난 보드를 못 그린다. 일 자체를 남기고 이월은 복사·연결로 처리.
- **이미지 원본 그대로 저장**: 메타데이터(위치 정보)·악성 파일 위험. 다시 그려 PNG 로 저장.
- **메모를 완전 익명(작성자 id 를 DB 에도 안 남김)**: "내 메모 떼기"가 안 되고 악용 시 추적도 못 한다. 화면·API 에는 작성자를 내보내지 않는 것으로 익명성을 지키고, DB 의 작성자 id 는 권한 판정에만 쓴다 (FEATURES 미정 8에서 확인).
- **메모를 할 일 포스트잇과 같은 표(tasks)에**: 상태·스프린트·이력 규칙이 모두 달라 조건문만 늘어난다. 따로 둔다.
- **서버에서 PDF 만들기(WeasyPrint 등)**: 시스템 라이브러리 의존이 크고 한글 글꼴 설정이 따로 필요하다. 브라우저 인쇄의 'PDF 로 저장'으로 충분.
- **할 일에 '종류' 칸 추가**: 분류는 정확해지지만 등록 화면·DB·회의록 파서까지 바뀐다. 이번에는 낱말 규칙 + 선택적 LLM (FEATURES 미정 10).
- **LLM 총평 저장(캐시)**: 표가 하나 늘고 무효화 규칙이 필요하다. 누를 때만 새로 만든다 (FEATURES 미정 11).
- **화면 전체를 canvas 하나에 게임처럼 그리기**: 진짜 도트 게임 느낌은 강하지만 글 선택·접근성(스크린 리더)·폼 입력·반응형을 다 새로 만들어야 한다. DOM + CSS + 픽셀 SVG 로 도트풍만 입힌다.
- **캐릭터를 PNG 스프라이트 시트로**: 색 3가지·소품 조합마다 그림이 필요하다. 픽셀 지도를 코드로 칠하면 지금 데이터 그대로 쓸 수 있다.
- **서버가 '누가 가져갔다' 사건을 따로 보내기(SSE 등)**: 지금 폴링 구조로도 이전·새 보드를 비교하면 같은 정보를 얻는다. 화면만 바꾼다.
- **초대 링크(주소에 코드)**: 2026-12-07 에는 뺐지만 2026-12-10 오픈 리뷰 요청으로 F33 에서 더한다. 링크를 열기만 해서는 참여되지 않게(메신저 미리보기 로봇) 확인 화면을 둔다.
- **쪽지 대신 실시간 채팅** (F27): 요청자도 '이 감성에 안 맞는다'고 했고 폴링 구조에서 채팅은 끊겨 보인다. 쪽지는 15초 폴링이면 충분.
- **로컬 모델(Ollama 등)로 AI 돌리기·사진에서 할 일** (F32): 2026-12-10 사용자 결정으로 이번에 빼고 먼저 feasibility(`TeamOffice/localLlmFeasibility`)를 본다(속도·한국어 정확도·터널 100초 제한).
- **메일 인증 링크로 가입 확인** (F26): 주소가 진짜인지 확인되지만 가입이 한 단계 늘고 메일 설정이 없으면 가입을 못 한다. 이번에는 주소만 받는다.
- **초대 코드를 해시로만 저장**: 담당자가 코드를 다시 볼 수 없어 새로 만들어야 한다. 코드는 교실 참여 권한일 뿐 비밀번호가 아니라 원문으로 두고 틀림 잠금으로 막는다.
- **복도 사람들의 자리를 서버로 맞추기(위치 주고받기)**: 걷는 동안 0.5초 단위로 위치를 주고받아야 하고 폴링 3초로는 끊겨 보인다. 서버는 누가 있는지만 알고 움직임은 화면마다 그린다 (FEATURES 미정 18).
- **상품을 DB 표로 두고 관리자 화면에서 고치기** (F35): 그림은 어차피 코드(픽셀 지도)에 있어 상품만 DB 에 있으면 그림 없는 상품이 생긴다. 데이터 파일 + Block 시험으로 id 와 그림을 맞춘다.
- **옷을 자세마다 픽셀 지도로 따로 그리기** (F37): 옷 7 × 자세 6 이 넘는 그림이 필요하다. 몸 칸 다시 칠하기 규칙 + 작은 덧그림으로 한 번에 입힌다.
- **정해진 색 팔레트** (F34, ASSETS): 도트 느낌은 더 맞지만 지금 쓰는 자유 색 고르기를 빼앗는다 (미정 30).
- **할인을 서버가 매일 표에 적기**: 자정 작업(스케줄러)이 필요하다. 날짜 씨앗 순수 함수면 저장 없이 모두 같은 결과.
- **교실 상품을 산 사람 소유로(캐릭터처럼)** (F40): 산 사람이 교실을 떠나면 물건이 사라지고, 담당자가 치울 수 없다. 교실 것으로 두고 산 사람만 기록한다 (미정 33).
- **가구 자리를 끌어서 정하기** (F42): 자리 저장·겹침 검사·좁은 화면 다시 맞추기가 필요하다. 쉼터 띠에 정해진 순서로 세운다 (미정 35).
- **동물 자리를 서버로 맞추기**: 사람 돌아다니기와 같은 까닭(폴링 3초로는 끊겨 보임)으로 화면마다 따로 정한다 (미정 38).
- **교실 벽에 창문 자리를 새로 내기** (ASSETS 창문 풍경): 화이트보드·메모판 배치를 바꿔야 해 이번에 뺀다 (미정 37).
- **애완동물을 '지금 교실을 보고 있는 사람' 것만 그리기** (F54): 사람이 접속해 있을 때만 동물이 보여 실제로 따라다니는 느낌은 강하지만, 교실 화면은 접속과 상관없이 모든 참여자를 그리므로 동물만 들쭉날쭉해진다. 캐릭터처럼 늘 그린다 (미정 42).
- **청소부를 서버 사건으로 보내기** (F47): 폴링 구조에서 `trash_emptied_at` 비교로 같은 정보를 얻는다(F22 와 같은 까닭).
- **성적 도장을 사람마다** (F48): 미정 41.
- **0.0.0.0 으로 열고 공유기 포트포워딩**: 사용자 결정(2026-12-04)으로 Cloudflare Tunnel. 서버는 127.0.0.1 에만 묶어 터널 외 경로를 막는다.
- **왼쪽 보기 그림을 따로 그리기** (F92): 손으로 그리면 빛 방향 등을 맞출 수 있지만 그림이 두 배다. 픽셀 그림이라 거울 뒤집기로 충분하다 (미정 63).
- **네 방향(뒷모습 포함)** (F92): 뒷모습 그림과 등 돌린 채 쓰는 모습이 더 필요하다. 이번에는 앞·옆 셋만.
- **CSS 로 그림 돌리기(rotate)** (F92): 정면 그림을 90도 돌리면 옆모습이 아니라 누운 그림이 된다.

- **성적 보상을 새 스프린트 만들 때 주기** (F93): 담당자가 새 스프린트를 안 만들면 영영 안 준다. 사용자 결정(2026-12-21)으로 종료일이 지나면 자동.
- **성적 보상을 서버 예약 작업(자정)으로 주기** (F93·F94): 서버 하나·스케줄러 없는 구조에 예약 작업과 실패 다시 하기가 더 든다. 화면을 열 때(check-in) 굳히면 같은 결과에 사람마다 알림도 자연히 붙는다.
- **출석을 로그인할 때만** (F94): 세션이 오래 살아 있어 로그인을 매일 하지 않는다. 화면을 열 때로.
- **메모를 모서리 끝까지 못 가게 자리 계산에서 막기** (F97): 줄·단추 위치가 화면 너비마다 달라 계산이 얽힌다. 놓을 칸 자체를 CSS 여백으로 비키는 편이 단순하다.
- **메모 쌓는 순서를 화면마다 따로(누른 것만 위로)** (F97): 다른 사람 화면에서는 여전히 아래에 깔려 같은 문제가 남는다. 서버 `stack` 으로 모두 같은 순서.
- **아이디어판을 그림 파일(PNG) 하나로 저장** (F99): 두 사람이 동시에 그리면 나중에 올린 그림이 앞 그림을 덮는다. 선·글을 하나씩 따로 저장하면 더해지기만 해서 겹쳐 써도 잃지 않는다.
- **아이디어판을 스프린트마다** (F99): 사용자 결정(2026-12-21)으로 교실마다 하나.
- **아이디어판 실시간(WebSocket)** (F99): 추가 서버·연결 관리가 든다. 지금 보드처럼 3초 폴링.

## 9. ⚠️ 추가 서버 (3000번대)
- `cloudflared` 는 밖으로 나가는 연결만 하는 클라이언트라 포트를 열지 않는다.
- 없음 (2026-12-10 설계 초안의 Ollama 는 로컬 모델을 이번에 빼면서 지웠다)
