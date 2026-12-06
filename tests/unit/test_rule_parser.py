"""회의록 규칙 파서 단위 시험."""

import pytest

from src.errors import ValidationError
from src.minutes.rule_parser import parse_rules, split_priority
from src.minutes.service import MAX_MINUTES_BYTES, decode_minutes, readable_minutes
from src.models import PRIORITY_HIGH, PRIORITY_LOW, PRIORITY_NORMAL

MINUTES = """# 12/4 주간 회의
참석: 수진, 민수
## 논의
- 로그인 화면이 느리다는 의견
- [ ] 로그인 API 캐시 붙이기 [높음]
- [x] 지난주 배포 확인
TODO: 배포 스크립트 정리 (P3)
할 일: 회의록 템플릿 공유!

## 액션 아이템
1. 디자인 시안 받기
- QA 일정 잡기 (낮음)
- [ ] 로그인 API 캐시 붙이기

## 다음 회의
- 다음 주 목요일
"""


def titles(text):
    return [(c.title, c.priority) for c in parse_rules(text)]


def test_finds_checkbox_todo_and_action_section():
    assert titles(MINUTES) == [
        ("로그인 API 캐시 붙이기", PRIORITY_HIGH),
        ("배포 스크립트 정리", PRIORITY_LOW),
        ("회의록 템플릿 공유", PRIORITY_HIGH),
        ("디자인 시안 받기", PRIORITY_NORMAL),
        ("QA 일정 잡기", PRIORITY_LOW),
    ]


def test_ignores_bullets_outside_action_section_and_checked_items():
    found = [title for title, _ in titles(MINUTES)]
    assert "로그인 화면이 느리다는 의견" not in found
    assert "지난주 배포 확인" not in found
    assert "다음 주 목요일" not in found


def test_standalone_label_starts_section():
    text = "할 일:\n- 문서 정리\n- 테스트 추가 [P1]\n"
    assert titles(text) == [("문서 정리", PRIORITY_NORMAL), ("테스트 추가", PRIORITY_HIGH)]


def test_source_line_numbers():
    candidates = parse_rules("안녕\n- [ ] 첫째\n")
    assert candidates[0].source_line == 2


def test_empty_minutes_gives_nothing():
    assert parse_rules("") == []
    assert parse_rules("그냥 이야기만 했다.\n결정 없음.") == []


def test_long_title_is_cut():
    candidates = parse_rules("- [ ] " + "가" * 150)
    assert len(candidates[0].title) == 100


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("서버 점검 [높음]", ("서버 점검", PRIORITY_HIGH)),
        ("서버 점검 (p2)", ("서버 점검", PRIORITY_NORMAL)),
        ("서버 점검!!", ("서버 점검", PRIORITY_HIGH)),
        ("서버 점검", ("서버 점검", PRIORITY_NORMAL)),
        # 보드에 보이는 이름으로 적어도 같은 우선순위
        ("서버 점검 [급해요!]", ("서버 점검", PRIORITY_HIGH)),
        ("서버 점검 (급해요)", ("서버 점검", PRIORITY_HIGH)),
        ("서버 점검 [보통이에요]", ("서버 점검", PRIORITY_NORMAL)),
        ("서버 점검 [곧 해요]", ("서버 점검", PRIORITY_NORMAL)),
        ("서버 점검 (곧해요)", ("서버 점검", PRIORITY_NORMAL)),
        ("서버 점검 [여유 있어요]", ("서버 점검", PRIORITY_LOW)),
        ("서버 점검 (여유)", ("서버 점검", PRIORITY_LOW)),
    ],
)
def test_split_priority(text, expected):
    assert split_priority(text) == expected


def test_decode_utf8_and_cp949():
    assert decode_minutes("회의록".encode()) == "회의록"
    assert decode_minutes("회의록".encode("cp949")) == "회의록"


def test_decode_rejects_too_big_and_empty():
    with pytest.raises(ValidationError, match="200KB"):
        decode_minutes(b"a" * (MAX_MINUTES_BYTES + 1))
    with pytest.raises(ValidationError, match="비어"):
        decode_minutes(b"   ")


VTT = """WEBVTT
Kind: captions

1
00:00:01.000 --> 00:00:04.000
<v 민지>로그인 화면은 이번 주에 다듬을게요</v>

2
00:00:04.500 --> 00:00:07.000
<v.loud 철수>TODO: 배포 스크립트 정리
"""

SRT = """1
00:00:01,000 --> 00:00:03,000
- [ ] 알림 문구 고치기

2
00:00:03,000 --> 00:00:05,000
- [ ] 알림 문구 고치기
"""


def test_subtitle_transcripts_keep_only_spoken_lines():
    """화상회의 자막(.vtt·.srt)은 번호·시각·머리말을 빼고 말한 줄만, 말한 사람은 '이름: ' 으로
    남긴다.
    """
    assert (
        readable_minutes(VTT)
        == "민지: 로그인 화면은 이번 주에 다듬을게요\n철수: TODO: 배포 스크립트 정리"
    )
    assert readable_minutes(SRT) == "- [ ] 알림 문구 고치기"  # 겹친 자동 자막 줄은 하나로
    assert [c.title for c in parse_rules(readable_minutes(SRT))] == ["알림 문구 고치기"]
    plain = "# 회의\n1\n- [ ] 그대로 둔다\n시간 10:30 에 만나요"
    assert readable_minutes(plain) == plain  # 보통 회의록(숫자만 있는 줄 포함)은 그대로
