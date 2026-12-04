# sprintBoard — 진행 상황

> 다른 AI·개발자가 이 파일만 읽고 이어서 작업할 수 있게 유지한다. 작업할 때마다 갱신한다.

## 현재 상태
- 단계: 승인 대기 <!-- 설계 중 | 승인 대기 | 구현 중 | 완료 | 보류 -->
- 마지막 갱신: 2026-12-04
- 요약: FEATURES.md(F1~F19)·DESIGN.md(B1~B11) 작성, 포트 슬롯 6(5006 사용·8006 예약), 사용자 승인 대기

## 기능 진행
| ID | 기능 | 상태 | 비고 |
|---|---|---|---|
| F1~F19 | FEATURES.md 참고 | 대기 | 승인 전 |

## 테스트 결과 (최근)
| 구분 | 명령 | 결과 | 일시 |
|---|---|---|---|
| Unit |  |  |  |
| Block |  |  |  |

## 결정 사항·변경 이력
- 2026-12-04: 요청 폴더 생성
- 2026-12-04: 사용자 결정 — 새 프로젝트 TeamOffice, r2p main 브랜치, upstream 없음, 외부 접속 Cloudflare Tunnel, 회의록 파싱 규칙 기반 + LLM 선택
- 2026-12-04: 설계 작성, 미정 7개(FEATURES.md "가정·미정 사항")는 기본값으로 적고 승인 때 확인 요청
- 2026-12-04: 사용자 추가 요청 — 화이트보드 옆 익명 메모판(F19, 블록 B11 memos). 미정 8(익명성: DB 에 작성자 id 저장 여부)·9(메모 수명·50장 상한) 추가

- 2026-12-04: 설계 승인(a3f17155cb41fc51) 후 구현 전 점검에서 공개 함수 7개(create_task·edit_task·create_sprint·admin_update_user·update_project·commit_minutes·post_memo)의 인자가 ruff max-args 5 를 넘는 것을 발견 → 입력을 dataclass(src/models.py)로 묶도록 DESIGN.md 정정, 재승인 대기

## 다음에 할 일
- [x] FEATURES.md, DESIGN.md 작성 후 사용자 승인 요청
- [ ] 승인 후 B1→B2→B3~B8·B11→B9→B10 순서로 구현·시험

## 알려진 문제·주의사항
