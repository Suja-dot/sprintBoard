"""B12 LLM 총평 단위 시험: 가짜 client 로 응답 처리와 규칙 대체."""

import json
from types import SimpleNamespace

import pytest

from src import report_llm
from src.minutes import service
from src.minutes.llm_parser import ParseError
from tests.conftest import make_settings

REPORT = {
    "sprint": {"number": 2},
    "previous": {"number": 1},
    "stats": [{"label": "완료한 일", "now": 2, "before": 1}],
    "done_tasks": [
        {"id": 1, "title": "회의", "result": "끝"},
        {"id": 2, "title": "정리", "result": ""},
    ],
    "groups": [],
    "unfinished": {"items": [{"title": "남은 일"}], "more": 0},
    "summary": None,
}


class FakeClient:
    def __init__(self, payload, stop_reason="end_turn"):
        self.calls = []
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        self.response = SimpleNamespace(
            stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)]
        )
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


GOOD = {
    "headline": " 결제가  빨라졌어요 ",
    "highlights": ["하나", "둘", "셋", "넷"],
    "categories": [{"id": 1, "category": "feature"}, {"id": 2, "category": "fix"}],
}


def test_summarize_parses_and_trims():
    client = FakeClient(GOOD)
    summary = report_llm.summarize(REPORT, client, "m")
    assert summary.headline == "결제가 빨라졌어요"
    assert summary.highlights == ["하나", "둘", "셋"]
    assert summary.categories == {1: "feature", 2: "fix"}
    sent = client.calls[0]["messages"][0]["content"]
    assert "남은 일" in sent and "회의" in sent


@pytest.mark.parametrize("payload", ["not json", {"headline": "x"}])
def test_bad_payload_raises(payload):
    with pytest.raises(ParseError):
        report_llm.summarize(REPORT, FakeClient(payload), "m")


def test_with_llm_regroups_and_adds_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "make_client", lambda _key: FakeClient(GOOD))
    result, reason = report_llm.with_llm(REPORT, make_settings(tmp_path, "key"))
    assert reason is None
    assert result["summary"]["headline"] == "결제가 빨라졌어요"
    assert {group["key"] for group in result["groups"]} == {"feature", "fix"}


def test_with_llm_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(
        service, "make_client", lambda _key: FakeClient("{}", stop_reason="refusal")
    )
    result, reason = report_llm.with_llm(REPORT, make_settings(tmp_path, "key"))
    assert result is REPORT
    assert "거절" in reason
    no_key, why = report_llm.with_llm(REPORT, make_settings(tmp_path))
    assert no_key is REPORT
    assert "키" in why
