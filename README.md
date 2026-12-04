# sprintBoard

<!-- 한 줄 설명 -->

## 문서
- [기능 목록](docs/FEATURES.md) · [설계서](docs/DESIGN.md) · [진행 상황](docs/PROGRESS.md) · [승인 이력](../../APPROVALS.md)

## 환경 설정
```bash
cd TeamOffice/sprintBoard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env    # 그다음 .env 에 값을 채운다 (각 변수 설명은 .env.example 주석 참고)
```

## 실행
```bash
# 구현 후 작성
```

## 테스트
```bash
.venv/bin/python -m pytest tests/unit     # Unit Test
.venv/bin/python -m pytest tests/block    # Block Test
```
