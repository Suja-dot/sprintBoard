"""B12 보고서 규칙 단위 시험: 낱말 분류, 증감 계산, 한 장 넘침 줄이기."""

import pytest

from src import report


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("로그인 버그 수정", "fix"),
        ("결제 오류 고치기", "fix"),
        ("검색 성능 개선", "improve"),
        ("회원가입 문구 다듬기", "improve"),
        ("메모판 기능 추가", "feature"),
        ("새 대시보드 만들기", "feature"),
        ("Add export button", "feature"),
        ("Fix crash on save", "fix"),
        ("주간 회의 준비", "other"),
        # 영문은 단어 경계로만: 낱말 속에 fix·add·new 가 들어 있어도 걸리지 않는다
        ("Debug 로그 보기", "other"),
        ("prefix 옵션 정의", "other"),
        ("Address 입력 화면", "other"),
        ("버튼 padding 조정", "other"),
        ("news 탭", "other"),
    ],
)
def test_classify_title(title, expected):
    assert report.classify_title(title) == expected


def test_fix_wins_over_improve_words():
    # "수정"은 개선 낱말이지만 "버그"가 있으면 버그 수정으로 본다
    assert report.classify_title("버그 수정 후 정리") == "fix"


def task(status="todo", discarded=False, carried_from=None, carried_to=None):
    return {
        "status": status,
        "discarded_at": "x" if discarded else None,
        "carried_from_id": carried_from,
        "carried_to_id": carried_to,
    }


def test_sprint_stats():
    tasks = [
        task("done"),
        task("done"),
        task("doing"),
        task("todo", carried_from=3),
        task("todo", discarded=True),
        task("review", carried_to=9),
    ]
    # 넘긴 원래 일(review)은 완료율에서 빠지고(2/4, 보드 진행률과 같은 기준)
    # 넘긴·남은 일에는 든다(2 + 1)
    assert report.sprint_stats(tasks) == {
        "done": 2,
        "percent": 50,
        "new": 5,
        "unfinished": 3,
        "discarded": 1,
    }


def test_shorten():
    assert report.shorten("짧음", 10) == "짧음"
    assert report.shorten("가" * 12, 10) == "가" * 9 + report.ELLIPSIS


def test_sprint_stats_empty():
    assert report.sprint_stats([])["percent"] == 0


def test_compare_with_and_without_previous():
    now = {"done": 5, "percent": 50, "new": 7, "unfinished": 5, "discarded": 1}
    before = {"done": 3, "percent": 60, "new": 5, "unfinished": 2, "discarded": 1}
    rows = {row["key"]: row for row in report.compare(now, before)}
    assert rows["done"]["delta"] == 2
    assert rows["percent"]["delta"] == -10
    assert rows["discarded"]["delta"] == 0
    first = report.compare(now, None)
    assert all(row["before"] is None and row["delta"] is None for row in first)


def test_group_done_limits_and_categories():
    done = [{"id": index, "title": f"기능 추가 {index}"} for index in range(8)]
    done.append({"id": 100, "title": "회의"})
    groups = {group["key"]: group for group in report.group_done(done)}
    assert len(groups["feature"]["items"]) == report.GROUP_LIMIT
    assert groups["feature"]["more"] == 2
    assert [task["id"] for task in groups["other"]["items"]] == [100]
    relabeled = {group["key"]: group for group in report.group_done(done, {100: "fix", 1: "bogus"})}
    assert [task["id"] for task in relabeled["fix"]["items"]] == [100]
    assert relabeled["feature"]["more"] == 2  # 모르는 분류(bogus)는 규칙으로 돌아간다


@pytest.mark.parametrize(
    ("percent", "grade"),
    [
        (100, "A+"),
        (95, "A+"),
        (94.9, "A"),
        (88, "A"),
        (80, "B+"),
        (79, "B"),
        (70, "B"),
        (62, "C+"),
        (55, "C"),
        (54, "D"),
        (40, "D"),
        (39, "F"),
        (0, "F"),
    ],
)
def test_grade_of_eight_steps(percent, grade):
    assert report.grade_of(percent, total=3) == grade


def test_no_grade_without_tasks():
    assert report.grade_of(0, total=0) is None
