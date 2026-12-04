# sprintBoard — 진행 상황

> 다른 AI·개발자가 이 파일만 읽고 이어서 작업할 수 있게 유지한다. 작업할 때마다 갱신한다.

## 현재 상태
- 단계: 완료 — 실사용 전 (외부 터널 접속은 아직 확인 못 함) <!-- 설계 중 | 승인 대기 | 구현 중 | 완료 | 보류 -->
- 마지막 갱신: 2026-12-04
- 요약: 설계(재승인 bf3c17eb1c94d346)대로 B1~B11 구현, 게이트(환경변수·ruff·중복·Unit 85·Block 90) 통과, 헤드리스 Chromium 으로 화면 확인

## 기능 진행
| ID | 기능 | 상태 | 비고 |
|---|---|---|---|
| F1 | 계정 | 완료 | `src/accounts.py`, 첫 관리자 `python -m src.manage create-admin` |
| F2 | 캐릭터 | 완료 | 프리셋 8종·색·소품, 사진 얼굴(256px PNG 로 다시 저장) |
| F3 | 프로젝트 사무실 | 완료 | 사무실·교실 테마, 로비는 방 문 카드 |
| F4 | 참여 승인 | 완료 | 미승인은 페이지는 로비로, API 는 403 |
| F5 | 스프린트 | 완료 | 시작일 자동, 이월(복사 + carried_to/from), 지난 스프린트 읽기 전용 |
| F6 | D-day | 완료 | `D-8` / `D-DAY` / `D+2`, 기준 시간대 SPRINTBOARD_TZ |
| F7 | 화이트보드 | 완료 | 네 칸, 해야할일 우선순위 3줄, 진행중 참여자별 줄 |
| F8 | 직접 등록 | 완료 | requester = 등록자 |
| F9 | 회의록 등록 | 완료 | 규칙 파서 + (키 있으면) Claude 구조화 출력, 실패 시 규칙으로 대체 |
| F10 | 이동·이력 | 완료 | Pointer Events 드래그(터치는 길게 누르기), 버전 충돌 409 |
| F11 | 진행중 담당 | 완료 | 기본 = 옮긴 사람, 줄에 놓으면 그 사람 |
| F12 | 완료 결과 | 완료 | 결과 창 필수, 완료자·시각 저장 |
| F13 | 쓰레기통 | 완료 | 버린 사람·시각·이유, 되살리기 |
| F14 | 진행률 | 완료 | 완료·검증중·진행중 구간 막대 |
| F15 | 캐릭터 상태 | 완료 | 서서 뒷모습(보드 보기)·앉아서 노트북(타자) |
| F16 | 함께 쓰기 | 완료 | 3초 버전 폴링, 탭이 안 보이면 멈춤 |
| F17 | 외부 접속 | 구현 완료·실접속 미확인 | `tunnel.sh` (토큰 있으면 고정, 없으면 임시 주소) |
| F18 | 귀여운 화면 | 완료 | 1440px·390px 확인 |
| F19 | 메모판 | 완료 | 익명 기본, 쓴 사람·담당자·관리자만 떼기, 50장 상한 |

## 테스트 결과 (최근)
| 구분 | 명령 | 결과 | 일시 |
|---|---|---|---|
| 게이트 | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block 모두 PASS | 2026-12-04 |
| Unit | `.venv/bin/python -m pytest tests/unit` | 85 passed | 2026-12-04 |
| Block | `.venv/bin/python -m pytest tests/block` | 90 passed | 2026-12-04 |
| 화면 | 스크래치 스크립트(Playwright + headless Chromium, 임시 DB·waitress) | 로그인·로비·사무실(1440·390px)·드래그(해야할일→다른 사람 진행중 줄, 검증중→완료+결과 창)·상세·회의록·메모·쓰레기통·내 캐릭터·담당자 관리·관리자 화면, JS 오류 없음 | 2026-12-04 |

수동 확인 못 한 것: 실제 휴대폰 터치 드래그(390px 화면은 헤드리스로만 봄), 두 브라우저 동시 반영(폴링 코드·버전 증가는 Block 시험으로만), Cloudflare 터널로 외부(LTE) 접속, 실제 Anthropic API 호출(가짜 client 로만 시험).

## 결정 사항·변경 이력
- 2026-12-04: 요청 폴더 생성
- 2026-12-04: 사용자 결정 — 새 프로젝트 TeamOffice, r2p main 브랜치, upstream 없음, 외부 접속 Cloudflare Tunnel, 회의록 파싱 규칙 기반 + LLM 선택
- 2026-12-04: 설계 작성, 미정 7개(FEATURES.md "가정·미정 사항")는 기본값으로 적고 승인 때 확인 요청
- 2026-12-04: 사용자 추가 요청 — 화이트보드 옆 익명 메모판(F19, 블록 B11 memos). 미정 8(익명성: DB 에 작성자 id 저장 여부)·9(메모 수명·50장 상한) 추가
- 2026-12-04: 설계 승인(a3f17155cb41fc51) 후 구현 전 점검에서 공개 함수 7개(create_task·edit_task·create_sprint·admin_update_user·update_project·commit_minutes·post_memo)의 인자가 ruff max-args 5 를 넘는 것을 발견 → 입력을 dataclass(src/models.py)로 묶도록 DESIGN.md 정정, 재승인(bf3c17eb1c94d346)
- 2026-12-04: 미정 1~9 는 사용자가 승인하면서 설계 기본값 그대로 진행 (누구나 가입, 관리자만 방 생성, 참여자 누구나 이동, 역방향 허용, Anthropic `claude-haiku-5-5`, 메모 DB 에 작성자 id 보관·화면에는 비노출 등)
- 2026-12-04 구현 중 설계에 덧붙인 작은 것 (공개 인터페이스 추가, 기존 계약 변경 없음):
  - `characters.clear_upload` — 사진 얼굴을 빼고 프리셋 얼굴로 돌아가기 (`DELETE /api/me/character/image`)
  - `board.empty_board` — 스프린트가 아직 없는 방의 보드 응답 (캐릭터·메모판은 보이게)
  - `projects.shares_project` — 업로드 얼굴을 같은 방 사람에게만 보여 주는 판정
  - `create_sprint` 는 종료일이 오늘보다 이전이면 거부 (`today` 인자의 쓰임)
  - 라우트 파일: 설계의 pages·api·admin_api 에 `routes/account_api.py`(계정·내 캐릭터·아바타)와 `routes/common.py`(공용) 추가, JS 는 `auth·lobby·me·admin.js` 추가
- 화면 확인 중 고친 것: `[hidden]` 이 `.btn`·`.badge` 의 display 규칙에 지던 문제(전역 `[hidden]{display:none!important}`), 이름표 아바타 크기, 책상 아래로 이름표 이동, 좁은 화면 머리 막대 줄바꿈
- 개발 도구: `.venv` 에 pytest·ruff·pylint·fonttools·brotli(글꼴 줄이기)·playwright(화면 확인) 설치. requirements.txt 에는 실행 의존성만.

## 다음에 할 일
- [ ] 사용자: `.env` 에 `FLASK_SECRET_KEY` 넣기, (선택) `ANTHROPIC_API_KEY`·`CLOUDFLARE_TUNNEL_TOKEN`, 외부 공개 시 `SPRINTBOARD_COOKIE_SECURE=true`
- [ ] 사용자: `cloudflared` 설치 후 `./tunnel.sh` 로 외부 접속 확인 (F17 실확인)
- [ ] 실제 휴대폰에서 길게 눌러 끌기 확인
- [ ] (선택) 서비스로 상시 실행하려면 systemd 유닛 — 범위 밖이라 필요하면 요청

## 알려진 문제·주의사항
- 임시 터널 주소(trycloudflare.com)는 켤 때마다 바뀐다. 고정 주소는 Cloudflare 에 연결된 도메인이 필요하다.
- `SPRINTBOARD_COOKIE_SECURE=true` 이면 http://localhost 로는 로그인 쿠키가 안 남는다 (터널 HTTPS 주소로 접속).
- 메모 익명성: 화면·API 에는 작성자가 없지만 DB(`memos.author_id`)에는 남는다 (FEATURES 미정 8, 떼기 권한 때문).
- 폴링은 3초마다 버전만 묻고, 바뀌었을 때만 보드 전체를 받는다.
