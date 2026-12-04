"""B12 report: 스프린트 정리 보고서 데이터 (이전 스프린트 비교·분류·남은 일·참여자별 완료 수).

셈 기준은 보드 진행률(board_rules.is_counted)과 같다: 버린 일과 다음 스프린트로 넘긴 원래 일은
완료·미완료 목록과 완료율에서 빼고, 넘긴 일은 "다음으로 넘긴 일" 숫자로 따로 센다.
"""

import re
import sqlite3
from datetime import date

from src.board import sprint_tasks
from src.board_rules import STATUS_DONE, is_counted, progress
from src.db import utc_now_iso
from src.projects import get_project, list_members, require_member
from src.sprints import dday_label, get_sprint, list_sprints

CATEGORIES = ("feature", "improve", "fix", "other")
CATEGORY_LABELS = {"feature": "새 기능", "improve": "개선", "fix": "버그 수정", "other": "기타"}
# 겹치면 버그 > 개선 > 새 기능 순으로 본다 ("버그 수정"이 개선의 "수정"에 걸리지 않게).
# 한글은 낱말 안에서 찾고, 영문은 단어 경계로만 찾는다("debug"·"prefix"가 fix 로 잡히지 않게).
CATEGORY_WORDS = (
    (
        "fix",
        ("버그", "오류", "에러", "고치", "고침", "장애", "크래시", "안 됨", "안됨"),
        ("fix", "fixed", "bug", "bugs", "hotfix", "crash"),
    ),
    (
        "improve",
        (
            "개선",
            "다듬",
            "정리",
            "리팩",
            "최적화",
            "성능",
            "변경",
            "수정",
            "보완",
            "업데이트",
            "향상",
        ),
        ("improve", "refactor", "update", "polish", "optimize", "cleanup"),
    ),
    (
        "feature",
        ("추가", "만들", "구현", "새 ", "새로", "신규", "도입", "지원", "붙이", "생성", "개발"),
        ("add", "added", "new", "feature", "implement", "create"),
    ),
)
STAT_KEYS = ("done", "percent", "new", "unfinished", "discarded")
STAT_LABELS = {
    "done": "완료한 일",
    "percent": "완료율(%)",
    "new": "새로 붙인 일",
    "unfinished": "다음으로 넘긴·남은 일",
    "discarded": "버린 일",
}
GROUP_LIMIT = 6
UNFINISHED_LIMIT = 8
MEMBER_LIMIT = 10
MAX_STARS = 10
# A4 한 장에 들어가게 목록 한 줄의 글을 이만큼에서 자른다
REPORT_TITLE_CHARS = 40
REPORT_RESULT_CHARS = 60
ELLIPSIS = "…"


def _english_pattern(words: tuple[str, ...]) -> re.Pattern:
    return re.compile(r"\b(" + "|".join(words) + r")\b", re.IGNORECASE)


CATEGORY_RULES = tuple(
    (category, korean, _english_pattern(english)) for category, korean, english in CATEGORY_WORDS
)


def classify_title(title: str) -> str:
    for category, korean, english in CATEGORY_RULES:
        if any(word in title for word in korean) or english.search(title):
            return category
    return "other"


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + ELLIPSIS


def sprint_stats(tasks: list[dict]) -> dict:
    counted = progress(tasks)
    return {
        "done": counted["done"],
        "percent": counted["percent"],
        "new": sum(1 for task in tasks if not task["carried_from_id"]),
        # 아직 남은 일(지금 스프린트) + 이미 다음 스프린트로 넘긴 일(지난 스프린트)
        "unfinished": counted["total"]
        - counted["done"]
        + sum(1 for task in tasks if task["carried_to_id"] and not task["discarded_at"]),
        "discarded": sum(1 for task in tasks if task["discarded_at"]),
    }


def compare(current: dict, previous: dict | None) -> list[dict]:
    rows = []
    for key in STAT_KEYS:
        before = previous[key] if previous else None
        delta = current[key] - before if previous else None
        rows.append(
            {
                "key": key,
                "label": STAT_LABELS[key],
                "now": current[key],
                "before": before,
                "delta": delta,
            }
        )
    return rows


def limited(items: list, limit: int) -> dict:
    """A4 한 장에 들어가게 앞의 limit 개만, 나머지는 수로."""
    return {"items": items[:limit], "more": max(0, len(items) - limit)}


def group_done(done_tasks: list[dict], categories: dict[int, str] | None = None) -> list[dict]:
    """완료한 일을 분류별로. categories 가 있으면(LLM) 그것을, 없으면 제목 낱말 규칙을 쓴다."""
    chosen = categories or {}
    grouped: dict[str, list[dict]] = {category: [] for category in CATEGORIES}
    for task in done_tasks:
        category = chosen.get(task["id"])
        if category not in CATEGORIES:
            category = classify_title(task["title"])
        grouped[category].append(task)
    return [
        {
            "key": category,
            "label": CATEGORY_LABELS[category],
            **limited(grouped[category], GROUP_LIMIT),
        }
        for category in CATEGORIES
        if grouped[category]
    ]


def _done_item(task: dict) -> dict:
    return {
        "id": task["id"],
        "title": shorten(task["title"], REPORT_TITLE_CHARS),
        "result": shorten(task["result"] or "", REPORT_RESULT_CHARS),
        "completed_by_id": task["completed_by"],
        "completed_by": task["completed_by_name"] or "",
    }


def _unfinished_item(task: dict) -> dict:
    return {
        "title": shorten(task["title"], REPORT_TITLE_CHARS),
        "status": task["status"],
        "assignee": task["assignee_name"] or "",
    }


def _member_counts(members: list[dict], done_tasks: list[dict]) -> dict:
    """사람별 완료 수. 이름이 같은 사람이 있어도 섞이지 않게 id 로 센다."""
    counts = {member["id"]: 0 for member in members}
    names = {member["id"]: member["name"] for member in members}
    for task in done_tasks:
        if task["completed_by_id"] is not None:
            counts[task["completed_by_id"]] = counts.get(task["completed_by_id"], 0) + 1
            names.setdefault(task["completed_by_id"], task["completed_by"])
    rows = [
        {"name": names[user_id], "done_count": count, "stars": min(count, MAX_STARS)}
        for user_id, count in counts.items()
    ]
    rows.sort(key=lambda row: (-row["done_count"], row["name"]))
    return limited(rows, MEMBER_LIMIT)


def _sprint_info(sprint: dict, today: date) -> dict:
    return {
        "id": sprint["id"],
        "number": sprint["number"],
        "start_date": sprint["start_date"].isoformat(),
        "end_date": sprint["end_date"].isoformat(),
        "dday": dday_label(sprint["end_date"], today),
        "in_progress": today <= sprint["end_date"],
    }


def build_report(conn: sqlite3.Connection, actor_id: int, sprint_id: int, today: date) -> dict:
    sprint = get_sprint(conn, sprint_id)
    require_member(conn, actor_id, sprint["project_id"])
    project = get_project(conn, sprint["project_id"])
    previous = next(
        (
            item
            for item in list_sprints(conn, project["id"])
            if item["number"] == sprint["number"] - 1
        ),
        None,
    )
    tasks = sprint_tasks(conn, sprint_id)
    counted = [task for task in tasks if is_counted(task)]
    done = [_done_item(task) for task in counted if task["status"] == STATUS_DONE]
    unfinished = [_unfinished_item(task) for task in counted if task["status"] != STATUS_DONE]
    previous_stats = sprint_stats(sprint_tasks(conn, previous["id"])) if previous else None
    return {
        "project": {"id": project["id"], "name": project["name"]},
        "sprint": _sprint_info(sprint, today),
        "previous": _sprint_info(previous, today) if previous else None,
        "stats": compare(sprint_stats(tasks), previous_stats),
        "done_tasks": done,
        "groups": group_done(done),
        "unfinished": limited(unfinished, UNFINISHED_LIMIT),
        "carried_count": sum(1 for task in tasks if task["carried_to_id"]),
        "members": _member_counts(list_members(conn, actor_id, project["id"]), done),
        "summary": None,
        "generated_at": utc_now_iso(),
    }
