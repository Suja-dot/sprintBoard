# sprintBoard — 진행 상황

> 다른 AI·개발자가 이 파일만 읽고 이어서 작업할 수 있게 유지한다. 작업할 때마다 갱신한다.

## 현재 상태
- 단계: 승인 대기 — 9차 피드백(2026-12-21, F93~F99 설계: 스프린트 성적 보상·출석 코인·할인 칸마다·산 물건 회색·메모 옮기기 고침(원인: 블라인드 줄·메모 쓰기 단추가 모서리 메모를 덮음, 번호순으로 깔린 메모)·종료일 고침(원인: 미리 만든 다음 스프린트가 있으면 앞 스프린트 저장을 서버가 거절)·화이트보드 뒤집기와 아이디어판, DB 판 17). 그 전: 완료 — 8차 3단계(2026-12-13, 승인 141a3ce6dedba22c, F92: 가구 4종(소파·안락의자·TV·피아노) 옆모습으로 돌리기 — 앞·오른쪽·왼쪽(옆모습 거울), 옮기기 모드 `돌리기` 단추·R 키, DB 판 16 `room_items.facing`, 자리 DB 함수를 `room_spots.py` 로 나눔) 구현·시험·리뷰, 커밋은 로컬과 Suja-dot/sprintBoard 에만. 그 전: 완료 — 8차 2단계(2026-12-13, 승인 0c182e887719502f, F87~F91: 쉼터 바닥 64×12칸에 가구 끌어서 놓기·참여자 누구나·가구를 통과하지 않기(칸 A*)·가구 상호작용 더·가구 10종·바닥/벽 칸 나누기, DB 판 15) 구현·시험·리뷰, 커밋은 로컬과 Suja-dot/sprintBoard 에만. 그 전: 완료 — 8차 1단계 고침(2026-12-13, 승인 7498f8ecaad88a4c, 사용자 결정: 노란 우비는 늘 노란색 고정 — `outfit-art.js` raincoat 규칙·덧그림을 고정 노랑 Y·g·y·J 로, `character.js` FIXED_COLORS 에 J 진한 겨자 #b07d12, 시험 `test_raincoat_is_always_yellow`, 게이트 통과·옷 색 보라·하늘·빨강에서 우비가 노란 것 화면 확인; FEATURES F79, DESIGN 명암·시험 계획 글 고침. 모니터 위 인형이 오른쪽 눈을 조금 가리는 것은 괜찮다고 해 자리는 그대로). 그 전: 완료 — 8차 피드백 1단계(2026-12-13, 승인 3c740694280c0c55, F78~F86: 옷 다리까지·명암·색 견본·모자·이펙트·자국·책상 물건·모니터 장식 자리·책상 옆 가구·크리스마스 상품) 구현·시험·리뷰, 커밋은 로컬과 Suja-dot/sprintBoard 에만. 모니터 위 인형(sit)이 앉은 사람 얼굴을 가리는 문제는 사용자 결정 대기(아래 '다음에 할 일'). 2단계(교실 가구 자리·충돌·상호작용·가구 더·바닥/벽 나누기)는 다음 설계. 그 전: 완료 — 7차 추가 2 재설계(2026-12-13, 승인 a52806a372a35774, F77 짧은 구간·꺾이는 곳도 걸은 거리를 이어 세기) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 7차 추가 2(2026-12-13, 승인 b1b1f80c36e41a18, F77 걸음 자국 간격 고르게) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 7차 추가 재설계(2026-12-13, 승인 8fa4956d95445482, F76 잔상이 위·아래로 걸을 때도 뒤로 밀리게: `--ghost-x`·`--ghost-y`) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 7차 추가(2026-12-13, 승인 abc74d988710a25f, F75 매점 자국 미리보기도 빨리·F76 잔상을 제 색으로) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 7차 피드백(2026-12-13, 승인 359b19cd7b2dbf41, F72 걸음 자국 흩날리기·F73 잔상 다시·F74 주변 이펙트 다시) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 6차 추가(2026-12-13, 승인 b4ebb912a14a207e, F70 포스트잇·꼬마전구 자리, F71 내 교실 물건 보기) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 6차 피드백(2026-12-13, 승인 a4b8982a4f7e5c9e, F66~F69: 책상 물건 실제 크기·피규어·인형 다시 그리기·사기 창 코인·내 정보 한 장) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 완료 — 5차 피드백(2026-12-12, 승인 d2deb0843872960d, F57~F65: 복도 눈사람 자리·매점 창구·매점 설비·진열대 순서와 탭·책상 물건 크기·모니터 위 꾸미기·상품 셋째 묶음 57개·자국 미리보기 고침·갸웃 고침) 구현·시험·리뷰, 커밋은 로컬에만(push 멈춤). 그 전: 4차 피드백(2026-12-11, F45~F56, 판 14, 승인 b0ac72c042169c5c) 완료, 커밋은 로컬에만(자동 push 멈춤, 사용자 결정 12-11). 그 전: 오픈 리뷰 1~3단계 완료 <!-- 설계 중 | 승인 대기 | 구현 중 | 완료 | 보류 -->
- 마지막 갱신: 2026-12-21
- 요약: 설계대로 B1~B21 구현(B16 은 보류), 2026-12-11 4차 피드백(판 14: 동물은 사람 것 inventory.variant·복도 신호 장소 place·browsing, 눈 대신 크리스마스 장식·블라인드 끌기·청소부·성적 도장·복합기 메뉴·매점 가게·진열대 아이콘 탭·동물 따라다니기·매점에 함께 있기·상품 36개) Unit 220·Block 391 통과, 2026-12-11 오픈 리뷰 3단계(판 13 room_items: 교실마다 산 동물·가구·바닥·벽지·러그, 쉼터 줄·동물 모션·사람이 가구 쓰기), Unit 204·Block 353 통과, 2026-12-10 오픈 리뷰 2단계(판 12: 캐릭터 look·책상 desk·inventory·매점 사기·오늘의 할인·시즌), Unit 192·Block 329 통과(코드 리뷰 반영 뒤), 2026-12-10 오픈 리뷰 1단계(DB 판 11: 이메일·비밀번호 찾기 메일·쪽지·공지·새 일 알림·초대 링크·메모판 블라인드·진행 표정·완료자=담당자·코인 3·2·1·메모 옮기기 버그), Unit 157·Block 302 통과(비밀번호 찾기 닫기·이메일 선택 뒤), 2026-12-05~06 사용자 요청 반영(검증중 칸 없앰·댓글·쓰레기통 비우기·코인·매점·복도 개편 등), 2026-12-07 초대 코드 참여·내 교실만·복도에 함께 있기(DB 판 10), r2p ruff 규칙 통과, Unit 142·Block 240 통과, 헤드리스 브라우저로 화면 확인

## 기능 진행
| ID | 기능 | 상태 | 비고 |
|---|---|---|---|
| F1 | 계정 | 완료 | `src/accounts.py`, 첫 관리자 `python -m src.manage create-admin` |
| F2 | 캐릭터 | 완료 | 프리셋 8종·색·소품, 사진 얼굴(256px PNG 로 다시 저장) |
| F3 | 프로젝트 교실 (12-07 변경) | 완료 | `projects.list_lobby`: 일반 사용자는 승인된 참여 교실만, 관리자는 모든 교실(참여한 교실 먼저). `lobby.js` 는 서버 순서 그대로 문을 그림, 교실이 없으면 `#hall-empty` 쪽지 |
| F4 | 초대 코드 참여 (12-07 변경) | 완료 | `src/invite_code.py`(31자·8자·정규화·잠금 계산), `projects.make_invite·clear_invite·invite_of·join_by_code·remove_member`, `/api/join`·`/api/projects/<id>/invite`·`/members/<uid>/remove`, 복도 `프로젝트 참여` 창(lobby.html·lobby.js), 담당자 관리 `초대 코드` 칸(manage.html·manage.js). 예전 참여 요청·승인 API·화면·자물쇠는 지움 |
| F5 | 스프린트 | 완료 | 시작일 자동, 이월(복사 + carried_to/from), 지난 스프린트 읽기 전용 |
| F6 | D-day | 완료 | `D-8` / `D-DAY` / `D+2`, 기준 시간대 SPRINTBOARD_TZ |
| F7 | 화이트보드 | 완료 | 네 칸, 해야할일 우선순위 3줄, 진행중 참여자별 줄 |
| F8 | 직접 등록 | 완료 | requester = 등록자 |
| F9 | 회의록 등록 | 완료 | 규칙 파서 + (키 있으면) Claude 구조화 출력, 실패 시 규칙으로 대체 |
| F10 | 이동·이력 | 완료 | Pointer Events 드래그(터치는 길게 누르기), 버전 충돌 409 |
| F11 | 진행중 담당 | 완료 | 기본 = 옮긴 사람, 줄에 놓으면 그 사람 |
| F12 | 완료 결과 | 완료 | 결과 창 필수, 완료자·시각 저장. 12-10: 남이 대신 완료하면 완료자 = 담당자(`board_rules._done_fields`), 이력 actor 는 옮긴 사람, 결과 창에 '○○ 님 이름으로 완료돼요' |
| F13 | 쓰레기통 | 완료 | 버린 사람·시각·이유, 되살리기 |
| F14 | 진행률 | 완료 | 완료(초록)·진행중(노랑)·해야할일(까망) 구간 막대, 범례 글자 없이 색만 (2026-12-05 검증중 없앰·범례 뺌) |
| F15 | 캐릭터 상태 | 완료 | 서서 뒷모습(보드 보기)·앉아서 노트북(타자) |
| F16 | 함께 쓰기 | 완료 | 3초 버전 폴링, 탭이 안 보이면 멈춤 |
| F17 | 외부 접속 | 구현 완료·실접속 미확인 | `tunnel.sh` (토큰 있으면 고정, 없으면 임시 주소) |
| F45 | 눈 대신 크리스마스 장식 | 완료 | `season.js` `seasonDecor(scene, container, season, page)`(눈 층·CSS 모두 지움), 그림 `season-art.js`(전구 2프레임·양말·산타·루돌프·가랜드), 트리·눈사람은 `room-art.js` FURNITURE 그대로. 복도: 창문 전구·교실 칸마다 양말·산타·루돌프 오림(창턱 아래 벽, 쪽마다 번갈아)·첫 쪽 계단 옆 눈사람. 매점: 트리·눈사람·차양 가랜드·리스 |
| F46 | 블라인드 | 완료 | `memo-board.js` `blindDrop`·`settleBlind`·Pointer Events 끌기(4px 안 움직이면 클릭 토글, 내린 채 끌면 놓을 때 올라감), `board.css` 줄 33%(최소 4.5rem)·손잡이 천 색·`img/blind-doodle.svg` 크레파스 낙서 |
| F47 | 청소부 | 완료 | `janitor.js` `janitorDue`(같은 스프린트·`trash_emptied_at` 이 새 값일 때만)·`createJanitor`(나가기 화살표 → 쓰레기통 → 봉투 → 나감, 진행 중이면 다시 시작 안 함, 움직임 줄이기면 건너뜀), 모습 `npc.js` `NPC_LOOKS.janitor`, 보드 응답 `trash_emptied_at`(B6) |
| F48 | 보고서 얼굴·성적 도장 | 완료 | `report.grade_of`(A+ 95·A 88·B+ 80·B 70·C+ 62·C 55·D 40·F, 일 0개면 없음), 함께한 사람은 `{id, name, character}`(B12 `_with_faces`, 사진은 `can_see_photo` 일 때만), `report.html` 얼굴 32px·`.grade-stamp`·진행 중 `중간`, `report.js` 가 `data-character` 로 그림 |
| F49 | 복합기 메뉴 | 완료 | `copier-menu.js`(role=menu, 화살표·Home/End·Esc·Tab·바깥 누르기), `회의록 스캔`(지난 스프린트·참여자 아님이면 aria-disabled, 종이 빨려 드는 뒤 `minutes.js` open)·`스프린트 정리 뽑기`, 머리줄 `#open-minutes` 지움 |
| F50 | `관리` | 완료 | office.html 단추·manage.html 제목 |
| F51 | 복도 | 완료 | 문 아래를 바닥 선에(`--door-lift`), `#hall-page` 지움, 계단 화살표 회전 뺌(왼쪽) |
| F52 | 매점 가게 | 완료 | 진열장 상품 줄(`shop-art.js` `snackShelves`: 과자·음료·컵라면·우유·사탕·삼각김밥), 가판대 `#shop-stand`·매점 아주머니(`NPC_LOOKS.shopkeeper`, 끄덕·가끔 손 흔들기), 사면 '고마워요!' 2초 |
| F53 | 진열대 | 완료 | 설명 글 지움, 탭 일곱 16×16 아이콘(aria-label·title, 44px), 자국 카드·확인 창 미리보기(IntersectionObserver, 움직임 줄이기면 자국 다섯 멈춘 그림), `.on-sale` 빨강·`.seasonal` 초록+금 |
| F54 | 애완동물 내 것 | 완료 | B20 `Order`·`check_variant`·`my_pets`·`set_pet_variant`(`PATCH /api/me/pets/<id>`), B21 `pets_in_room`(`round_robin` 8마리), 판 14 이주(교실 동물 → 산 사람). 교실 `pets.js`(보드 `pets`, 강아지 주인 따라가기·고양이 주인 책상·앵무새 어깨), 복도·매점 `pet-follow.js`(주인 뒤 행렬, 8마리, 내 것 먼저), 매점 `애완동물` 탭(털색만), 꾸미기 `애완동물` 탭 |
| F55 | 상품 둘째 묶음 | 완료 | `shop_items.json` 36개 더함(옷 4·모자 4·이펙트 3·자국 3·책상 11(+`lamp` 칸 2)·동물 2·교실 9), 그림 `look-art.js`·`room-art.js`·`room.css`·`img/wall-cloud.svg`·`rug-heart.svg`, 불꽃은 진행중 일 3개 넘을 때만(`.on-fire`), 게임기는 둘이 함께(`wander.js`) |
| F56 | 매점에 함께 있기 | 완료 | 복도 신호 장소 나눔(B13 `Here(place, browsing)`, 장소가 바뀌면 새로 들어옴), `presence-loop.js`(복도·매점 공용 3초 신호·나가기), `shop-people.js`(테이블 둘·의자 넷: 보는 중 가게 앞 갸웃·쉬면 앉아 먹기·둘이면 이야기·자리 없으면 서서 먹기, 계단으로 들고 남, 누른 곳으로 걷기 없음) |
| F57 | 복도 눈사람 자리 (5차) | 완료 | 시즌이면 복도에 `.season-christmas`, `--hall-start` 11rem(좁은 화면 8rem)으로 넓혀 눈사람이 계단 오른쪽 칸 안에. `lobby.js` `refitHall()` 로 시즌 불러온 뒤 다시 잼(크기 바뀜 처리와 같이 씀). 1920·1440·1280·1024·768·390 겹침 0 |
| F58 | 매점 창구 (5차) | 완료 | `shop.html` 창 안 층: 뒤 선반 2줄 → 아주머니 → 매대(`shop-art.js` 44×10, 기운 칸 셋·가격표) → 셔터, 말풍선은 창 밖. `#shop-stand`·`#sale-note`·할인 개수 코드 지움. 아주머니 `keeper-nod` 도 1칸으로(같은 `--px` 원인) |
| F59 | 매점 설비 (5차) | 완료 | `shop-art.js` `shopProps()`: 전자레인지 장·자판기(불빛 2프레임)·분리수거 통 셋, `.shop-props` aria-hidden. ≤768px 전자레인지 숨김·가게 12rem |
| F60 | 진열대 순서와 탭 (5차) | 완료 | `shop.js` `shelfOrder`(시즌 먼저, 안정), `shop-room.js` 교실 탭 맨 위 `🎄 시즌` 묶음, 진열대 고른 탭 옆·위 그림자 없앰 |
| F61 | 책상 물건 크기 (5차) | 완료 | `.desk-items` `--item-cell: cell × 0.6`. 잰 비율(물건÷모니터 높이): 김밥 0.27·핫초코 컵 0.27·우유 0.38·공룡 0.38·스탠드 0.49 |
| F62 | 모니터 위 꾸미기 (5차) | 완료 | topper 칸(B8·B20), 그림 8종(`look-art.js` DESK_ITEMS·꼬마전구 `BLINKS` 2프레임), `desk-view.js` `.monitor-slot` 오른쪽 귀퉁이(`--topper-cell` 0.45), 꾸미기 `모니터 위` 칸. 매점 사기 창 책상 미리보기에서 모니터·컵까지 5rem 으로 커지던 4차 버그도 고침 |
| F63 | 상품 셋째 묶음 (5차) | 완료 | 데이터 57개(101→158), 옷 10·모자 11(`look-art.js`), 이펙트 14(2프레임 `spriteB`)·자국 14(`TRAILS` 픽셀 그림, `character.js` `drawTrailSprite`), 네 칸 21개씩 |
| F64 | 걸음 자국 미리보기 고침 (5차) | 완료 | `stepTo(…, trail)` 의 `lifeMs`·`max`, 미리보기 자국 1.5em·`--trail-life`. 또 하나의 원인: `trailPreview` 가 붙기 전 카드의 관찰을 끊어 마지막 카드만 걸음 → `queueMicrotask(forgetDetached)` |
| F65 | 갸웃거리기 고침 (5차) | 완료 | `head-tilt` 을 그림 칸 1개(1px)로, 위로는 올리지 않음 |
| F66 | 책상 물건 실제 크기 (6차) | 완료 | `look-art.js` DESK_ITEM_HEIGHT(미정 50) → `drawDeskItem` 이 `--item-scale` 을 닮, office.css 일괄 `--item-cell`·`--topper-cell` 없앰. 스탠드가 모니터만큼 커져 왼쪽이 붐벼 먹을 것을 오른쪽 묶음으로(`desk-view.js` DESK_SIDES) |
| F67 | 피규어·인형 다시 그리기 (6차) | 완료 | 고양이·오리 피규어는 받침대(K·D 줄) 위, 누운 고양이 인형은 식빵 자세(귀·눈·코·앞발·꼬리) |
| F68 | 사기 창 코인 (6차) | 완료 | `fillBuy`: `내 코인 N`, 모자라면 단추 글 `코인이 모자라요`·눌리지 않음 |
| F69 | 내 정보 한 장 (6차) | 완료 | 카드 한 장 + 연필 단추(44px, aria-label·aria-expanded), 한 줄씩 그 자리 고치기·Esc·취소, ≤480px 이름표를 값 위로. AI 키 칸 뺌(서버 API 남김, 미정 51), 교실 안내 링크 없앰 |
| F70 | 포스트잇·꼬마전구 자리 (6차 추가) | 완료 | `desk-view.js` TOPPER_PLACES(notes side·lights span), `drawDeskItem(id, {span})` 이 4칸 무늬·깜박 프레임을 모니터 덮개 칸 수만큼 되풀이(`look-art.js` SPAN_ITEMS, 덮개 범위는 `lidOf` — 노트북·곡면은 윗줄 양 끝이 비어 그림보다 좁다, CSS 변수 `--lid-start`·`--lid-end`), 포스트잇은 모니터 칸 크기 3×3(노랑·분홍 2×2 두 장 — 더 잘게 그리면 점처럼 뭉개져서), office.css `.topper-side`·`.topper-span` |
| F71 | 내 교실 물건 보기 (6차 추가) | 완료 | `room.my_room_items`(+ 공통 `_my_rooms`), GET `/api/me/room-items`, 내 캐릭터 `교실` 탭(미리보기 숨기고 한 칸), 묶음·줄·넣어 두기는 `room-view.js` decorSection·decorRow·runRoomToggle 을 꾸미기 창과 함께 씀, `?decor=1` 로 오면 첫 보드를 받은 뒤 꾸미기 창을 열고 주소에서 지움, 꾸미기 탭 다섯이 좁은 화면에서 한 줄(nowrap·가로 스크롤) |
| F72 | 걸음 자국 흩날리기 (7차) | 완료 | `look-art.js` TRAILS 21종 모두 `{motion, a, b?}` 픽셀 그림(예전 CSS 도형 6개 지움), `walk.js` 가 걷는 방향 벡터로 발 뒤쪽 자리·`--drift-x/y`·`--turn`·`--flip`(CSSOM), `character.css` `trail-fly`(그림 svg 가 날고 자국 span 은 자리·옅어짐) + `.trail-puff/rise/fall/streak` 변수, 그림 한 칸 = 캐릭터 한 칸(`--trail-cell` 0.1875em, 둘에 하나 `trail-small`), 이름 흙먼지·눈가루·물방울 |
| F73 | 잔상 다시 (7차) | 완료 | `walk.js` GHOST(0.1초·0.3초·최대 2, 어디서나), 반 몸 뒤, `character.css` `.trail-afterimage svg :is(rect, path)` fill 을 `--lavender` 로, `ghost-fade` 0.4→0·0.9→0.7 |
| F74 | 주변 이펙트 다시 (7차) | 완료 | `EFFECTS` 에 motion·`at`(worn 셋은 a·b), `character.js` `particle`(바깥 g 자리 + 안쪽 g `fx-<motion> fx-delay-n`)·`wornParts`(sitting 은 키보드 위까지), `FX_COLORS` 덧칠 색, `character.css` `fx-float/fall/twinkle/bob/orbit`(steps(1) 한 칸씩, 음수 지연), 반짝 전구 사선 두 줄, 음표 셋(서 있을 때도), 매점 이펙트 카드 그림 칸 6.5em |
| F75 | 매점 자국 미리보기도 빨리 (7차 추가) | 완료 | `walkAcross` 가 자국 선택값 없이 `stepTo` → 0.7초·10개. `stepTo` 의 `trail` 인자와 `TRAIL_EVERY_MS` export 를 지움 |
| F76 | 잔상을 제 색으로 (7차 추가) | 완료 | 칠하기 지움, GHOST {110, 440, 4}, 발 자리 그대로, `ghost-fade` 0.55→0·`translate(var(--ghost-x), var(--ghost-y))`·steps(4). 재승인: `placeGhost` 가 −방향 × 원본 너비 × `GHOST_SLIDE` 0.45 를 CSSOM 으로 넣어 위·아래·비스듬히도 뒤로, 왼쪽이면 `ghost-left` 뒤집기 때문에 가로 부호를 한 번 더 바꿈. 견본은 `--rug-pink` 0.7·0.45·0.25. 스크래치 ui_ghost8.py 비교로 제 색을 고름 |
| F77 | 걸음 자국 간격 고르게 (7차 추가 2) | 완료 | 재승인 뒤: 50ms 틱(`TRAIL_TICK_MS`)마다 발 자리를 보고 사람마다 `trailWalked`(걸은 px·지난 자국 시각)를 구간 너머로 이어 셈, `trailDue` = 150ms 이상 && (0.8rem 이상 || 400ms 이상). 잔상은 `leaveGhosts`(0.11초 타이머), 자국은 `leaveDust`. `TRAIL_EVERY_MS`·`trailEveryMs` 지움. 스크래치 ui_gap9.py 로 지금·0.8·1.1·1.4rem·0.8rem+상하한을 빠르기 7·2.8·1.2 에서 비교 |
| F78 | 옷 다시 그리기 + 다리까지 (8차 1단계) | 완료 | 새 모듈 `outfit-art.js` `OUTFITS[id] = { rule(x, y, view, cell), legs?, over?, overHead? }`(look-art.js 의 OUTFIT_RULES 는 지움). `character.js` `dressGrid` 가 C·P 칸에 규칙(legs:"keep" 이면 C 만), `overParts` 가 몸·걷는 다리 다음에 덧그림(앉은 자세는 `OVER_ROWS` 줄 앞까지), 머리 셋(앞·옆·뒤)·사진 얼굴 테두리에 `overHeadOf` 를 모자 앞에. 잠옷 후드는 `hood()`+`decoratedHood()`(이빨·가시·둥근 귀·뿔·눈·빨간 코), 꼬리는 `roundTail()`. npc.js 앞치마도 `{legs:"keep", rule}` 모양 |
| F79 | 옷 색 명암·색 고르기 (8차 1단계) | 완료 | palette 에 `X`(밝은 면 +0.6)·`Z`(진한 선 −0.5) — 쓰지 않던 대문자. 단색 옷 5종은 X·C·V·Z 네 단계만(노란 우비는 2026-12-13 결정으로 고정 노랑 Y·g·y·J, 규칙이 null 을 돌려주지 않아 옷 칸에 고른 색이 남지 않음). 내 캐릭터 `#outfit-swatches` 견본 12개(`me.js` OUTFIT_SWATCHES, 색은 CSSOM, 누르면 입력값·고르기 칸 갱신), CSS 는 `.color-row` 옆이라 `character.css`(설계 글의 base.css 대신) |
| F80 | 모자 다시 그리기 (8차 1단계) | 완료 | 10종 front·side·back. 빨간 그늘 `I`(#a83a3a)를 고정 색에 더하고, palette 에 FX_COLORS(h·o·j·l·v·t 등)를 함께 넣어 모자·옷에서도 씀 |
| F81 | 이펙트 다시 그리기 (8차 1단계) | 완료 | 번개(sparks) `BOLT`·`BOLT_FLASH`, 낙엽 `LEAF_ORANGE/RED/GOLD`(잎맥), 반딧불 5×5 빛 번짐, 도는 별 5×5 `STAR`·`STAR_DIM`, 코인 비 5×5 앞면·옆면, 오라 16칸 너비(머리 위 호 + 양옆 빛 일렁임, 처음 18칸으로 그렸다가 캐릭터 지도 16칸 시험에 맞춤), 반짝 전구는 반씩 번갈아 켜짐. 불꽃은 `bob`·`at: [[-6, 3], [17, 5]]`·busyOnly |
| F82 | 자국 다시 그리기 (8차 1단계) | 완료 | coin_trail 5×5 앞·옆, lightning 5×7 번쩍 프레임, candy_cane 두 칸 굵기 사선 줄무늬 |
| F83 | 책상 물건 다시 그리기 (8차 1단계) | 완료 | snack_bag 톱니 봉합·라벨·과자, bubble_tea 뚜껑·굵은 빨대·펄, cup_noodle 면·띠·젓가락 (높이 표 그대로) |
| F84 | 모니터 위 장식 자리 (8차 1단계) | 완료 | `TOPPER_PLACES` 에 9종 모두(sit 6·side·span·cap), corner 지움. CSS `.topper-sit`(오른쪽 끝 = 덮개 끝 + 1칸 안쪽)·`.topper-cap`(모서리 한 칸 겹침). 설계대로 했더니 인형이 덮개 안쪽에 앉아 앉은 사람 얼굴 오른쪽(눈)을 가림 — 사용자에게 물었고 2026-12-13 '오른쪽 눈 정도는 가려도 된다'로 이 자리 그대로 |
| F85 | 책상 옆 가구 (8차 1단계) | 완료 | 서버 `side` 칸(characters·shop), `desk-view.js` `sideFurniture` → `.desk-top > .desk-item.desk-side`(left 100%, bottom −1.5rem = 다리 높이), 그림 4종·높이(10·9·11·12). 교실 390 에서 옆 책상과 겹치지 않음 |
| F86 | 크리스마스 상품 더 (8차 1단계) | 완료 | 데이터 12개(christmas, 15~60코인) + 그림: 옷 2(outfit-art.js), 모자 2, 이펙트 2, 자국 1, 머그(HOT_DRINKS 김)·스노볼·리스, 교실 가구 썰매·쿠키 테이블(room-art.js FURNITURE) |
| F87 | 쉼터 가구 끌어서 놓기 (8차 2단계) | 완료 | 서버 `room_layout.py`(64×12, `free_spot`·`check_layout`), `room.move_furniture`(참여자 누구나, 겹침·밖 400, 그사이 다른 사람이 옮긴 가구와 겹치면 409), `PUT /api/projects/<id>/room/layout`, 판 15 `room_items.pos_x·pos_y`(판 14 → 15 에서 놓인 가구에 빈자리, 없으면 넣어 둠), 가구 12개까지, 데이터 파일 가구마다 `size`. 화면 `lounge-grid.js`(칸 계산 순수 함수)·`lounge.js`(칸 바닥, 좁으면 `packLayout` 으로 접음)·새 `lounge-edit.js`(끌기·화살표·Escape·저장·취소·409 면 다시 불러와 모드 다시 열기)·꾸미기 창 `가구 옮기기`(참여자, 접힌 쉼터면 막힘) |
| F88 | 가구를 지나지 않기 (8차 2단계) | 완료 | `lounge-grid.js` `blockedCells`·`reachable`·`findPath`(4방향 A*)·`corners`·`nearestFree`, `wander.js` `routeAll`(뒤 통로 → 입구 칸 → 칸 길), 동물 `pets.js` 도 같은 칸 바닥(`randomSpot`·`onFloor`). 옮기기 모드 동안 쉼터 안 사람·동물은 숨고 멈추며, 끝나면 가구 칸 위에 있던 사람은 비켜 선다 |
| F89 | 가구 쓰기 더 (8차 2단계) | 완료 | `wander.js` USES 22종(함께 앉기·마주 보기·이야기·올라서기·끝에 서기·다음 자세), 쓰기를 고를 무게 3 → 5. 새 자세 이름(`sitting-side`·`eating`·`eating-side`)의 화면 읽기 이름을 `office.js` POSE_LABELS 에 더함. 쓸 때만 움직이는 가구는 그림에 `room-use` 한 클래스(예전 가구마다 적던 CSS 규칙을 하나로) |
| F90 | 가구 10종 (8차 2단계) | 완료 | 둥근 테이블·안락의자·피아노·자판기·탁구대·오락기·러닝머신·냉장고·수족관·다트판(`shop_items.json` 크기·가격, `room-art.js` 그림·앉는 자리·움직임) |
| F91 | 바닥과 벽 칸 나누기 (8차 2단계) | 완료 | `room-view.js` `ROOM_SECTIONS` 가구·바닥·벽·장식, 러그는 바닥. 꾸미기 창·매점 교실 칸 모두 |
| F92 | 가구 옆모습 돌리기 (8차 3단계) | 완료 | 서버: `room_layout.turned`(옆이면 너비·깊이 바꿈), 판 16 `room_items.facing`(기본 front, 넣어 두면 front 로), 데이터 파일 `sides: true`(소파·TV·안락의자·피아노), `room_spots.py`(room.py 에서 자리 함수를 나눔) `Move.facing`·돌린 크기로 겹침·바닥 밖 검사·옆모습 없는 가구는 400, `PUT /room/layout` 의 `facing`, decor 에 facing. 화면: `room-art.js` 4종 `side` 그림(오른쪽 보기, 왼쪽은 CSS `scaleX(-1)` 거울)·옆 앉는 자리 점, `room-view.js` `furnitureShape`·`drawFurniture(facing)`, `lounge-grid.js` `sideSpots`(보는 쪽 옆 칸에서 앉기), `wander.js` USES `sideways`(옆으로 앉아 보는 쪽 보기, 피아노는 피아노 쪽)·앉은 자리를 x·y 로 가림, `lounge-edit.js` `돌리기` 단추·R 키·못 돌리면 알림·저장에 facing |
| F18 | 귀여운 화면 | 완료 | 1440px·390px 확인 |
| F23 | 이름은 올렸을 때만 | 완료 | `character.js` nameBubble(교실·복도 함께 씀), `office.js` wireNameBubbles, office.css `.name-bubble` |
| F22 | 일 가져오는 모션 | 완료 | `office.js` pickups·playPickup, `character.js` carrying 자세, character.css 걷기·날기 |
| F21 | 8비트 도트 화면 | 완료 | Galmuri 글꼴, 16×22 픽셀 캐릭터(character.js), 픽셀 테두리 토큰, 픽셀 SVG |
| F20 | 스프린트 정리 (프린터기) | 완료 | `src/report.py`·`report_llm.py`, `/p/<id>/sprints/<sid>/report`, A4 1장(PDF 확인) |
| F19 | 메모판 | 완료 | 익명 기본, 쓴 사람·담당자·관리자만 떼기, 50장 상한. 12-10: 옮기기 버그 고침(아래 결정 사항), 크게 보기·쓰기 글자 16→14px |
| F25 | 복도에 함께 있기 | 완료 | `presence.hall_here·hall_leave·hall_people`(판 10 `hall_presence`, 15초), `/api/hall/here`·`/api/hall/leave`, `src/static/js/hall-people.js`(idle·walk·chat, 쪽마다 최대 12명, 클릭은 아래 문으로 넘김), office.css `.hall-people`·`.hall-person` |
| F26 | 이메일·비밀번호 찾기 | 완료 — **찾기는 임시로 닫힘**(`mailer.RESET_BY_MAIL_OPEN = False`: 로그인 화면 링크 없음, `/forgot`·`/reset`·두 API 404 — `routes.common.require_reset_open`), 메일 실발송 미확인 | 가입 이메일 **선택**(`accounts._optional_email`, 빈칸이면 없음·내 정보에서 빈칸이면 지움, 부분 UNIQUE), 내 정보 이메일 바꾸기(비밀번호 확인), `/forgot`·`/reset?token=`, `POST /api/password/forgot`(늘 같은 답, 메일은 백그라운드 스레드)·`/api/password/reset`, `src/mailer.py`(STARTTLS·465 SSL, 15초). 메일 설정(SMTP_*·PUBLIC_URL)이 없으면 찾기 화면은 '관리자에게 부탁하세요' |
| F27 | 쪽지 | 완료 | `src/notes.py`(같은 교실만·관리자 예외, 200자, 10분 30통, 지우기는 내 쪽지함만), `src/routes/notes_api.py`, 위 막대 편지 단추·`notes.js`(15초 폴링, 받은·보낸·쓰기) |
| F28 | 새 일 알림 | 완료 | `projects.NEW_FOR_ME_SQL`·`mark_board_seen`(보드를 받을 때), `lobby.js` 문 위 `새 일 n` 쪽지 |
| F29 | 메모판 블라인드 | 완료 | `office.html` `.memo-blind`·`#memo-blind-cord`, `memo-board.js` initBlind(localStorage `memo-blind:<id>`, 목록 inert) |
| F30 | 진행 표정 | 완료 | `office.js` progressMood, `character.js` drawProgressFace(16×16 다섯 표정·두 프레임), `완료도` 글자 없앰 |
| F31 | 공지사항 | 완료 | `src/notices.py`, 위 막대 확성기·빨간 점, 관리자 화면 `공지사항` 칸 |
| F33 | 초대 링크 | 완료 | 담당자 관리 `링크 복사`, `/join/<code>`(로그인으로 돌려보낼 때 next, 확인 화면, 이미 참여면 바로 교실), 가입 뒤 `/me?welcome=1&next=` |
| F24 | 코인·매점 | 완료 | `src/coins.py`(판 9 `coin_ledger`), 복도 첫머리 계단 → `/shop`. 12-10 2단계: `준비중..` 쪽지를 없애고 진열대(F35) |
| F34 | 캐릭터 바탕 | 완료 | `characters.check_look`·`look_from_preset`·`fill_legacy_looks`(판 12 로 올릴 때 예전 프리셋·소품을 같은 모습으로), 그림은 `static/js/look-art.js`(머리 6·동물 4·눈·안경·무늬)+`character.js`(예전 그림). 꾸미기 `바탕` 탭: 빠른 시작 8·사람/동물·색 셋·사진 |
| F35 | 상점 | 완료 | `src/shop.py`(B20, `data/shop_items.json` 36개), `GET /api/shop`·`POST /api/shop/buy`(`routes/shop_api.py`), 사기는 한 트랜잭션(진열·이미 가짐 409·코인 모자람 400 → inventory + 장부 `purchase`). 화면 `shop.html`·`shop.js`: 셔터가 말려 올라가고 진열대 탭 5·카드·확인 창(미리보기·남을 코인)·`입어 보기` |
| F36 | 오늘의 할인 | 완료 | `shop.daily_sales`(sha256(날짜·id) 순위, 2~3개, 20·30·40%), `sale_price` 내림·최소 1, 간판 아래 `오늘의 할인 n개!`, 카드에 `-30%`·줄 그은 원래 가격 |
| F37 | 캐릭터 치장 | 완료 | 옷은 몸의 옷 칸을 다시 칠하는 규칙(`OUTFIT_RULES`), 모자 `HATS_EXTRA`, 이펙트 `EFFECTS`(두 프레임, 음표는 일할 때만, `overflow` 보임), 걸음 자국은 `walk.js` `leaveTrail`(캐릭터 SVG 의 `data-trail`, 0.3초마다·0.6초 뒤 지움·최대 8). 꾸미기 `옷장` 탭(가진 것만) |
| F38 | 내 책상 치장 | 완료 | `characters.check_desk`·`save_desk`·`PUT /api/me/desk`, 그리기 `desk-view.js`(색은 `.desk-color-*` 가 `--wood` 를 바꿈, 노트북·모니터 1·2대, 왼쪽 장식·먹을 것·오른쪽 마실 것·피규어, 김), `office.js` 모션 drink·eat·look2·figure(가진 것이 있을 때만 `needs`). 꾸미기 `내 책상` 탭·미리보기 |
| F39 | 시즌 | 완료 | `data/seasons.json`(크리스마스 12-01~12-31, 해를 넘는 기간 지원), 시즌 상품 🎄·시즌 밖에는 진열 안 됨(산 것은 계속 입음), 간판 리스(`img/wreath.svg`), 매점·복도 눈(`season.js`, 움직임 줄이기면 멈춘 눈) |
| F40 | 교실 치장 사기·관리 | 완료 | `src/room.py`(B21 `buy_for_room`·`room_items`·`set_item`·`decor_of`·`shelf_rooms`), `routes/room_api.py`(`GET/PATCH /api/projects/<id>/room[/<item>]`), 매점 `POST /api/shop/buy` 는 교실 상품이면 `project_id`·`variant` 를 받아 B21 로. 참여자만 사고, 산 사람·담당자만 넣어 두기·꺼내기·털색 바꾸기. 가구 8·동물 4 넘으면 넣어 둔 채로 들어옴. 화면: 교실 `교실 꾸미기` 단추·창(`decor.js`), 매점 `교실` 탭·교실 고르기·털색(`shop-room.js`) |
| F41 | 애완동물 | 완료 | `pets.js`: 고양이(털 4)·강아지(털 4)·햄스터·금붕어 어항·순록(🎄). 걷기·앉기·식빵·꾹꾹이·하품·낮잠, 소파·캣타워·책상(노트북 위)·강아지 집, 사람 따라가기, 고양이·강아지 마주 보기·같이 자기, 햄스터는 케이지가 있으면 쳇바퀴 안. 사람이 와서 쓰다듬기(♥) |
| F42 | 교실 가구와 모션 | 완료 | `lounge.js`(쉼터 줄·통로·자리 재기), `wander.js` USES: 소파·빈백 기대 앉기(TV 켜짐), 탕비실 커피 내려 마시기, 정수기 마시기, 책장에서 책 읽기, 화분 물 주기, 벽난로 손 쬐기. 그림 `room-art.js`·`room-view.js`, `character.js` 자세 lounging·sipping·reading·warming |
| F43 | 바닥·벽지·러그 | 완료 | `room.css` 바닥 4(나무·대리석·잔디·카펫)·벽지 3(줄무늬·별·벽돌)·러그 4(책상 밑), 토큰 `tokens.css`, 별 무늬 `img/wall-star.svg`·`rug-star.svg` |
| F44 | 크리스마스 교실 장식 | 완료 | 트리(전구 깜빡임)·벽난로(불꽃)·선물 상자·눈사람·순록, 시즌(12월)에만 진열, 산 것은 계속 놓임 |

## 테스트 결과 (최근)
| 구분 | 명령 | 결과 | 일시 |
|---|---|---|---|
| 게이트 (12-13, 8차 3단계) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block(합 720) 모두 PASS. 새 시험 tests/block/test_b10_round10.py(6개, 옆모습 그림 읽기는 static_helpers `side_block`·`side_rows`), unit `test_turning_sideways_swaps_width_and_depth`·shop sides 검사, b2 판 16·판 15→16, b21 돌리기 4개, b9 돌리기 API, b20 sides 4종, round9 이름표 단언을 방향 끼운 꼴로 | 2026-12-13 |
| 화면 (8차 3단계) | 스크래치 ui_lounge10.py·ui_lounge10b.py(Playwright headless Chromium, 임시 DB, 가구 6·사람 6·고양이, 1440·390, 결과 shots14/) | 옮기기 모드 첫 가구 소파에 `소파 돌리기` 켜짐·원탁은 꺼짐, R 세 번 앞→오른쪽→왼쪽→앞(깊이 3↔7), 단추 두 번 안락의자 왼쪽, 맨 아랫줄 피아노는 '여기서는 돌릴 수 없어요…' 알림·그대로, 저장 뒤 다른 사람 화면 같음, 60초 걷기 동안 서고 걷는 발이 가구 칸 안 0(리뷰 반영 뒤 다시 돌린 때 1번: 옆 피아노 의자에서 옆 칸으로 내려서는 한 걸음 — 옆 앉는 자리는 가구 칸 안이라 맞음), 옆 소파·안락의자·피아노에 옆으로 앉는 모습·돌린 소파 위 고양이, 390 접힌 쉼터에 옆모습, 페이지 오류 0 | 2026-12-13 |
| 게이트 (12-13, 8차 2단계) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block(합 702) 모두 PASS. 새 시험 tests/unit/test_room_layout.py·tests/block/test_b10_round9.py(11개), b21·b2·b9·b20 더함, test_b10_round4_items 게임기 CSS 단언을 `room-use` 한 규칙으로 | 2026-12-13 |
| 화면 (8차 2단계) | 스크래치 ui_lounge9.py·ui_walk9.py·ui_conflict9.py(Playwright headless Chromium, 임시 DB, 가구 12·사람 6·금붕어, 1440·390, 결과 shots13/) | 옮기기 모드: 끌어서 TV 와 겹치면 빨간 테두리·놓으면 처음 자리, 빈 곳으로 끌기·화살표 두 칸·저장 → 다른 사람 화면도 같은 자리, 취소는 처음 자리, 어항은 숨김, 그사이 다른 사람이 옮기면 알림 뒤 다시 불러와 모드 다시 열림. 90초 걷기 동안 쉼터 안 발 자리 142번 중 가구 칸 안 0번(걷기·서기·앉기 모두). 리뷰 반영 뒤: 다른 사람이 15초마다 소파를 옮기는 90초 동안 342번 중 가구 칸 안은 러닝머신 위 걷기(올라서 쓰는 자리) 23번뿐. 매점 교실 칸 묶음 가구·바닥·벽, 390 은 접힌 쉼터·`가구 옮기기` 막힘·'넓은 화면에서 옮길 수 있어요'. 처음엔 새 자세(sitting-side 등) 이름이 없어 오류 → 고침, 어항 금붕어 프레임이 숨김을 뚫어 `display: none` 으로 고침. 확인 못 함: 실제 휴대폰 터치 끌기(390 은 옮기기를 막아 해당 없음), 태블릿 64rem 근처 너비 | 2026-12-13 |
| 게이트 (12-13, 6차 추가) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 221·block 427 모두 PASS (리뷰 반영 뒤) | 2026-12-13 |
| 게이트 (12-13, 7차 추가) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block(합 655, 리뷰 반영 뒤) 모두 PASS | 2026-12-13 |
| 게이트 (12-13, 8차 1단계) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block 모두 PASS (새 test_b10_round8.py 10개, b8 둘·b20 둘 추가) | 2026-12-13 |
| 화면 (8차 1단계) | 스크래치 ui_look8.py(옷 21·모자 21 × 앞·옆·뒤·걷기·소파 앉기, shots10/*_after.png)·ui_fx7.py(이펙트 서기·일하기)·ui_round8.py(모니터 다섯 × 장식·책상 옆 가구, 내 캐릭터 견본 1440·390, 교실 1440·390) | 옷은 다리·신발까지 옷답게(후드·꼬리·치마 폭·가운 자락이 걷기에서도 맞음), 모자 앞·옆·뒤, 불꽃은 몸에서 떨어짐, 견본 12개 44px 줄바꿈, 책상 옆 가구는 바닥선에 붙고 390 교실에서 겹침 없음. 콘솔 오류 없음. 확인 못 함: 매점 입는 칸 넷째 줄(23개) 화면 | 2026-12-13 |
| 화면 (7차 추가) | 스크래치 ui_fx7.py·ui_fx7_left.py(걷는 중 자국 21종 오른쪽·왼쪽)·ui_fx7b.py(매점 자국 탭·옷장 1440·390)·ui_ghost_sample.py(잔상 견본) | 잔상은 제 색 반투명 셋~넷이 걷는 반대쪽으로 밀리며 옅어짐(오른쪽·왼쪽 모두 뒤쪽), 매점 자국 미리보기는 발 뒤에 짧게 흩날리고 띠로 이어지지 않음, 견본은 분홍 상자 셋이 뒤로 갈수록 옅게. 고친 것: 매점 카드에서 `.shelf-art svg.char`(3.2em)가 잔상 복사본에도 걸려 사람보다 3배쯤 크게 그려져 `.trail-mark.trail-afterimage > svg.char` 로 우선순위를 올림(4차부터 있던 문제). 콘솔 오류 없음 | 2026-12-13 |
| 게이트 (12-13, 7차) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 221·block 434 모두 PASS | 2026-12-13 |
| 화면 (6차 추가) | 스크래치 ui_topper6.py·ui_room6.py(Playwright, 임시 DB, 1440·390) | 포스트잇이 다섯 모니터 모두 덮개 오른쪽 테두리에 걸쳐 한 칸 비어져 붙음, 꼬마전구가 덮개 윗변 전체(노트북은 덮개 10칸만, 2대는 두 대에 걸쳐). 교실 탭: 빈 목록 안내, 물건 셋(놓임·넣어 둠), 꺼내 놓기 뒤 '놓임', 탭을 옮기면 미리보기 다시 보임, '교실 꾸미기에서 모두 보기' → `/p/1?decor=1` 에서 창 열림, 연 뒤 주소는 `/p/1`, 390 에서 탭 다섯 한 줄. 콘솔 오류 없음 | 2026-12-13 |
| 화면 (7차) | 스크래치 ui_fx7.py(이펙트 21종 × 서 있기·일하기, 걷는 중 자국 21종, 바꾸기 전·후)·ui_fx7b.py(교실·매점 이펙트/자국 탭·내 캐릭터 옷장, 1440·390) | 이펙트가 몸에서 떨어져 떠오르기·떨어지기·반짝·둥실·돌기, 반짝 전구가 몸에 사선으로 감김, 음표 셋. 자국은 걷는 반대쪽 뒤로 흩날림, 잔상은 보라 실루엣. 고친 것: 매점 이펙트 카드에서 머리 위 이펙트가 카드 테두리에 걸려 그림 칸을 6.5em·아래 붙임, 옷장 자국 견본이 `.preset-grid svg`(3.5em)에 져서 커져 `.trail-mark > .trail-art` 로 우선순위를 올림, Zzz 를 5×5 Z 로, 반짝 전구 줄을 어두운 선·전구 옆 흰 점으로. 콘솔 오류 없음 | 2026-12-13 |
| 게이트 (12-13, 6차) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 221·block 422 모두 PASS (리뷰 반영 뒤 다시) | 2026-12-13 |
| 화면 (6차) | 스크래치 ui_round6.py(Playwright headless Chromium, 임시 DB, 1440·390px, 결과 shots6/) | 물건 다 놓은 책상(모니터 1대·2대): 스탠드 = 모니터 높이 1.0, 트리 0.73, 피규어 0.5, 컵라면 0.36, 모니터 위 0.32. 먹을 것을 오른쪽으로 옮긴 뒤 왼쪽 겹침 줄어듦(모니터 2대 책상은 컵라면이 오른쪽 모니터 받침에 조금 겹침). 사기 창 `내 코인 2630`·`사기` / 코인 0 이면 `코인이 모자라요`·disabled. 내 정보: 연필 44×44, 틀린 비밀번호 오류가 그 폼 안, 다른 줄을 열면 열린 줄 닫힘, 저장 뒤 초점이 연필로, Esc 로 닫힘, 390 에서 이름표가 값 위. 진열대 카드의 세로로 긴 그림(에너지 음료·피규어)이 이름을 덮던 것(4차부터) 고침. 콘솔 오류는 일부러 틀린 비밀번호의 400 둘뿐 | 2026-12-13 |
| 게이트 (12-12, 5차) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 221·block 416 모두 PASS (리뷰 반영 뒤) | 2026-12-12 |
| 화면 (5차) | 스크래치 ui_wear5.py·ui_desk5.py·r5c/ui_shop5.py 등(Playwright headless Chromium, 임시 DB, 1440·390px, 움직임 줄이기 포함, 결과 shots5/) | 옷·모자 사람·고양이 앞옆뒤, 이펙트 두 프레임, 자국 21종이 카드를 가로질러 보임, 모니터 다섯 종류 위 topper, 매점 창구·설비 겹침 없음·고마워요 말풍선, 눈사람 6너비 겹침 0, 갸웃 확대. 콘솔 오류 없음. 실제 휴대폰은 못 봄 | 2026-12-12 |
| 게이트 (12-11, 4차 리뷰 반영 뒤) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 220·block 391 모두 PASS | 2026-12-11 |
| 화면 (4차) | 스크래치 ui_items4.py·ui_classroom4.py·scenery.py·ui_people4.py·ui_review_fix4.py (Playwright headless Chromium, 임시 DB, 1440·390px, 움직임 줄이기 포함, 결과 shots4/) | 새 상품 그림·교실 블라인드 끌기·복합기 메뉴·청소부·보고서 얼굴과 도장·꾸미기 애완동물 탭·복도 크리스마스 장식(시즌 안·밖)·매점 가게·아이콘 탭·자국 미리보기·매점 테이블에 셋이 함께·동물 따라다니기, 리뷰 반영 뒤 매점에서 동물을 사면 바로 따라옴·창 높이를 바꿔도 내 자리 그대로. JS 오류 없음. 불꽃 이펙트를 머리 옆으로 옮긴 뒤 화면은 다시 찍지 못함 | 2026-12-11 |
| 게이트 (12-11, 3단계 리뷰 반영 뒤) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 204·block 354 모두 PASS. 화면(ui_buy_room.py·ui_phase3.py, 1440·390px): 교실 상품 사기 뒤 교실 고르기 '우리방 (이미 있어요)'·사기 꺼짐·'교실에 가 보기', 쉼터·동물·꾸미기 창, JS 오류 없음 | 2026-12-11 |
| 게이트 (12-11, 3단계) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 204·block 353 모두 PASS | 2026-12-11 |
| 화면 (3단계) | 스크래치 ui_phase3.py (Playwright headless Chromium, 임시 DB·포트 18766, 1440·390px, 움직임 줄이기 포함) | 교실 상품 17개 사서(가구 8 넘은 정수기·트리는 넣어 둔 채로) 쉼터 9개·동물 2(햄스터는 케이지 안)·나무 바닥·줄무늬 벽지·하늘 러그, 소파에 기대 앉기·TV 켜짐·벽난로 손 쬐기·고양이 쓰다듬기, 390px 는 쉼터가 세 줄, 꾸미기 창(털색·넣어 두기), 매점 교실 탭·확인 창. JS 오류 없음. 고친 것: 매점 카드에서 키 큰 가구(정수기·캣타워)가 이름을 덮던 것, 모든 교실에 이미 있으면 교실 고르기가 비어 보이던 것, 꾸미기 창 아래 '닫기'(대화상자는 X 로만 닫는 규칙) | 2026-12-11 |
| 게이트 (12-10, 2단계 리뷰 반영 뒤) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 192·block 329 모두 PASS | 2026-12-10 |
| 화면 (2단계 리뷰 반영 뒤) | 스크래치 ui_phase2.py·ui_shelf.py (Playwright, 1440·390px) | 상품 13개 사기·입기·놓기 다시 200, 매점 책상 탭 15개·화살표로 끝에서 처음 탭으로·코인 모자라면 사기 꺼짐, JS 오류 없음 | 2026-12-10 |
| 화면 (2단계) | 스크래치 ui_phase2.py·ui_sheet.py·ui_desk.py (Playwright headless Chromium, 임시 DB·포트 18765, 1440·390px) | 상품 13개 사서 입고·놓기, 꾸미기 탭 셋(바탕·옷장·책상 미리보기), 매점 셔터·진열대·할인 꼬리표·확인 창·사기, 리스·눈(매점·복도), 교실 책상 색·두 모니터·물건, 모션 type·drink·eat·figure·hold·cheer 를 3배 확대로 확인, 머리 10·동물 8·무늬·눈·안경·모자 9·옷 8·이펙트 4 그림 한 장 확인, JS 오류 없음. 확인 중 고친 것: CSP 가 style 속성 글자를 막아 CSSOM 으로, 반짝 눈이 옆머리에 가려 안쪽으로, 리스가 간판 글자를 가려 왼쪽으로, 좁은 화면 진열대 탭 줄바꿈, 매점 카드의 책상 색 견본이 안 보이던 것, 두 모니터에 가려지던 책상 물건 | 2026-12-10 |
| 게이트 (12-10, 1단계 전체) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수(SMTP·PUBLIC_URL 포함)·ruff·pylint 중복·unit·block 모두 PASS (코드 리뷰 반영 뒤 다시) | 2026-12-10 |
| 게이트 (12-10, 찾기 닫기·이메일 선택) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit 157·block 302 모두 PASS (code-reviewer 🔴 없음, 🟡 반영: 설계에 없는 공개 함수를 `accounts._optional_email` 로). 화면(Playwright, 1440·390px): 로그인에 찾기 링크 없음, `/forgot` 404 안내, 이메일 없이 가입 → 환영 화면, 내 정보 '등록한 이메일이 없어요', JS 오류 없음 | 2026-12-10 |
| Unit / Block (12-10) | `.venv/bin/python -m pytest -q tests/unit` / `tests/block` | 156 passed / 300 passed (코드 리뷰 반영 뒤. 메일 보내기 시험을 unit → `tests/block/test_b19_mailer.py` 로 옮김) | 2026-12-10 |
| 화면 (1단계) | 스크래치 ui_phase1.py·memo_move.py·memo_touch.py·memo_poll.py (Playwright headless Chromium, 임시 DB·포트 18765, 1440·390px) | 가입(이메일칸)·찾기 화면, 복도 `새 일 1` 쪽지, 쪽지 창(받은·쓰기)·읽음·뱃지, 공지 창·빨간 점, 교실 진행 표정·블라인드 내리기(목록 inert)·새로고침 뒤 기억, 가입 뒤 `/me?welcome=1`, 초대 링크: 손님→로그인 next→가입→환영→확인 화면→참여→교실, 참여자는 바로 교실. 메모 옮기기: 마우스·터치(CDP 길게 누르기) 끌기·새로고침 뒤 자리 유지, 누른 채 다른 사람이 보드를 바꿔도 따라옴(예전 코드는 안 따라옴을 같은 스크립트로 확인). JS 오류 없음 | 2026-12-10 |
| 화면 (리뷰 반영 뒤 교실 회귀) | 스크래치 wander_check.py (임시 DB·포트 5907, 1440px) | 교실 돌아다니기 5명·걷기 보임·`#wander` 는 absolute·z-index 3 그대로, JS 오류 없음 | 2026-12-07 |
| 린트 (12-07) | `.venv/bin/ruff check --config ../../ruff.toml src tests`, `ruff format --check` | All checks passed, 63 files left unchanged (리뷰 반영 뒤) | 2026-12-07 |
| Unit (12-07) | `.venv/bin/python -m pytest tests/unit` | 142 passed | 2026-12-07 |
| Block (12-07) | `.venv/bin/python -m pytest tests/block` | 240 passed (리뷰 반영 뒤) | 2026-12-07 |
| 게이트 (12-07) | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block 모두 PASS (리뷰 반영 뒤 다시) | 2026-12-07 |
| 화면 (F3·F4·F25) | 스크래치 hall_check.py (Playwright headless Chromium, 임시 DB·포트 5906, 사용자 6명) | 일반 사용자 복도는 내 교실만·관리자는 모두, 교실 없으면 안내 쪽지, 담당자 관리에서 코드 만들기·다시 만들기 확인 창, 예전 코드 거부·새 코드(소문자·하이픈 없이)로 참여 → 그 교실로 걸어 들어감·서버 복도 줄 지워짐, 다른 사람 화면에 0.8초 안에 보임, 떠나면 1~2초 안에 걸어 나가기 시작해 사라짐, 걷기·두리번·이야기 관찰(동시에 걷는 사람 최대 2/4), 마우스 올리면 이름, 사람이 문 앞을 가려도 클릭이 문으로, 390px 터치로 문이 없는 자리(창문 앞) 사람을 누르면 이름 켜기(이동 없음)·문 앞 사람을 누르면 그 교실로 들어감·가로 스크롤 없음, 390px 관리자 복도 2쪽에 사람 나눠 보임·쪽 넘기기, 움직임 줄이기면 서 있기만. JS 오류 없음(틀린 코드 시험의 400 응답 기록만) | 2026-12-07 |
| 린트 | `ruff check` (r2p 루트 ruff.toml), `ruff format --check` | All checks passed, 바꾼 파일 모두 서식 맞음 | 2026-12-06 |
| 중복 코드 | `pylint --enable=duplicate-code --min-similarity-lines=6 src` | 10.00/10 (중복 없음) | 2026-12-06 |
| Unit | `.venv/Scripts/python -m pytest tests/unit` | 124 passed | 2026-12-06 |
| Block | `.venv/Scripts/python -m pytest tests/block` | 216 passed | 2026-12-06 |
| 화면 (12-05~06) | 스크래치 Playwright 스크립트(Edge, DB 사본·waitress) | 마지막 확인: 로비 복도 계단으로 매점에 내려가고 올라오기 1440·1280·1024·390px, JS 오류 없음. 그 밖의 12-05~06 화면은 변경마다 아래 기록의 폭에서 확인 | 2026-12-06 |
| 게이트 | `.claude/hooks/run-tests.sh TeamOffice/sprintBoard` | 환경변수·ruff·pylint 중복·unit·block 모두 PASS | 2026-12-04 |
| Unit | `.venv/bin/python -m pytest tests/unit` | 115 passed | 2026-12-04 |
| Block | `.venv/bin/python -m pytest tests/block` | 120 passed | 2026-12-04 |
| 화면 (F23) | 스크래치 names_check.py: 1440px 기본 숨김·올리면 보임·떼면 숨김·마우스로 누르고 떼면 숨김·Tab 초점이면 보임·폴링으로 다시 그려도 초점·말풍선 유지, 앉은 캐릭터 라벨에 진행 수·말풍선 aria-hidden, 390px 터치 누르면 보임·다시 누르면 숨김·바깥 누르면 숨김·말풍선이 화면 안 | 통과, JS 오류 없음 (ui_smoke 회귀도 통과) | 2026-12-04 |
| 화면 (F22) | ui_smoke.py(1440px): 서 있던 하나 줄로 끌기 → `.pickup-walker` 보였다가 1.5초 뒤 사라지고 숨은 자리 0 / 일하던 민수 줄로 끌기 → `.pickup-note` / 상세 창 상태 단추로 도현에게 진행중 → 걷기, 걷는 도중 다른 사용자가 메모를 붙여 폴링으로 다시 그림 → 남은 층 0·숨은 자리 0·새 메모 보임·도현 책상 있음 / 390px 상태 단추로 진행중 → 걷기 뒤 층 0 | 통과, JS 오류 없음 | 2026-12-04 |
| 보고서 최대 분량 | 스크래치 report_stress.py (분류 4×8 긴 제목·결과, 남은 일 12, 참여자 13 → A4 PDF) | 1쪽 (처음엔 2쪽 → 한 항목 한 줄로 고침) | 2026-12-04 |
| 화면 (F20·F21) | 같은 스크립트 + 프린터기 클릭 → 새 탭 보고서, `page.pdf(A4)` | 도트 화면 1440·390px, 보고서 PDF 1쪽, JS 오류 없음. 고친 것: 좁은 화면에서 진행중 줄이 줄어 포스트잇이 다음 줄 이름을 덮던 것(`flex: 1 0 auto`), 안경이 선글라스처럼 보이던 것, 머리·몸 테두리가 겹쳐 굵던 것 | 2026-12-04 |
| 화면 | 스크래치 스크립트(Playwright + headless Chromium, 임시 DB·waitress) | 로그인·로비·사무실(1440·390px)·드래그(해야할일→다른 사람 진행중 줄, 검증중→완료+결과 창)·상세·회의록·메모·쓰레기통·내 캐릭터·담당자 관리·관리자 화면, JS 오류 없음 | 2026-12-04 |

수동 확인 못 한 것: 실제 휴대폰 터치 드래그(390px 화면은 헤드리스로만 봄), 두 브라우저 동시 반영(폴링 코드·버전 증가는 Block 시험으로만), Cloudflare 터널로 외부(LTE) 접속, 실제 Anthropic API 호출(가짜 client 로만 시험).

## 결정 사항·변경 이력
- 2026-12-13 8차 3단계 리뷰(code-reviewer): 🔴 없음, 🟡 셋 반영 — ① R 키가 Ctrl/Cmd+R(새로고침)도 가로채던 것 → 수정 키 없을 때만, `event.code === "KeyR"`(한글 입력기에서도). ② 끄는 도중 돌리면 놓을 때 되돌아갈 처음 자리가 돌린 크기와 맞지 않아 바닥 밖·엉뚱한 409 가 날 수 있던 것 → 끄는 동안은 돌리지 않음. ③ 옆모습 그림 읽기·너비 검사가 test_b20 과 round10 에 두 벌 → `static_helpers.side_block`·`side_rows` 하나로, 너비는 round10 에만. 🟢 반영 — 화면 `side` 그림이 있는 가구 == 서버 `sides` 단언 더함, `lounge-grid.js` 옆 칸 두 줄을 `besideSpots` 로. 그대로 둔 것 — `facing` CHECK 제약(설계에 없음), room_spots 의 방향 식 두 번(작음). 🔵 `isolation` 으로 가구 뒤(윗줄)를 지나는 사람도 가구 위에 보이는 것은 2단계 전(쉼터가 한 줄일 때)과 같은 절충 — 사람 층과 가구가 다른 쌓임 맥락이라 줄마다 섞어 그릴 수 없음
- 2026-12-13 8차 3단계 구현 (승인 141a3ce6dedba22c). 구현에서 정한 것 — ① 옆모습 피아노는 처음 그린 그림에 의자가 없어 사람이 허공에 앉으므로, 업라이트 피아노는 얕다는 데 맞춰 몸통을 3픽셀로 줄이고 건반 옆에 의자를 그려 넣음(앉는 자리 [6, 16]). ② 앞모습 그림도 옆모습을 `side` 로 품고 있어 `art.side` 로는 돌린 모양인지 가릴 수 없으므로 `furnitureShape` 가 돌린 모양에 `turned: true` 를 붙인다. ③ 화면 확인에서 2단계 때부터 있던 겹침 문제를 찾음: 쉼터 가구의 z-index(`--y + --d`)가 사람 층(.wander, z 3)과 같은 판에서 겨뤄 아랫줄 가구가 앞에 선 사람·돌린 소파에 앉은 사람을 덮음 → `.lounge-floor` 에 `isolation: isolate`(가구끼리만 겨룸, 사람·동물은 늘 가구 위. 2단계 전과 같음). ④ 저장 본문은 옮기거나 돌린 가구마다 `facing` 을 늘 싣는다(서버는 앞 보기면 옆모습 없는 가구도 받음)
- 2026-12-13 8차 2단계 리뷰(code-reviewer): 🔴 하나·🟡 다섯 반영 — 🔴 `goUse` 가 고른 자리(seatX)를 `go()` 의 `release` 가 지워 둘이 같은 의자에 겹쳐 앉던 것 → 자리를 고르기 전에 먼저 놓음. 🟡 ① 쉼터가 비어 숨어 있을 때 너비 0 으로 재어 첫 가구를 꺼내면 넓은 화면에서도 '가구 옮기기'가 막히던 것 → 숨으면 부모 너비로 ② 다른 사람이 가구를 옮기면 내 화면 사람·동물이 옛 자리(허공의 소파 등)에 남던 것 → `createLounge({ onLayout(moved) })` 가 바뀐 가구 id 를 알리고 `wander.refit`·`pets.refit` 이 그 가구를 쓰던·가구 칸에 선 사람과 그 위에서 쉬던 동물을 비켜 세움 ③ 빈자리 없음(사기 placed false·꺼내기 400) block 시험 더함 ④ 걸음 멈춤 코드 둘을 `halt()` 하나로 ⑤ 썰매 두 사람이 한 점에 겹치던 것 → 그림에 `seats: [7, 16]`, `at: "seat"`. 🟢 저장 중 단추 막기·409 를 기다리는 동안 취소하면 다시 열지 않기·옮기기 시작 때 쉼터로 가던 사람도 숨김·`ART_PER_CELL`. 남긴 것: room.py 387줄(설계 괄호의 '300줄을 넘지 않게'보다 김 — 자리 DB 함수를 나눌 모듈이 설계에 없어 그대로, 다음 설계 때 나누기), `check_layout` 이 이름으로 묶는 것(가구 이름이 겹치지 않아 그대로), 그사이 넣어 둔 가구를 저장하면 400(설계대로).
- 2026-12-13 8차 2단계 구현 (승인 0c182e887719502f). 구현에서 정한 것 — 금붕어 어항처럼 서버 자리가 없는 쉼터 물건은 화면이 빈자리에 저절로 놓고(`lounge.js` `layoutOf`), 옮기기 모드에서는 숨긴다(`.lounge-auto`, 움직임 프레임이 visibility 를 다시 켜서 `display: none`). 끌 때는 바닥 밖으로 나가지 않게 칸을 묶고, 겹침만 빨간 테두리. 409 뒤에는 받아 둔 이름 그대로 모드를 다시 연다. 쓸 때만 움직이는 가구 CSS 는 가구마다 쓰던 규칙 대신 그림 클래스 `room-use` 하나로(새 가구 7종이 늘어도 CSS 를 안 고치게). 자동 자리(`AUTO_GAP` 1, 위 줄부터)는 설계대로 두었는데, 키 큰 가구(냉장고·수족관·다트판)가 둘째 줄에 오면 뒤 가구(TV·안락의자·피아노)를 가린다 — 사용자가 옮기면 풀리지만 처음 모습 개선은 다음에 할 일로.
- 2026-12-13 8차 1단계 리뷰(code-reviewer): 🔴 없음, 🟡 넷 반영 — ① 책상 옆 가구가 `.desk` 밖에 그려져 사기 창 미리보기에서 가격 글을 덮음 → 미리보기에 옆 가구가 있으면 `.desk-with-side` 로 오른쪽 10칸을 비우고, 다리 높이를 `--desk-leg-h` 토큰 하나로 ② 이펙트에서 FX_COLORS 를 두 번 합치던 것 지움 ③ 오라가 몸 너비 한 장이 되어 책상 앉은 자세에서 키보드 위까지 잘리는 것을 주석에 적음(그 아래는 가려지는 자리) ④ 후드티·멜빵바지의 U 를 X 로 바꿔 단색 옷은 X·C·V·Z 네 단계만(시험도 좁힘).
- 2026-12-13 8차 1단계 구현 (승인 3c740694280c0c55). 구현에서 정한 것 — 옷 표는 look-art.js 가 너무 길어 새 파일 `outfit-art.js`(OUTFITS). 규칙에 넷째 인자 `cell`(C·P)을 더해 다리인지 안다. 명암 글자는 X(+0.6)·Z(−0.5). 덧그림(over)은 몸 밖으로 천이 나오는 9종(공룡·우비·우주복·앞치마·실험 가운·한복·곰·루돌프·엘프)에만 두고, 몸 안 표시(후드 끈·넥타이·멜빵·주머니)는 규칙 칸으로 칠함 — 설계 시험 계획의 '짚은 17종에 over' 대신(16칸 몸 안에 들어가는 것은 덧그림이 필요 없어서). 단색 옷 6종(우비 포함)은 고른 옷 색을 따른다(우비가 기본 분홍이면 분홍 우비). 모자·옷에 쓰도록 palette 에 FX_COLORS 와 빨간 그늘 I 를 더함. 견본 CSS 는 base.css 대신 `.color-row` 가 있는 character.css. 시험 바꿈: 입는 칸 21개 정확히 → 21개 이상, 장식 자리 단언, 그림 수 5+18+8+3+4, 자국 15종, 장식 9종.
- 2026-12-13 6차 추가 구현 (승인 b4ebb912a14a207e). 구현에서 정한 것 — 포스트잇은 처음 8×8 지도(그림 칸 0.375)로 그렸더니 모니터 옆에서 점처럼 뭉개져, 꼬마전구처럼 모니터와 같은 칸 크기(3×3, 높이 3 = 줄 수)로 바꿈. 꾸미기 탭이 다섯이 되어 390px 에서 탭 이름이 글자마다 꺾여 `.char-options` 탭 줄을 nowrap·가로 스크롤(좁은 화면은 간격 0·안쪽 여백 0.5em). 시험: test_b10_frontend 의 내 캐릭터 탭 목록 단언에 room 을 더함.
- 2026-12-13 6차 추가 리뷰(code-reviewer): 🔴 없음, 🟡 여섯 모두 반영 — ① 탭 줄 `overflow-x: auto` 가 고른 탭의 위 테두리(그림자)를 잘라 `padding: var(--px) var(--px) 0` ② 노트북·곡면은 윗줄 양 끝이 비어 꼬마전구 끝 전구가 허공에 뜨고 포스트잇이 2.5칸 떠 있어, 덮개 범위(`lidOf`)로 꼬마전구 길이·시작 칸과 포스트잇 자리를 맞추고 반 칸 오프셋(-1.5)을 정수 칸(덮개 끝 - 1)으로 ③ `?decor=1` 창을 첫 보드를 받은 뒤 열고(`loadBoard().then(decor.openFromUrl)`, 설계대로) `history.replaceState` 로 주소에서 지움 ④ 넣어 두기 감싸기·교실 묶음 그리기 중복을 `room-view.js` runRoomToggle·decorSection 으로 ⑤ 교실 목록을 다시 받을 때 지난 오류 글 지움 ⑥ 시험 추가: 덮개 범위(노트북·곡면 양 끝 1칸, 1대·2대 0칸)와 깜박 프레임 색 자리 = 노란 전구 자리.
- 2026-12-13 7차 구현 (승인 359b19cd7b2dbf41). 구현에서 정한 것 — 음표 입자는 설계 글의 가로 −3 대신 −7·17(같은 설계의 '몸 칸에서 2칸 이상' 규칙이 우선, 음표 그림이 5~6칸이라). 이펙트 입자 시차는 음수 지연(`calc(var(--fx-period) * -0.25)` 등)이라 처음 그릴 때부터 흩어져 보이고, 도는 별 둘은 같은 자리에서 반 주기 차이. 매점 자국 미리보기는 F64 그대로 긴 수명(`--trail-life`)이라 흩날림이 천천히 이어져 띠처럼 보인다. 시험: 예전 단언(CSS 도형 자국·자국 0.6초·8개·잔상 addGhost 줄·움직임 줄이기 블록 첫 줄)을 7차 모양으로 바꿈, test_b10_round7.py(6)·test_b20_shop 이름 셋 추가.
- 2026-12-13 7차 리뷰(code-reviewer): 🔴 하나 — 따로 쓴 `scale: var(--flip)` 속성이 transform 애니메이션보다 나중에 곱해져 왼쪽으로 걸을 때 자국이 앞으로 날아감 → `trail-fly` 세 키프레임 transform 맨 끝에 `scale(var(--flip, 1), 1)`(그림만 뒤집음), 왼쪽 걷기 화면으로 뒤쪽 흩날림 확인. 🟡 반영 — 둘에 하나 작게를 남은 개수 대신 날린 수(`trailCounts`)로, 매점 미리보기 자국 상한을 수명 ÷ 0.15초 + 1 로(`TRAIL_EVERY_MS` export, 고정 24 를 지움), 왼쪽으로 걷는 잔상에 `ghost-left` 뒤집기, 방향·음표 시험을 문자열 하나 대신 키프레임·배열 원소 수로. 확인 필요 반영 — 도는 별 경로를 발 앞을 지나는 타원 대신 몸 칸 밖(왼쪽→머리 위→오른쪽) 큰 호 왕복으로, 매점 이펙트 카드 그림 칸 7em, 앉은 자세 자르기는 몸 위에 걸치는 그림(반짝 전구)만(오라는 그대로), 잔상 svg 없으면 건너뜀. 설계 수치와 다른 값(기록): `fx-fall` 3.2초·6칸(설계 3초·5칸, 칸마다 0.4초로 도트답게), `fx-twinkle` 1.6초(설계 1.2초), 잔상 색은 같은 값의 기존 토큰 `--lavender`(설계 글 `--afterimage`).
- 2026-12-13 7차 추가 구현 (승인 abc74d988710a25f). F75: 미리보기 수명 계산을 지우니 `stepTo` 의 `trail` 인자를 쓰는 곳이 없어 인자와 `TRAIL_EVERY_MS` export 를 함께 지움(다른 호출부 lobby·pets·shop 은 원래 안 넘김). F76: 설계대로. 설계 밖으로 고친 것 — 잔상 svg 선택자 우선순위(위 화면 기록). 시험: test_b10_round7 잔상 단언을 제 색·뒤로 밀림·견본 분홍으로, test_b10_round5_trails 의 stepTo 시그니처·미리보기 단언을 기본 수명으로 바꿈.
- 2026-12-13 7차 추가 리뷰(code-reviewer): 🔴 없음. 반영 — 🟡 멈춘 미리보기 견본은 상자 다섯이라 `:nth-child(2)` 가 0.25·0.45·0.25·0.25·0.7 로 들쭉날쭉해 `:nth-last-child(2)`(셋이든 다섯이든 앞에서 뒤로 옅게), 🟡 잔상 크기 선택자·견본 투명도 시험 추가(test_b10_round7 7개), 🟢 시험 이름 `test_step_to_uses_default_trail_values`, 뒤집기 주석 순서 바로잡음. **남은 것 → 12-13 사용자 결정으로 재설계·구현(아래 줄)**: 위·아래로 걸을 때(복도 계단, 교실 세로 걷기)는 `ghost-left` 가 없어 잔상이 뒤가 아니라 화면 왼쪽으로 밀린다 — 승인된 설계(키프레임 하나 + ghost-left 뒤집기) 그대로의 동작. 고치려면 `placeGhost` 가 `--ghost-x`·`--ghost-y`(= −방향 × 45%)를 CSSOM 으로 넣고 키프레임이 그 값을 쓰게 설계를 바꿔 재승인.
- 2026-12-13 7차 추가 2 재설계 구현 (승인 a52806a372a35774): 설계대로. `leaveTrail` 은 발 자리 계산(`pointAt`)만 만들고 잔상은 `leaveGhosts`, 자국은 `leaveDust` 로 나눔(함수 30줄 안). 멈출 때 마지막 틱 뒤에 걸은 몫도 `trailWalked` 에 더해 다음 구간으로 넘긴다. 새 사람은 첫 구간 시작 시각을 지난 자국 시각으로 둬 걷기 시작 0.15초 안에는 찍지 않고, 오래 서 있다 걸으면 첫 틱(0.05초)에 바로 하나 찍는다. 시험: `test_trail_spacing_follows_distance_walked` 를 틱·trailWalked·찍는 조건·남은 몫 넘기기로 바꿈. 화면: ui_gap9.py(빠르기 7·2.8·1.2rem)·ui_zigzag9.py(0.5rem 구간 지그재그, 교실 걸음) → 지그재그에서도 자국이 이어 찍힘(전에는 0개), 세 빠르기는 전과 같음, 콘솔 오류 없음. 게이트 PASS. 리뷰(code-reviewer): 🔴 없음, 🟡 `trailCounts`·`trailWalked` 주석이 한 줄에 붙어 있던 것 바로잡음, 🟢 간격 px(`gapPx`)를 구간 시작에 한 번만 계산(틱마다 getComputedStyle 안 부름) 반영. 직전 커밋 대비 시험 함수 수 같음(8).
- 2026-12-13 7차 추가 2 구현 (승인 b1b1f80c36e41a18): 설계대로 `walk.js` 에 `TRAIL_GAP_REM`·`TRAIL_MIN_MS`·`TRAIL_MAX_MS`·`trailEveryMs`. 구간(stepTo 한 번)마다 빠르기가 같으므로 간격은 구간 시작에 한 번 정한다. 시험: test_b10_round7 상수 단언을 새 상수로, `test_trail_spacing_follows_distance_walked` 추가. 화면: ui_gap9.py(실제 코드, 빠르기 7·2.8·1.2rem, 자국 6종) → 세 빠르기 모두 자국이 겹치지 않고 띄어 보임(복도는 전과 같음), 콘솔 오류 없음. 게이트 PASS. 리뷰(code-reviewer): 🔴 없음. 🟡(남김, 설계 변경 필요) — stepTo 구간마다 타이머를 새로 시작해 구간이 간격보다 짧으면 자국이 0개, 꺾이는 곳에서 사이가 최대 1.6rem 까지 벌어짐(구조는 전과 같고, 교실 걸음에서 자국이 하나라도 찍히는 최소 구간이 0.4~0.5rem → 0.8rem 으로 길어짐). 고치려면 사람마다 지난 자국 이후 걸은 거리를 구간 너머로 이어 가게 설계 수정·재승인. 🟢 기록만: 새 시험은 소스 문자열 검사, FEATURES '다음 단계'의 'F77 (설계, 승인 대기)' 는 다음 설계 수정 때 고침.
- 2026-12-13 7차 추가 재설계 구현 (승인 8fa4956d95445482): 설계대로. 시험 test_b10_round7 잔상 단언에 `GHOST_SLIDE`·`--ghost-x`·`--ghost-y`·가로 부호 뒤집기·키프레임 `var()` 를 더함. 화면: 스크래치 ui_ghost_dirs.py(오른쪽·왼쪽·위·아래·비스듬히) → 다섯 방향 모두 잔상이 걷는 반대쪽에 남음, 콘솔 오류 없음. 게이트 PASS. 리뷰(code-reviewer): 🔴·🟡 없음, 🟢 원본 너비를 한 번만 읽어 `addGhost(mark, svg, width)` 로 넘김(반영).
- 2026-12-13 6차 코드 리뷰 반영(🔴 없음): 🟡 내 정보 저장 중 두 번 보내기·줄을 닫은 뒤 늦게 온 응답이 초점을 빼앗거나 숨은 폼에 오류를 남기던 것 → 요청 동안 저장 단추 막음, 닫힌 줄이면 초점·오류 안 건드림, 줄을 열 때 오류 지움. 🟡 이메일 못 불러올 때 브라우저 영어 오류가 보이던 것 → `api.js` 에 `errorText`(showError 도 이것을 씀). 🟡 누운 고양이 인형 지도를 설계대로 가로 10칸으로. 🟡 새 시험의 읽기 도우미를 `tests/block/static_helpers.py` 로(예전 파일은 범위 밖이라 그대로). 🟢 모니터 위 `bottom` 에 `--item-scale` 기본값, 쓰지 않던 `data-edit` 지움, 연필에 마우스를 올리면 지우개가 흰색이 되어 몸통과 구분이 없던 것 지움, 겹치던 `#ai-key` 단언 하나로. 리뷰가 짚은 확인 필요: 미정 50 표대로면 포스트잇(2.7→2.5칸)·꼬마전구(1.8→1.5칸)는 예전보다 조금 작아짐(사용자 확인), 설계서 '진열대 카드 그림 규칙은 그대로'와 달리 높이 막기를 더했고 먹을 것 칸을 오른쪽으로 옮김(다음 설계 수정 때 DESIGN 에 반영).
- 2026-12-13 6차 구현 (승인 a4b8982a4f7e5c9e). 구현에서 정한 것 — 먹을 것 칸을 책상 왼쪽에서 오른쪽(모니터 쪽부터 먹을 것·마실 것·피규어)으로: 스탠드가 모니터만큼 커져 왼쪽 묶음이 모니터를 많이 가렸다. 진열대 카드의 `.shelf-art :is(.monitor, .desk-item)` 너비 규칙은 더 구체적인 `.shelf-art svg.char`(3.2em)에 져서 쓰이지 않았다 — 그래서 세로로 긴 그림이 카드 그림 칸(5em)을 넘어 이름을 덮었다(4차 에너지 음료부터). 그 규칙을 `max-height: 3.6em` 으로 바꿨다. 시험: 예전 AI 키 화면 시험·5차 `--item-cell`·`--topper-cell` 시험·사기 창 '더 필요해요' 글 시험은 바뀐 동작에 맞춰 고쳤고(새 동작은 test_b10_round6.py), 책상 그림 너비 시험은 여러 줄 지도도 세게 정규식에 re.S 를 더했다(개수 31 그대로).
- 2026-12-12 5차 코드 리뷰 반영: 🔴 사기 창 책상 미리보기 고침(`:not(.desk *)`)이 우선순위를 올려 자국 미리보기 캐릭터를 5rem 으로 키움 → `:where(:not(.desk *))`. 🟡 크리스마스에 교실·매점에서 복도로 돌아오는 중에 시즌 클래스가 늦게 붙어 문이 밀리고 캐릭터·사람 자리가 어긋남 → `lobby.js` `load()` 가 처음 한 번 시즌을 함께 받아 `markSeasonHall` 을 문 자리 재기 전에(시즌을 못 받아도 복도는 열림). 🟡 픽셀 자국 이름을 CSS 에 다시 나열 → `.trail-mark:has(> .trail-art)` 한 규칙. 🟡 시즌 나누기 중복 → `shop-room.js` `splitSeason` 을 `shelfOrder`·`roomShelf` 가 함께 씀. 남긴 것(🟢): 자판기·전자레인지 불빛 프레임이 전체 크기 지도, 좁은 화면 CSS 값 반복.
- 2026-12-12 5차 구현 (승인 d2deb0843872960d). 구현에서 정한 것 — topper 는 모니터 가운데 대신 오른쪽 귀퉁이(가운데는 앉은 사람 눈을 가림), 아주머니 `keeper-nod` 도 갸웃과 같은 원인이라 1칸으로, 매점 사기 창 책상 미리보기 확대 버그(`.buy-preview svg.char` → `:not(.desk *)`)를 함께 고침, 시즌에는 둘째 쪽 이후 복도도 첫머리가 3.5rem 넓음(한 쪽 문 수를 모든 쪽이 같이 씀). 화면 작업을 네 갈래로 나눠 하는 동안 생긴 중간·자동 커밋은 하나로 합침.
- 2026-12-11 4차 코드 리뷰 반영: 🔴 매점 창 크기 바뀜 처리가 함께 있기(`shop-people.js`)가 정한 내 자리를 가게 앞으로 덮어써 앉은 자세로 떠 있던 것 → 함께 있기가 시작되면 shop.js 의 크기 처리는 쉼. 🟡 보고서 얼굴 사진을 볼 수 있는 사람만(떠난 완료자는 그린 모습만, B12 `_with_faces` 로 설계 위치에 맞춤, Block 시험 추가), 매점에서 동물을 사면 바로 따라오게(`startShopPeople(…, pets)` 의 `setPets`, `/api/me` 한 번만), 중복 도우미 `clamp`(walk.js)·`sameLook`(hall-people.js) 하나로. 🟢 자국 미리보기의 떼어진 칸 unobserve, 끄덕·갸웃 움직임 `var(--px)`, 안 쓰는 `--star` 토큰 지움. 남긴 것: 교실 상품에 털색이 있는 것이 없어 `RoomOrder.variant`·`set_item` 털색 분기는 '값이 오면 400' 으로만 쓰임, 판 14 이주는 INSERT OR IGNORE + DELETE 가 따로 커밋되지만 다시 돌려도 같은 결과(DESIGN '한 트랜잭션' 문구와 다름), 성적은 보고서에 보이는 반올림된 완료율로 매김(94.5% 는 A+ — 보이는 %와 도장을 맞춤), 매점에서 계단으로 나갈 때 보내던 신호를 기다리지 않고 나가기, 동물을 산 뒤 확인 창 단추가 '입어 보기'
- 2026-12-11 4차 구현 (승인 b0ac72c042169c5c). 구현에서 정한 것 — `/api/shop/buy` 에 옷·동물과 함께 `project_id` 가 오면 400(교실 것으로 잘못 산다고 여기지 않게), 복합기 메뉴는 `copier-menu.js` 로 나눔(minutes.js 는 `{ open }` 을 돌려줌), `look_catalog().items` 에 털색(`variants`)을 더함(꾸미기 애완동물 탭), NPC 모습은 `npc.js`(두건·앞치마·뽀글 머리 그림 포함), 산타·루돌프 오림은 창 위가 좁아 창턱 아래 벽에, 트리·눈사람은 교실 가구 그림을 그대로, 불꽃 이펙트는 앉은 사람 몸이 모니터에 가려 머리 옆에, 매점에 막 도착하면 진열대를 본 참이라 10초 동안 '보는 중', 금붕어 어항은 걷는 그림이 없어 따라다니지 않음, 앵무새는 나타나자마자 주인 어깨에. 병렬 작업 중 Stop 훅이 만든 자동 커밋들은 `git reset --soft` 로 풀어 이 기록과 함께 한 커밋으로 다시 묶음
- 2026-12-11 3단계 코드 리뷰 반영(사기 흐름·권한·한도·이주·CSP 는 문제 없음, 🔴 중복 3): (1) 털색 JSON 은 `shop.variants_json` 하나(진열대·교실 물건 응답), (2) 털색 단추는 `room-view.js` `coatButton` 하나(꾸미기 창·매점), (3) 층 크기 바뀜 감지는 `walk.js` `watchResize`(문턱 상수 이름), `pick`·`LANE_EPS_PX` 도 walk.js 로. 🟡: 벽난로는 한 사람(설계 '소파만 둘'), 소파로 걸어가는 중인 사람이 고른 자리(`seatX`)를 빼고 골라 두 사람이 겹쳐 앉지 않게, 매점에서 교실 상품을 산 뒤 산 교실을 먼저 '이미 있어요' 로 표시하고 창을 다시 채움(같은 교실에 또 눌러 409 나던 것, 고른 털색 유지), 참여자 검사는 B4 `require_participant` 그대로. 🟢: 쉼터를 다시 그려도 소파에 누가 있으면 TV 켜진 채, 꾸미기 창의 보드 다시 받기 실패도 오류로 보임. 함께: 390px 꾸미기 창에서 털색·넣어 두기 단추를 아래 줄로(이름이 한 글자씩 꺾이던 것). 남긴 것(🔵): 쉼터 줄 높이가 48px 미만으로 바뀌면 다시 자리 잡지 않음 — 머무는 시간이 끝나면 움직임
- 2026-12-11: 3단계 구현 (승인 6b918a41c2a244b7). 구현에서 정한 것 — 털색은 상품 데이터 `variants`(동물만, id·label)로 두고 진열대·`room_items` 응답에 `variants`·`season` 을 함께 보냄(창에서 털색 단추·🎄 표시). 사람 자세에 벽난로 손 쬐기 `warming`(뒷모습, 두 프레임)을 더함. 화면 모듈은 그림 데이터 `room-art.js`(스크래치 생성기로 만든 도트 지도, 줄 너비 Block 시험), 그리기 `room-view.js`, 매점 교실 칸 `shop-room.js` 로 나눔. 별 벽지·러그는 CSS 그라디언트로 그리기 어려워 픽셀 SVG(`img/wall-star.svg`·`rug-star.svg`). 매점 사기의 진열·값·잔액 확인과 코인 빼기는 `shop.charge` 하나를 B20·B21 이 함께 씀
- 2026-12-10: 사용자 요청 '완료되면 3단계까지 다 진행해줘' — 2단계 커밋(b01b5af4) 뒤 3단계 설계: FEATURES F40~F44·미정 33~38(첫 묶음 30개, 창문 풍경·토끼·앵무새·게임기·공 물어오기는 뺌), DESIGN B21 room(`src/room.py`, `src/routes/room_api.py`)·B20 `charge`·교실 칸·variants·B9 교실 API·B10 쉼터(`lounge.js`)·동물(`pets.js`)·그림(`room-art.js`)·꾸미기 창(`decor.js`)·wander 가구 쓰기·판 13(room_items). 승인 대기
- 2026-12-10 2단계 코드 리뷰 반영(버그·보안 문제 없음, 설계 불일치·중복 🔴 3): (1) B8 공개 인터페이스를 설계대로 `LOOK_OPTIONS`(바탕 값 목록) 하나로 — `check_look`·`look_catalog` 가 이것을 씀. B20 은 설계에 없던 공개 함수를 없애거나 숨김(`is_item` → `_owned_value` 가 `shop.item()`+칸 비교, `_price_on`·`_season_view`·`_parse_seasons`·`_parse_items`). (2) 상품 칸 목록은 shop 이 정함 — characters 의 무료 값 칸이 `shop.WEAR_SLOTS`·`DESK_SLOTS` 와 다르면 시작할 때 SystemExit, shop.js 의 책상 칸 대응은 `/api/me` 의 `look_catalog.desk_keys` 를 뒤집어 만듦, `HUMAN`·`NONE` 은 character.js 에서 export, 화면 `NO_DESK` 가 서버 `default_desk()` 와 같은지 Block 시험. (3) 탭 화살표 이동은 api.js `nextTabKey` 하나로(꾸미기·매점). 🟡: 판 12 이주가 예전 장부를 비켜 둔 뒤 끊기면 다음 시작이 영영 실패하던 것 → 비켜 둔 표가 있으면 그것을 원본으로 이어서(`_table_exists`, Block 시험 추가), 사기 실패 뒤 확인 창을 새 값으로 다시 채움(다시 불러오기도 실패하면 안내만), 시즌 지난 산 상품 입기 Block 시험, `_upsert` 가 읽기까지 한 트랜잭션에서(모습·책상 동시 저장 때 한쪽이 지워지던 것), 캐릭터를 저장해도 저장 안 한 책상 고름이 남게, 죽은 `labels`, `MAX_SALES` 이름, schema 장부 주석. 남긴 것(🔵): 나중에 shop_items.json 에서 상품을 빼면 그것을 입은 사람의 모습 저장이 400 — 상품을 빼지 않는다는 전제
- 2026-12-10: 2단계 구현. 구현에서 정한 것 — 새 그림 표는 `character.js`(760줄)에 넣지 않고 `look-art.js` 로 나눔(바탕·모자·옷 규칙·이펙트·책상 물건), 책상 상판은 교실·꾸미기·매점이 함께 쓰게 `desk-view.js`, 상품 그림은 `shop-art.js`, 눈은 `season.js`. `look_catalog` 에 상품 이름표(`items`, 시즌이 지난 것 포함 — 옷장에 이름을 보이려고)를 더함. 무료 모니터가 노트북이라 교실의 모든 책상이 노트북으로 바뀌고(입까지 보임), 모니터 1대가 예전 그림. 시험에서 코인 넣는 도우미는 `tests/conftest.give_coins` 하나로
- 2026-12-10: 사용자 결정 — 1단계 리뷰에서 남긴 네 가지(이메일 중복 안내·틀린 초대 링크도 잠금 횟수·메모 위 터치 스크롤 없음·완료 직전 급함 올려 코인 더 받기)는 모두 지금대로(FEATURES 미정 32). 이어서 2단계 설계: FEATURES F34~F39·미정 26~31(상품 첫 묶음 36개는 ASSETS '그리는 순서' 2단계), DESIGN B20 shop(`src/shop.py`, `src/data/shop_items.json`·`seasons.json`)·B8 look/desk·B9 `/api/shop*`·`/api/me/desk`·B10 그리기·판 12(characters.look_json·desk_json, inventory, coin_ledger purchase). 승인 대기
- 2026-12-10: 사용자 요청 '이메일로 비밀번호 찾기는 우선 임시로 닫아줘' — FEATURES F26·DESIGN B19 에 `RESET_BY_MAIL_OPEN = False`(코드 상수) 로 닫기를 적고 재승인(60a79d38f7400493) 뒤 구현. 다시 열려면 상수를 True 로 바꾸고 FEATURES F26 의 '임시로 닫는다' 문구를 고쳐 재승인 — 찾기 시험은 지금 상수를 True 로 바꿔 끼워(monkeypatch) 돌고 있어 열어도 그대로 쓸 수 있다. 닫으면: 로그인 화면 링크 숨김, `/forgot`·`/reset`·찾기·다시 정하기 API 404, 가입·내 정보 안내 글 바꿈. 사용자 결정(같은 날): 이메일은 필수에서 **선택**으로(가입에 없어도 됨, 내 정보에서 빈칸이면 지움)
- 2026-12-10 코드 리뷰 반영(🔴 없음): (1) `/reset` 은 로그인된 채 메일 링크를 열어도 보이게(바꾸면 세션 끊김). (2) 쪽지 `before` 는 아스키 숫자·`notes.NEWEST`(2**62) 이하만 — '²'·아주 큰 수가 500 내던 것 400 으로. (3) 답장 단추는 보낸 사람이 지금 쪽지를 쓸 수 있는 사람(받는 사람 목록)일 때만 — 관리자·반을 떠난 사람에게 답장하면 403. (4) notes.js: 응답을 기다리는 사이 탭을 옮기면 늦은 응답을 버림, 쪽지 한 쪽 크기 상수 PAGE_SIZE. (5) 시각 글자 `db.iso()` 하나로(accounts·notices·notes). (6) mailer 를 설계(B19)에 맞춤: `send -> None`, `send_reset_mail(settings, to, token, display_name)` 을 라우트가 백그라운드에서 부름, STARTTLS 실패 때 연결 닫기, 블록 시험 `test_b19_mailer.py`(가짜 SMTP). (7) 재설정 토큰 길이 상한 `MAX_TOKEN_LEN`(128)을 비밀번호 상한과 따로. 사용자 판단으로 남긴 것: 가입·이메일 바꾸기의 '이미 다른 계정이 쓰는 이메일' 안내가 주소 등록 여부를 알려 줌, 틀린 초대 링크 GET 도 잠금 횟수에 들어감(남이 링크로 잠금을 걸 수 있음), 메모 위에서는 터치 스크롤이 안 됨(touch-action none), 완료 전에 급함을 올려 코인을 더 받을 수 있음, 이메일을 바꿔도 이미 보낸 재설정 링크는 30분 동안 유효
- 2026-12-10: 오픈 리뷰 1단계 구현 (재승인 d60ac36063ea5df0 설계대로). 메모 옮기기 버그 원인: 메모를 누른 채(끌기 시작 전, 터치는 길게 누르기 0.28초 동안) 보드가 다시 그려지면(다른 사람의 변경·쓰는 중 신호로 판 버전이 바뀌어 3초 폴링이 보드를 다시 받음) 손에 든 메모 노드가 새 노드로 바뀌어 화면의 메모가 따라오지 않고, 놓으면 엉뚱한 자리로 옮겨졌다 — `render` 가 누르고 있는 동안(`moving`)은 새 보드를 `held` 에 두고 놓은 뒤 그리게 고침. 함께 `.memo { touch-action: none }`(브라우저가 터치 손짓을 스크롤로 가져가 pointercancel 로 끊는 것 막기). 메모 글자는 작은 포스트잇이 이미 12px 이라 '본문'인 크게 보기·쓰기 창을 16→14px 로. 쓰레기통 비우기(미정 21): 참여자에게도 단추를 보이되 꺼 두고 '담당자만 비울 수 있어요'. 초대 링크로 이미 참여한 사람은 확인 화면 없이 교실로. `mailer.reset_mail(to, link, display_name)` 은 설계대로 세 인자, 보내는 주소는 `send` 가 설정에서 붙인다. `notices.edit_notice` 는 설계대로 제목·본문 인자(ruff PLR0913·0917 noqa)
- 2026-12-10: 로컬 모델 시험(`TeamOffice/localLlmFeasibility`)도 사용자 결정으로 보류. sprintBoard 1단계는 F32 를 뺀 설계의 재승인(`승인 TeamOffice/sprintBoard`)을 기다린다. 작업 중인 코드(판 11·이메일·비밀번호 찾기 도메인·mailer)와 이 기록 줄은 재승인 전 가드가 스테이징을 막아 커밋 전 상태로 둔다 — 재승인 뒤 1단계 전체와 함께 커밋
- 2026-12-10: 1단계 설계 승인(6e852265d610b61f) 뒤 구현 시작 — 한 것: DB 판 11(`schema.sql`: users.email(부분 UNIQUE)·notices_seen_at, memberships.board_seen_at(판 올릴 때 지금 시각), password_resets·notes·notices 표, `db.py` SEEN_VERSION), `config.py` SmtpSettings·public_url(SPRINTBOARD_PUBLIC_URL·SMTP_* 읽기, `.env.example` 추가), `accounts.py` clean_email·signup 이메일 필수·set_email·email_of·request_password_reset(토큰 sha256 만 저장, 30분, 1시간 3번)·reset_password(다른 링크 끝냄·로그인 잠금 지움), `mailer.py`(B19 reset_mail·send·mail_ready), `/api/signup` 에 email, 시험의 signup 에 이메일·B9 가입 시험에 이메일 없으면 400, 판 고정 시험 10→11. 게이트 PASS(Unit·Block 382). 아직 안 한 것: 비밀번호 찾기 라우트·화면, 완료자=담당자·코인 차등, 쪽지·공지·새 일·블라인드·표정·초대 링크·가입 뒤 꾸미기·메모 버그·글자, 그에 맞는 시험, code-reviewer 리뷰(1단계 끝에 한 번)
- 2026-12-10: 사용자 결정 — 사진에서 할 일(F32)도 로컬 모델 feasibility 뒤로 미룬다. 설계에서 F32 를 빼 재승인 대기. 로컬 모델 시험은 새 요청 `TeamOffice/localLlmFeasibility` 에서
- 2026-12-10: 사용자 결정 — 로컬 모델 기능은 이번 1단계에서 빼고 feasibility 부터 본다. 설계에서 B16 local_llm·Ollama 추가 서버·공급자 환경변수를 지우고, F32 는 '사진에서 할 일'(지금 AI 키, Anthropic)으로 줄임
- 2026-12-10: 오픈 리뷰 요청(버그 3·기능 19). 사용자 결정 — 3단계로 나눠 단계마다 승인(1단계: 버그 + 작은 기능, 2단계: 캐릭터 꾸미기 확장·상점·캐릭터/책상 치장, 3단계: 교실 치장·애완동물·가구 모션), 이메일은 메일 발송까지(재설정 링크), 메모판 블라인드는 내 화면만, 완료 코인 급해요 3·곧 해요 2·여유 1(이미 받은 코인 그대로). 1단계 설계: FEATURES F26~F33 추가·F1·F2·F9·F12·F19·F24 변경·미정 21~25, DESIGN B16 local_llm·B17 notes·B18 notices·B19 mailer 추가, B1·B3·B4·B6·B7·B8·B9·B10·데이터 판 11 변경, ⚠️ 추가 서버 Ollama(선택, 11434). 2·3단계 에셋 제안은 `docs/ASSETS.md`. 메모 옮기기 버그의 원인은 아직 못 찾음(서버 PATCH·화면 끌기 코드는 있음) — 구현 때 화면에서 재현해 고친다. '휴지통 비움'은 이미 담당자용으로 있어 미정 21 로 확인 요청
- 2026-12-07: F3·F4·F25 구현 (재승인 d33e9c2f97e72bdc 설계대로). DB 판 10(`db.py` `INVITE_VERSION`, `_upgrade_rows` 로 예전 판 고치기 묶음): `projects.invite_code·invite_created_at·invite_created_by`(부분 UNIQUE), `join_failures`, `hall_presence`, 올릴 때 'pending' 줄 삭제. 초대 코드는 원문(정규화 8자) 저장, 화면에는 `ABCD-EFGH`. 형식이 틀린 입력(8자 아님·없는 글자)은 '8자예요' 안내만 하고 틀린 횟수로 세지 않는다(어떤 코드와도 맞을 수 없어서). 5번째로 틀리면 그 자리에서 잠금 안내(PermissionDenied). 맞는 코드를 넣어도 틀린 횟수는 지우지 않는다(맞는 코드로 횟수를 되돌려 가며 남의 코드를 맞혀 보지 못하게). 관리자도 참여자가 되려면 코드로 참여(관리자는 코드를 볼 수 있다). 예전 `/api/projects/<id>/join` 은 404, `POST /api/projects/<id>/members`(승인·거절)는 405. 사진 얼굴 주소는 `characters.with_photo_url` 로 모아 `character_json`·`hall_people` 이 같이 쓴다. 이름 말풍선 `nameBubble` 은 office.js 에서 character.js 로 옮겨 복도와 함께 쓴다. 복도의 불 꺼진 유리창·자물쇠·`승인 대기` 쪽지·knock 동작과 `padlock.svg`, 토큰 `--glass-dark` 는 지우고 불 켜진 유리 `--glass-lit` 을 기본으로. 복도 사람들: 쪽 배정은 '사람이 가장 적은 쪽'으로 한 번 정하면 쪽 수가 바뀔 때까지 그대로, 첫 쪽 왼쪽 끝은 매점 계단을 오르내려 드나든다, 옆 복도로 넘어갈 때는 사람 층도 함께 밀린 뒤 그 쪽 사람으로 바뀐다, 이야기는 아무도 안 걷거나 두 자리가 남을 때만 시작(1/3 유지). 문·계단으로 걷기 시작하면 복도 신호를 멈추고 떠날 때 `fetch keepalive` 로 나가기(걷는 동안 보낸 신호가 나가기보다 늦게 닿아 다시 남는 것을 막음), 탭을 닫으면(pagehide) 바로 나가기
- 2026-12-07 코드 리뷰 반영: (1) 틀린 초대 코드 기록을 한 트랜잭션(BEGIN IMMEDIATE) 안에서 다시 읽고 계산 — 밖에서 읽은 값으로 덮어써 걸린 잠금을 풀던 경쟁 상태를 고침(늦은 요청 흉내 Block 시험 추가), 잠금 안내 문구는 `_join_locked` 하나로. (2) 실패 횟수·잠금 규칙은 `accounts.next_failure_state`(잠금 분 `lock_minutes` 인자 추가)를 함께 쓰고 `invite_code.next_failure` 는 10분 창만 맡음. (3) 사진 얼굴 규칙은 `projects.can_see_photo` 하나로(`/avatars`·`hall_people`). (4) 교실·복도 돌아다니기 공용 도우미를 `walk.js` 로(`between`·`weightedChoice`·`pathLength`·`walkPath`·`removeWalker`·`forEachReady`), 교실 동작은 그대로. (5) 사람 층 CSS 를 `.people-layer` 로 합쳐 `#wander`·`#hall-people` 이 함께 씀(교실 층의 z-index 3 은 `.wander` 에 남김). (6) 터치로 복도 사람을 누르면 아래에 문·단추가 있으면 그것을, 없을 때만 이름을. (7) 관리자 API 교실 목록은 다시 이름 순. (8) 복도 신호는 한 번에 하나만 보내고, 떠날 때 보내던 신호가 끝난 뒤 나가기를 보냄
- 2026-12-07 확인 못 한 것: 실제 휴대폰 터치(390px 는 헤드리스 터치 흉내로만), 사람이 13명 넘는 복도(최대 12명 자르기는 코드·Block 문자열 시험으로만), 외부 터널 접속에서의 복도 신호. `code-reviewer` 리뷰는 이 차례에서 돌리지 않았다(커밋 전에 필요)
- 2026-12-07: 사용자 요청 — 복도에는 참여한 교실만, 참여는 담당자가 만든 초대 코드로(`프로젝트 참여` 단추, 요청·승인 없앰), 복도의 다른 사용자들이 함께 보이며 걷고 이야기. FEATURES F3·F4 변경·F25 추가, DESIGN B4·B13·B9·B10·데이터(판 10) 변경, 미정 16~20 은 기본값으로 적고 승인 때 확인 요청
- 2026-12-07: main 최신 코드로 서버를 다시 켜고 임시 터널 주소로 외부 접속 확인(첫 화면 200, 로그인은 안 해 봄)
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
- 2026-12-04 code-reviewer 리뷰 반영 (권한 우회·XSS·익명 메모 노출은 문제 없음으로 확인됨):
  - 🔴 이동 위치에 `Infinity`/`1e400`/`NaN` 이 들어가면 보드 응답 JSON 이 깨져 그 방이 안 열리던 문제 → 경계(`get_float`)와 규칙(`check_position`) 두 곳에서 유한한 값만 받음
  - 완료 칸 안에서 순서만 바꾸면 400 이던 문제 → 결과·완료자·완료 시각 유지
  - 설명만 고쳐도 "제목 수정"으로 남던 이력 → 실제로 바뀐 필드만 저장·기록("제목·설명 수정"), 바뀐 게 없으면 거부
  - 로그인 실패 기록: 아이디 형식이 아니면 기록 안 함, 읽기·쓰기를 한 트랜잭션으로
  - 업로드 그림: 픽셀 상한 2500만 → 1600만, JPEG draft·thumbnail 로 먼저 줄여 메모리 절약
  - 비밀번호가 바뀌면(본인 변경·관리자 초기화) 다른 세션이 끊기게 세션에 비밀번호 해시 표시값(`accounts.session_token`)을 함께 넣음
  - `carry_over` 가 같은 방·지금 스프린트·권한을 직접 확인, 읽기도 트랜잭션 안에서
  - `get_board`·`empty_board` 공통 조립을 `_board_payload` 로 합침, JS 공용 도우미(`byId`·`wireDialogCloses`·`act`)를 api.js 로 모음, 메모 색은 CSS 토큰 사용
  - 좁은 화면에서 포스트잇·메모 본문 14px 유지, HTTPS(쿠키 Secure) 일 때 HSTS 헤더
  - 시험 추가: 다른 방 사용자의 할 일·쓰레기통·이력·메모·회의록·버전 경로 403, 다른 방 스프린트 400, 무한대 위치 400, 비밀번호 초기화 후 세션 끊김, 사진 빼기, HSTS
- 2026-12-04 사용자 결정: 회의록 LLM 호출은 횟수 제한을 두지 않는다. 아이디별 로그인 잠금(남이 5번 틀려 5분 잠글 수 있음)도 지금대로 둔다.
- 2026-12-04 사용자 추가 요청: 스프린트를 이전 대비 무엇이 들어가고 개선됐는지 A4 한 장으로 정리, 사무실 프린터기를 누르면 보이게 → F20·B12 설계, 미정 10~12(분류 방식·LLM 총평·저장 방식) 기본값으로 적고 승인 대기
- 2026-12-04 사용자 추가 요청: 페이지 컨셉을 8비트 도트로, 범위는 전체 화면(질문에 대한 사용자 선택) → F21, 미정 13(도트 글꼴 Galmuri)·14(사진 얼굴 16×16) 기본값으로 적음. F20 과 함께 승인 대기
- 2026-12-04 F20·F21 구현: 보고서는 서버 렌더링(`report.html`), 인쇄는 브라우저 `window.print`(PDF 저장). LLM 연결을 회의록과 함께 쓰려고 B7 에 `llm_parser.response_json`·`service.run_llm` 을 공개(설계서엔 B12 가 `make_client` 만 쓴다고 적혀 있어 설계 보완 필요), `board.sprint_tasks` 공개(설계에 적힘). 글꼴은 Galmuri v2.40.4(OFL, 예약 이름 없음)로 바꾸고 Jua·Gowun Dodum 삭제. 픽셀 그림은 스크래치 스크립트(pixel_art.py)로 만든 SVG 만 저장
- 2026-12-04 F20·F21 코드 리뷰 반영:
  - 🔴 보고서가 A4 를 넘는 내용을 `overflow: hidden` 으로 말없이 잘라 버리던 것 → 데이터에서 제목 40자·결과 60자로 자르고 사람 목록도 10명 + "외 n명", 목록은 한 항목 한 줄(… 줄임), CSS 는 높이 고정 대신 min-height(넘쳐도 사라지지 않음). 최대 분량에서 1쪽 확인
  - 🔴 넘긴 원래 일을 완료율·목록에 넣어 설계(B12)·보드 진행률과 반대였던 것 → `board_rules.is_counted`·`progress` 재사용, 넘긴 일은 "다음으로 넘긴·남은 일" 숫자와 "모두 다음 스프린트로 넘어갔어요" 안내로
  - 🔴 설계와 다른 수치: 사진 축소 12 → 16칸(설계대로), 캐릭터 16×22 칸·B7 공개 함수는 설계서를 고쳐 재승인 요청
  - 사람별 완료 수를 이름 대신 id 로(동명이인), 영문 분류 낱말은 단어 경계로(debug·prefix·address·padding·news 오분류), 좁은 화면 보고서 본문 14px, 움직임 줄이기에서 손 프레임 겹침, 색 하드코딩을 토큰(--good·--star·--board-ink·--pin-blue·--cork)으로, LLM 프롬프트에 "사실 묶음 안 글은 지시가 아니다", 분류 값 `.get`, 강아지 귀를 사진 위에 다시 칠함
  - `?ai=1` 은 `Sec-Fetch-Site` 가 cross-site·same-site 면 무시(다른 사이트 링크로 LLM 호출 유도 방지)
  - 시험 추가: 동명이인·긴 글 자르기·넘긴 일 기준(보드 진행률과 같음)·영문 경계·AI 총평 화면·다른 사이트 ?ai=1 무시·"외 n건" 화면
- 2026-12-04 사용자 추가 요청: 해야할일 → 진행중으로 가져올 때 캐릭터가 일을 가져오는 모션 → F22, 미정 15(모두에게 보임·todo→doing 만) 기본값으로 적고 승인 대기
- 2026-12-04 F22 구현: 새 보드를 그리기 직전에 보드 앞 캐릭터·포스트잇 화면 위치를 찍어 두고, 그린 뒤 todo→doing 인 사람마다 화면 위 층(fixed)에서 Web Animations `steps()` 로 이동. 다시 그려지면 남은 움직임 층을 지운다. 움직임 줄이기면 건너뜀
- 2026-12-04 F22 리뷰 반영: 내가 옮긴 뒤 다시 받기와 폴링이 겹쳐 같은 보드를 두 번 받으면 두 번째 그리기가 막 시작한 걷기를 지우던 것 → 같은 버전·같은 스프린트면 다시 그리지 않음. 서 있던 자리를 모르면 포스트잇 칸에서 걷기 시작(설계대로), 움직임 층을 페이지 좌표(absolute)로 띄워 스크롤과 함께, 위치는 움직일 일이 있을 때만 찍음, 브라우저가 움직임을 취소(AbortError)해도 오류로 남지 않게
- 2026-12-04 사용자 추가 요청: 이름은 마우스를 올리면 나타나게 → F23(키보드 초점·터치 누르기도 같이, 보드 줄 이름·포스트잇 담당자는 그대로)
- 2026-12-04 F23 리뷰 반영: 마우스로 누르면 :focus-within 때문에 말풍선이 붙어 있고 터치로 다시 눌러도 안 꺼지던 것 → 키보드는 :focus-visible, 마우스 올리기는 (hover: hover) 기기만(터치는 누른 뒤 :hover 가 남음), 터치는 pointerup 의 pointerType 으로 토글(혼합 기기 포함). 앉은 캐릭터 라벨에 진행 수, 말풍선 aria-hidden(이중 읽기 방지). 다시 그려도 초점·터치로 켠 이름 되살림. 말풍선 최대 폭·말줄임, 꼬리 붙임, 진행 글 14px. 설계서 문구 보완 → 2026-12-04 재승인(82e04b1014037c5b)
- 개발 도구: `.venv` 에 pytest·ruff·pylint·fonttools·brotli(글꼴 줄이기)·playwright(화면 확인) 설치. requirements.txt 에는 실행 의존성만.

## 다음에 할 일
- [x] **결정됨 (8차 F84, 2026-12-13)**: 모니터 위 인형·선인장·리스(sit)가 앉은 사람 오른쪽 눈을 조금 가리는 것은 괜찮다 — 자리 그대로
- [x] 8차 2단계(F87~F91) 설계 승인(2026-12-13, 0c182e887719502f)·구현·게이트·화면 확인·code-reviewer·커밋
- [x] **결정됨 (2026-12-13)**: 쉼터 자동 자리가 촘촘해 키 큰 가구가 뒤 가구를 가리는 것은 바꾸지 않는다 — 사용자가 `가구 옮기기` 로 직접 옮긴다
- [x] 8차 3단계(F92 가구 옆모습 돌리기) 설계 승인(2026-12-13, 141a3ce6dedba22c)·구현·게이트·화면 확인·code-reviewer·커밋
- [ ] 다른 가구 옆모습은 사용자가 원하면 다음 설계(지금은 4종만, FEATURES 범위 밖)
- [x] 5차 설계 승인(2026-12-12, d2deb0843872960d)
- [x] 5차 core: `shop.DESK_SLOTS` 에 topper, `characters.FREE_DESK`·`DESK_KEYS` 에 topper, 데이터 파일 상품 57개(158개), `desk-view.js` NO_DESK topper, 시험 더함(test_look_rules topper·test_b8 예전 책상 none·test_b20 topper 사기·네 칸 21개). `pytest -q tests` → 614 통과·2 실패(그림 표 시험 — 화면 그림 작업 중이라 예상된 실패)
- [x] 5차 옷 10·모자 11 그림(`look-art.js` OUTFIT_RULES·HATS_EXTRA, 사람·고양이 앞·옆·뒤 화면 확인, 우산·마법사 모자는 옆모습 따로)
- [x] 5차 이펙트 14·자국 14 그림(`look-art.js` EFFECTS·TRAILS, `character.js` drawTrailSprite·spriteB), 자국 미리보기 고침(F64: `stepTo` trail 선택값·em 크기·`--trail-life`, 그리고 `trailPreview` 가 붙기 전 카드의 관찰을 끊던 버그를 `queueMicrotask(forgetDetached)` 로), 1440·390 캡처에서 21종 모두 보임
- [x] 5차 책상(F61·F62): `.desk-items` `--item-cell` 0.6, topper 8종(`look-art.js` DESK_ITEMS·BLINKS), `.monitor-slot` 위 오른쪽 귀퉁이에 얹음(가운데는 앉은 사람 눈을 가려서 — 설계에서 바꾼 점), 꾸미기 `모니터 위` 칸, 4차부터 있던 매점 사기 창 책상 미리보기 확대 버그(`.buy-preview svg.char` 가 모니터·컵까지 키움) 고침. 잰 비율(물건÷모니터 높이): 김밥 0.27·핫초코 컵 0.27·우유 0.38·스탠드 0.49
- [x] 5차 매점 장면·눈사람·갸웃(F57~F60·F65), 게이트·화면 확인·code-reviewer·로컬 커밋 하나로 정리(2026-12-12)
- [x] 6차(F66~F69) 설계 승인(2026-12-13, a4b8982a4f7e5c9e)·구현·게이트·화면 확인·code-reviewer·로컬 커밋
- [ ] 사용자 확인: 높이 표(미정 50) 숫자 조정 여부(포스트잇·꼬마전구는 예전보다 조금 작아짐), 모니터 2대 책상에서 컵라면이 오른쪽 모니터 받침에 조금 겹침. 5차에서 남은 것 — 390px 매점 설비가 작음(자판기 약 20px), 1440 오른쪽 테이블이 트리 받침 앞에 겹쳐 그려짐
- [x] F23 구현·시험·화면 확인
- [x] F22 구현·시험·화면 확인
- [x] F20·F21 구현·시험·화면 확인
- [x] F20·F21 코드 리뷰 반영
- [x] 설계서 보완(B7 `response_json`·`run_llm`, 캐릭터 16×22, 보고서 숫자 정의·한 줄 목록·사람 10명·`?ai=1` 같은 사이트만) 적음 → 2026-12-04 재승인(e98e932fe737cd2e), 코드 변경 없음
- [ ] 사용자: `.env` 에 `FLASK_SECRET_KEY` 넣기, (선택) `ANTHROPIC_API_KEY`·`CLOUDFLARE_TUNNEL_TOKEN`, 외부 공개 시 `SPRINTBOARD_COOKIE_SECURE=true`
- [ ] 사용자: `cloudflared` 설치 후 `./tunnel.sh` 로 외부 접속 확인 (F17 실확인)
- [ ] 실제 휴대폰에서 길게 눌러 끌기 확인 (12-10 메모 옮기기 고침도 함께)
- [ ] (비밀번호 찾기를 다시 열 때만) `mailer.RESET_BY_MAIL_OPEN` 을 True 로 하는 설계 재승인 뒤, 사용자가 환경변수 파일에 SPRINTBOARD_PUBLIC_URL·SMTP_HOST·SMTP_USER·SMTP_PASSWORD·MAIL_FROM 을 넣고 실제 메일 받기 확인 — 2026-12-10 부터 임시로 닫혀 있어 지금은 할 일 아님
- [x] 오픈 리뷰 2단계(캐릭터 꾸미기 확장·상점·캐릭터/책상 치장) 설계 → 승인 → 구현 (2026-12-10)
- [x] 3단계(교실 치장·애완동물·가구 모션) 설계 → 승인 → 구현 (2026-12-11)
- [x] 4차 피드백(F45~F56) 설계 → 승인 → 구현·리뷰 (2026-12-11), 로컬 커밋
- [ ] push: 사용자가 push 하자고 하면 `.git/claude-no-push` 를 지우고 origin 에 올림 (2026-12-11 사용자 결정으로 멈춤)
- [ ] 실행 중인 서버(포트 5006)는 판 14 로 올리려면 다시 켜야 함 — 켤 때 교실 동물이 산 사람에게 옮겨짐
- [ ] (사용자 확인) 동물을 산 뒤 확인 창 단추 '입어 보기' 문구, 390px 매점에서 테이블이 가판대와 겹치는 것, 불꽃 이펙트 머리 옆 위치 화면 확인
- [x] 설계서에 구현 중 덧붙인 공개 인터페이스(`clear_upload`·`DELETE /api/me/character/image`·`empty_board`·`shares_project`·`session_token` 등) 적음 → 2026-12-04 재승인(22a94cba931fe323), 코드 변경 없음
- [x] 사용자 결정(2026-12-04): 회의록 LLM 호출 횟수 제한 없음, 아이디별 로그인 잠금 악용 위험은 그대로 받아들임
- [ ] (선택) 서비스로 상시 실행하려면 systemd 유닛 — 범위 밖이라 필요하면 요청

- [x] 2026-12-05: 검증중 칸 없앰(판 5 이전 검증중 일은 진행중으로), 상태는 끌어서만, 담당자 맡기기, 할 일 댓글(B14), 이력에서 옮김 뺌, `+N Day`,
  얼굴만 보이는 포스트잇·자연스러운 기울기, 세 색 완료도, 사람 수별 책상 줄, 막 적은 글 정리(AI·줄마다), 내 정보 AI 키, 복사기 보고서 팝업, 대화상자 X 닫기
  — 시험 323개 통과, 1440·900·390px 화면 확인
- [x] 2026-12-05: Memo 제목 글자 줄임(fs-6 → fs-4), 완료도 범례 글자 뺌·해야할일 칸 까만색 — 시험 통과, 1440·900·390px 화면 확인
- [x] 2026-12-05 (판 7): 잠깐 넣었던 모둠 책상 배치(판 6 `projects.desk_layout`·줄/모둠 단추)를 사용자 요청으로 뺐다. 책상은 줄 배치 하나.
  판 6 DB 는 열 때 그 칸을 지운다(`test_version_6_desk_layout_column_is_dropped`) — 시험 324개 통과
- [x] 2026-12-06: 로비의 들어갈 수 없는 교실은 불을 끄고(어두운 유리창) 두 문짝 사이에 작은 자물쇠(`img/padlock.svg`)를 건다.
  자물쇠를 누르면 걸어가 덜컹거린 뒤 참여 요청 (문 자체는 누르지 않음). 폴리스 라인(ACCESS DENIED)·`참여 요청` 쪽지는 뺐다 (`승인 대기` 쪽지는 남김)
- [x] 2026-12-06: 회의록 창 제목 `회의에서 나온 할 일 등록하기`·`AI로 할 일 뽑기`, 녹음 안내 글 뺌.
  자세히 보기: 제목·설명은 눌러서 그 자리에서 고치기(고치기 접이 칸 뺌), `담당자 지정하기`는 얼굴+이름 단추, 빈 댓글 안내·댓글 예시 글 뺌,
  이력은 X 옆 시계 단추로 여는 따로 창. 쓰레기통: 개수 딱지 대신 4개부터 종이가 솟고 8개부터 넘침, 되살리기는 둥근 화살표 아이콘,
  담당자 `쓰레기통 비우기`(판 8 `tasks.purged_at`, 지우지 않음). 지난 스프린트는 오늘 날짜로 판단(`is_past`), '볼 수만 있어요' 딱지 뺌.
  보고서: 오른쪽 위 인쇄·저장 아이콘, `뽑은 날`·`첫 스프린트라 비교 없음` 글 대신 날짜만 오른쪽 위·왼쪽 아래. 스프린트 바꾸기 연출은
  위에서 본 지우개가 ／ 선을 따라, 마커가 ＼ 선을 따라 대각선으로 오가며 ease-in-out 으로 나타났다 사라진다. 복도 자물쇠는 오른쪽 문짝 손잡이에.
  1440px·390px 에서 확인 (DB 사본)
- [x] 2026-12-06: 스프린트 바꾸기 연출 느리게(지우기 2.6초·쓰기 2.8초), 교실 나가기 느리게(걸음 4.5rem/s, 복도에서 문 열고 천천히 나와 잠깐 뒤 닫힘).
  확인은 브라우저 팝업 대신 도트풍 확인 창(`askConfirm`, 참여 요청·쓰레기통 비우기·메모 떼기·내보내기). 복도는 문 옆에 벽을 두고 교실 창문
  (그냥 유리·커튼·묶은 커튼·화분·선인장·블라인드·그림, 교실 번호로 정함). 화면 이름 TeamSchool, `Create Class` → `프로젝트 추가`,
  위 막대의 내 캐릭터는 얼굴, 나가기는 아이콘. 1440·1024·390px 에서 확인 (DB 사본).
- [x] 2026-12-06: 코인·매점(F24). 판 9 `coin_ledger` — 할 일을 완료한 사람에게 1개(한 일에 한 번, 이월 사슬의 처음 일로 셈, 걷지 않음),
  판 9 로 올릴 때 이미 완료한(버리지 않은) 일도 1개씩. 위 막대에 내 코인(동전+수, 받으면 돌고 `코인 +1`). 복도 바닥 가운데 아래 화살표 → 매점(`/shop`):
  계단으로 내려와 가게 앞에 서고, 셔터에 `준비중..` 쪽지만. 상품은 넣지 않는다 (2026-12-06 사용자: 상품은 나중에 정리해서 따로 요청).
  1440·1024·390px 에서 확인 (DB 사본)
- [x] 2026-12-06: 복도 교실 사이 벽 넓힘(`--door-slot` 20rem·휴대폰 16rem, 창문 기본 7rem — 1440px 에서 창문↔다음 문 12px → 54px).
  매점 표시를 바닥 화살표에서 복도 아래로 이어지는 계단 입구 + 노란 `↓ 매점` 표지판으로 바꿈 (계단에 들어서며 사라지고, 돌아오면 계단을 올라옴).
  옆 복도로 밀리는 문은 `.hall-view` 에서 자른다. 1440·1024·390px 에서 확인 (DB 사본)
- [x] 2026-12-06: 매점 계단을 복도 아래(튀어나와 어색함)에서 복도 오른쪽 끝으로 옮김: 기둥 너머 벽에 뚫린 계단 입구(`stairwell.svg`) + 위 `↓ 매점` 표지판,
  옆 복도로 넘어가도 그 자리. 내려갈 때는 뒷모습으로 들어서 첫 디딤판 아래로 가라앉고(`sinkAt`), 올라올 때는 거꾸로. `stairs-down.svg` 지움.
  로비 화면 폭 80rem(1440·1280px 한 쪽 3개, 창문↔다음 문 51px), 휴대폰은 좌우 여백을 줄여 교실 하나 + 계단. 1440·1280·1024·390px 에서 확인 (DB 사본)
- [x] 2026-12-06: 교실이 늘면 복도가 오른쪽으로 길어지므로 매점 계단을 복도 첫머리(첫 쪽 복도 맨 왼쪽, 첫 교실 앞)로 옮김 — 첫 쪽 문들과 함께
  밀려 간다. 기둥·노란 `매점` 표지판을 빼고, 매점의 올라가는 계단처럼 글자 없이 아래쪽 초록 화살표만. 1440·1280·1024·390px 에서 확인 (DB 사본)
- [x] 2026-12-06: 벽에 뚫린 계단 입구는 오르는지 내려가는지 모호하고 벽과 마감이 어색해, 옆에서 본 내려가는 계단으로 다시 그림:
  복도 바닥·바닥 선·굽도리를 한 단씩 왼쪽 아래로 내려 복도 아래 끝 밖으로 이어지게(같은 무늬라 이음매가 맞음), 내려갈수록 어둡게,
  벽에 같은 기울기 난간(`stair-rail.svg`). 내 캐릭터는 계단을 따라 왼쪽 아래로 걸어 내려가 사라지고 올라올 때는 거꾸로
  (`sinkAt`·`stairwell.svg` 지움, `.hallway` 다시 `overflow: hidden`). 1440·1280·1024·390px 에서 확인 (DB 사본)
- [x] 2026-12-06: r2p 에 올리기 전 r2p 린트 규칙 맞춤 — 긴 줄(주석·문서 문자열·문자열) 접기, 바꾼 파이썬 파일 `ruff format`,
  import 순서, `db.COINS_VERSION` 상수(판 9 코인 채우기 조건의 매직 넘버). pylint 중복 검사에 걸린 회의록·막 적은 글 정리의
  출력 스키마 뼈대를 `llm_parser.items_schema` 하나로 합침(만들어지는 스키마는 전과 같음). 동작 변화 없음 — ruff·중복 검사 통과, 시험 340개 통과
- [x] 2026-12-06: 로컬에서만 하던 12-05~06 작업을 r2p 에 올림(a8f51e2), 사용자가 바뀐 기능 명세·설계를 재승인(49e7671cc39d20a1)

## 알려진 문제·주의사항
- 내 AI 키는 표준 라이브러리만으로 감춘다(HMAC-SHA256 키 흐름 + HMAC 꼬리표). `FLASK_SECRET_KEY` 를 바꾸면 등록한 키는 '다시 등록해 주세요'로 보인다.
- 임시 터널 주소(trycloudflare.com)는 켤 때마다 바뀐다. 고정 주소는 Cloudflare 에 연결된 도메인이 필요하다.
- `SPRINTBOARD_COOKIE_SECURE=true` 이면 http://localhost 로는 로그인 쿠키가 안 남는다 (터널 HTTPS 주소로 접속).
- 메모 익명성: 화면·API 에는 작성자가 없지만 DB(`memos.author_id`)에는 남는다 (FEATURES 미정 8, 떼기 권한 때문).
- 휴대폰 끌기는 `touchmove` 기본 동작을 막아 스크롤과 겹치지 않게 했지만 실제 기기(특히 Android Chrome 의 pointercancel)에서는 확인 못 함.
- 폴링은 3초마다 버전만 묻고, 바뀌었을 때만 보드 전체를 받는다.
