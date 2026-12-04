"""회의록 LLM 파서 단위 시험: 가짜 client 로 응답 처리와 규칙 대체를 본다."""

import json
from types import SimpleNamespace

import pytest

from src.minutes import service
from src.minutes.llm_parser import ParseError, parse_llm
from src.models import PRIORITY_HIGH, PRIORITY_LOW
from tests.conftest import make_settings


class FakeClient:
    def __init__(self, text: str, stop_reason: str = "end_turn") -> None:
        self.calls = []
        block = SimpleNamespace(type="text", text=text)
        self.response = SimpleNamespace(stop_reason=stop_reason, content=[block])
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


def test_parses_structured_items():
    payload = {
        "items": [
            {"title": " 배포  준비 ", "priority": "high"},
            {"title": "문서", "priority": "low"},
            {"title": "", "priority": "low"},
        ]
    }
    client = FakeClient(json.dumps(payload))
    candidates = parse_llm("회의 내용", client, "test-model")
    assert [(c.title, c.priority) for c in candidates] == [
        ("배포 준비", PRIORITY_HIGH),
        ("문서", PRIORITY_LOW),
    ]
    call = client.calls[0]
    assert call["model"] == "test-model"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert "회의 내용" in call["messages"][0]["content"]


def test_not_json_raises():
    with pytest.raises(ParseError):
        parse_llm("x", FakeClient("그냥 글"), "m")


def test_refusal_raises():
    with pytest.raises(ParseError, match="거절"):
        parse_llm("x", FakeClient("{}", stop_reason="refusal"), "m")


def test_wrong_shape_raises():
    with pytest.raises(ParseError):
        parse_llm("x", FakeClient(json.dumps({"tasks": []})), "m")


def test_no_key_falls_back_to_rules(tmp_path):
    result = service.extract_candidates("- [ ] 규칙으로 뽑힘", make_settings(tmp_path), True)
    assert result.parser_used == "rule"
    assert "키" in result.fallback_reason
    assert result.candidates[0].title == "규칙으로 뽑힘"


def test_llm_failure_falls_back_to_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "make_client", lambda _key: FakeClient("not json"))
    result = service.extract_candidates("TODO: 대신 뽑힘", make_settings(tmp_path, "k"), True)
    assert result.parser_used == "rule"
    assert "규칙으로 대신" in result.fallback_reason
    assert result.candidates[0].title == "대신 뽑힘"


def test_llm_success_used(tmp_path, monkeypatch):
    payload = json.dumps({"items": [{"title": "LLM 결과", "priority": "normal"}]})
    monkeypatch.setattr(service, "make_client", lambda _key: FakeClient(payload))
    result = service.extract_candidates("자유 형식 회의록", make_settings(tmp_path, "k"), True)
    assert result.parser_used == "llm"
    assert result.fallback_reason is None
    assert result.candidates[0].title == "LLM 결과"


def test_rules_when_llm_not_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "make_client", lambda _key: pytest.fail("LLM 을 부르면 안 됨"))
    result = service.extract_candidates("- [ ] 하나", make_settings(tmp_path, "k"), False)
    assert result.parser_used == "rule"
