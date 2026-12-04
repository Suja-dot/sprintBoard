# sprintBoard

프로젝트마다 사무실(또는 교실)이 있고, 그 방의 화이트보드에 스프린트 할 일을 포스트잇으로 붙여 함께 관리하는 팀 대시보드.
참여자는 2D 캐릭터로 보이며, 진행 중인 일이 있으면 자리에 앉아 일하고 없으면 보드 앞에 서서 보드를 바라본다.

## 문서
- [기능 목록](docs/FEATURES.md) · [설계서](docs/DESIGN.md) · [진행 상황](docs/PROGRESS.md) · [승인 이력](../../APPROVALS.md)

## 환경 설정
```bash
cd TeamOffice/sprintBoard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env    # 그다음 .env 에 값을 채운다 (각 변수 설명은 .env.example 주석 참고)
```
- `FLASK_SECRET_KEY` 는 꼭 넣는다: `python3 -c "import secrets; print(secrets.token_hex(32))"`
- 회의록을 LLM 으로도 뽑으려면 `ANTHROPIC_API_KEY` 를 넣는다 (없으면 규칙 파서만).

## 처음 한 번: 관리자 계정 만들기
```bash
.venv/bin/python -m src.manage create-admin <아이디> [이름]   # 비밀번호는 물어본다
```
관리자는 `/admin` 에서 프로젝트 방을 만들고 담당자를 정한다. 다른 사람은 `/signup` 으로 가입한 뒤
로비에서 방에 참여를 요청하고, 그 방 담당자가 `담당자 관리` 화면에서 승인하면 들어갈 수 있다.
첫 스프린트도 담당자가 `담당자 관리` 화면에서 만든다.

## 실행
```bash
./run.sh          # http://localhost:5006 (포트는 ports.json, FRONTEND_PORT 로 임시 변경 가능)
```
서버는 127.0.0.1 에만 열린다. 밖에서 접속하려면 아래 터널을 함께 켠다.

## 외부 접속 (Cloudflare Tunnel)
1. `cloudflared` 설치: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
2. `.env` 에 `SPRINTBOARD_COOKIE_SECURE=true` 를 넣고 서버를 다시 켠다 (HTTPS 에서만 로그인 쿠키를 보냄).
3. 다른 터미널에서 `./tunnel.sh`
   - `CLOUDFLARE_TUNNEL_TOKEN` 이 없으면 임시 주소 `https://<무작위>.trycloudflare.com` 이 출력된다 (켤 때마다 바뀜).
   - 고정 주소를 쓰려면 Cloudflare 계정에 도메인을 연결하고, Zero Trust → Networks → Tunnels 에서 터널을 만든 뒤
     Public Hostname 의 서비스를 `http://localhost:5006` 로 지정하고 토큰을 `.env` 의 `CLOUDFLARE_TUNNEL_TOKEN` 에 넣는다.

## 쓰는 법 (요약)
- 포스트잇은 끌어서 옮기거나(휴대폰은 길게 누른 뒤 끌기), 눌러서 상세 창의 상태 버튼으로 옮긴다. 옮긴 사람은 이력에 남는다.
- 진행중으로 가져가면 옮긴 사람이 담당자가 된다. 다른 사람 줄에 놓거나 상세 창에서 담당자를 고를 수 있다.
- 완료로 옮기면 결과 입력 창이 뜬다 (한 줄 이상 필수).
- 화이트보드 오른쪽 아래 쓰레기통에 끌어 놓으면 버려지고, 쓰레기통을 누르면 버린 사람·이유를 보고 되살릴 수 있다.
- 회의록: `- [ ] 할 일`, `TODO: …`, `할 일: …`, `## 액션 아이템` 아래 글머리표를 할 일로 뽑는다.
  우선순위 표시는 `[높음]`·`[보통]`·`[낮음]`, `(P1)`~`(P3)`, 끝의 `!`(높음). 회의록에서 붙인 일의 요청자는 ALL.
- 메모판: 화이트보드 옆에 메모를 붙인다. 기본은 익명이며, 익명 메모의 작성자는 누구에게도 보이지 않는다.
- 스프린트 정리: 사무실 바닥의 프린터기를 누르면 지금 보고 있는 스프린트가 A4 한 장으로 새 탭에 나온다(이전 스프린트 대비 숫자, 새 기능·개선·버그 수정·기타로 나눈 완료 목록, 넘어갈 일, 사람별 완료 수). '인쇄 · PDF 저장'으로 종이나 PDF 로 남기고, LLM 키가 있으면 'AI 총평 넣기'로 총평·핵심 3줄을 넣을 수 있다.

## 테스트
```bash
.venv/bin/python -m pytest tests/unit     # Unit Test
.venv/bin/python -m pytest tests/block    # Block Test
```

## 글꼴
화면은 8비트 도트풍이다. `src/static/fonts/` 의 Galmuri11·Galmuri14 는 SIL OFL 1.1 도트 글꼴을 한글 2350자로 줄인 것이다 ([README](src/static/fonts/README.md)).
