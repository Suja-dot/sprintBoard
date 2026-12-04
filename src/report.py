"""B12 report: 스프린트 정리 보고서 데이터 (이전 스프린트 비교·분류·남은 일·참여자별 완료 수)."""

import sqlite3
from datetime import date

from src.board import sprint_tasks
from src.board_rules import PERCENT, STATUS_DONE
from src.db import utc_now_iso
from src.projects import get_project, list_members, require_member
from src.sprints import dday_label, get_sprint, list_sprints

CATEGORIES = ("feature", "improve", "fix", "other")
CATEGORY_LABELS = {"feature": "새 기능", "improve": "개선", "fix": "버그 수정", "other": "기타"}
# 겹치면 버그 > 개선 > 새 기능 순으로 본다 ("버그 수정"이 개선의 "수정"에 걸리지 않게).
CATEGORY_WORDS = (
    (
        "fix",
        (
            "버그",
            "오류",
            "에러",
            "고치",
            "고침",
            "장애",
            "크래시",
            "안 됨",
            "안됨",
            "fix",
            "bug",
            "hotfix",
        ),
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
            "improve",
            "refactor",
            "update",
            "polish",
        ),
    ),
    (
        "feature",
        (
            "추가",
            "만들",
            "구현",
            "새 ",
            "새로",
            "신규",
            "도입",
            "지원",
            "붙이",
            "생성",
            "개발",
            "add",
            "new",
            "feature",
            "implement",
        ),
    ),
)
STAT_KEYS = ("done", "percent", "new", "unfinished", "discarded")
STAT_LABELS = {
    "done": "완료한 일",
    "percent": "완료율(%)",
    "new": "새로 붙인 일",
    "unfinished": "끝나지 않은 일",
    "discarded": "버린 일",
}
GROUP_LIMIT = 6
UNFINISHED_LIMIT = 8


def classify_title(title: str) -> str:
    lowered = title.lower()
    for category, words in CATEGORY_WORDS:
        if any(word in lowered for word in words):
            return category
    return "other"


def sprint_stats(tasks: list[dict]) -> dict:
    """버린 일은 따로 세고, 나머지(넘긴 일 포함)로 완료율을 낸다.

    지난 스프린트(넘긴 일 있음)와 지금 스프린트를 같은 잣대로 비교하기 위해서다.
    """
    kept = [task for task in tasks if not task["discarded_at"]]
    done = sum(1 for task in kept if task["status"] == STATUS_DONE)
    return {
        "done": done,
        "percent": round(done * PERCENT / len(kept)) if kept else 0,
        "new": sum(1 for task in tasks if not task["carried_from_id"]),
        "unfinished": len(kept) - done,
        "discarded": len(tasks) - len(kept),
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
        "title": task["title"],
        "result": task["result"] or "",
        "completed_by": task["completed_by_name"] or "",
    }


def _unfinished_item(task: dict) -> dict:
    return {
        "title": task["title"],
        "status": task["status"],
        "assignee": task["assignee_name"] or "",
    }


def _member_counts(members: list[dict], done_tasks: list[dict]) -> list[dict]:
    counts = {member["name"]: 0 for member in members}
    for task in done_tasks:
        if task["completed_by"]:
            counts[task["completed_by"]] = counts.get(task["completed_by"], 0) + 1
    return [
        {"name": name, "done_count": count}
        for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]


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
    kept = [task for task in tasks if not task["discarded_at"]]
    done = [_done_item(task) for task in kept if task["status"] == STATUS_DONE]
    unfinished = [_unfinished_item(task) for task in kept if task["status"] != STATUS_DONE]
    previous_stats = sprint_stats(sprint_tasks(conn, previous["id"])) if previous else None
    members = list_members(conn, actor_id, project["id"])
    return {
        "project": {"id": project["id"], "name": project["name"]},
        "sprint": _sprint_info(sprint, today),
        "previous": _sprint_info(previous, today) if previous else None,
        "stats": compare(sprint_stats(tasks), previous_stats),
        "done_tasks": done,
        "groups": group_done(done),
        "unfinished": limited(unfinished, UNFINISHED_LIMIT),
        "members": _member_counts(members, done),
        "summary": None,
        "generated_at": utc_now_iso(),
    }
