"""B10 frontend 10차 시험: 진열대 쪽 넘기기(F100)·완료 칸 주차(F101)·시즌 아이콘(F102).

쪽 나누기와 주차 계산은 순수 함수라 node 로 실제로 돌려 본다(playwright 에 딸린 node 도 쓴다).
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.block.static_helpers import CSS_DIR, JS_DIR, STATIC, read, rule

TEMPLATES = STATIC.parent / "templates"
NODE_TIMEOUT_S = 30


def node_binary() -> str:
    found = shutil.which("node")
    if found:
        return found
    try:
        import playwright  # noqa: PLC0415 — node 가 PATH 에 없을 때만 찾는다
    except ImportError:
        pytest.fail("node 가 없어요: node 를 깔거나 venv 에 playwright 를 넣어 주세요")
    bundled = Path(playwright.__file__).parent / "driver" / "node"
    if not bundled.exists():
        pytest.fail(f"node 가 없어요 ({bundled})")
    return str(bundled)


def run_module(module: str, expression: str) -> object:
    """JS 모듈을 불러 expression 의 값을 JSON 으로 돌려받는다. 시간대는 서버와 같은 Asia/Seoul."""
    url = (JS_DIR / module).resolve().as_uri()
    script = (
        f"const m = await import({json.dumps(url)});\nconsole.log(JSON.stringify({expression}));"
    )
    result = subprocess.run(  # noqa: S603 — 이 저장소의 JS 파일과 시험이 만든 식만 넘긴다
        [node_binary(), "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        timeout=NODE_TIMEOUT_S,
        env={**os.environ, "TZ": "Asia/Seoul"},
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize(
    ("count", "page", "expected"),
    [
        (28, 0, {"first": 0, "size": 28, "page": 0, "pages": 1}),
        (29, 0, {"first": 0, "size": 28, "page": 0, "pages": 2}),
        (29, 1, {"first": 28, "size": 1, "page": 1, "pages": 2}),
        (29, 9, {"first": 28, "size": 1, "page": 1, "pages": 2}),  # 없는 쪽은 마지막 쪽
        (29, -1, {"first": 0, "size": 28, "page": 0, "pages": 2}),
        (0, 0, {"first": None, "size": 0, "page": 0, "pages": 1}),  # 빈 목록도 한 쪽
        (40, 2, {"first": 32, "size": 8, "page": 2, "pages": 3}),
    ],
)
def test_shelf_page_splits_items(count, page, expected):
    size = 16 if count == 40 else 28
    got = run_module(
        "shop-room.js",
        f"(() => {{ const items = Array.from({{length: {count}}}, (_, i) => i);"
        f" const r = m.shelfPage(items, {page}, {size});"
        " return {first: r.items[0] ?? null, size: r.items.length,"
        " page: r.page, pages: r.pages}; })()",
    )
    assert got == expected


def test_room_order_puts_season_first_then_sections():
    items = [
        {"id": "rug_a", "slot": "rug", "season": None},
        {"id": "sofa", "slot": "furniture", "season": None},
        {"id": "wall_a", "slot": "wall", "season": None},
        {"id": "tree", "slot": "furniture", "season": "christmas"},
        {"id": "floor_a", "slot": "floor", "season": None},
    ]
    got = run_module("shop-room.js", f"m.roomOrder({json.dumps(items)}).map((item) => item.id)")
    # 시즌 → 가구 → 바닥(바닥재·러그, 데이터 순서) → 벽
    assert got == ["tree", "sofa", "rug_a", "floor_a", "wall_a"]


def done_weeks(tasks: list[dict], start="2026-12-11", end="2027-01-21") -> list:
    expression = (
        f"m.doneWeeks({json.dumps(tasks)}, {json.dumps(start)}, {json.dumps(end)})"
        ".map((group) => [group.week, group.from, group.to, group.tasks.map((task) => task.id)])"
    )
    return run_module("board.js", expression)


def test_done_weeks_count_seven_days_from_start_in_local_time():
    tasks = [
        {"id": 1, "completed_at": "2026-12-17T14:00:00+00:00"},  # 12-17 23:00 한국 → 1주차 7일째
        {"id": 2, "completed_at": "2026-12-17T15:30:00+00:00"},  # 12-18 00:30 한국 → 2주차 첫날
        {"id": 3, "completed_at": "2026-12-26T01:00:00+00:00"},  # 3주차
    ]
    assert done_weeks(tasks) == [
        [3, "12-25", "12-31", [3]],
        [2, "12-18", "12-24", [2]],
        [1, "12-11", "12-17", [1]],
    ]


def test_done_weeks_clamp_and_skip_empty_weeks():
    tasks = [
        {"id": 1, "completed_at": None},  # 시각 없음 → 1주차
        {"id": 2, "completed_at": "2026-12-01T00:00:00+00:00"},  # 시작 전(넘겨받은 일) → 1주차
        {"id": 3, "completed_at": "2027-02-03T00:00:00+00:00"},  # 종료일 뒤 → 마지막 주차
    ]
    # 2~5주차는 완료한 일이 없어 줄이 없다. 마지막 주차의 끝은 종료일
    assert done_weeks(tasks) == [[6, "01-15", "01-21", [3]], [1, "12-11", "12-17", [1, 2]]]


def test_done_column_uses_week_lanes():
    board = read(JS_DIR / "board.js")
    assert "doneColumn(data, membersById, options));" in board
    assert 'lane({ drop: "done" },' in board
    assert "`${week}주차 · ${from}~${to}`" in board


def test_shop_page_has_shelf_pager():
    page = read(TEMPLATES / "shop.html")
    for marker in ('id="shelf-prev"', 'id="shelf-next"', 'id="shelf-page"', 'aria-live="polite"'):
        assert marker in page
    assert 'aria-label="이전 진열대"' in page and 'aria-label="다음 진열대"' in page
    shop_js = read(JS_DIR / "shop.js")
    assert "const WIDE_PAGE = 28;" in shop_js and "const NARROW_PAGE = 16;" in shop_js
    assert 'window.matchMedia("(max-width: 768px)")' in shop_js
    assert "shop.page = 0;" in shop_js[shop_js.index("function showShelfTab") :]


def test_season_icons_cover_newyear():
    shop_js = read(JS_DIR / "shop.js")
    assert 'const SEASON_ICONS = { christmas: "🎄", newyear: "🧧" };' in shop_js
    assert "${seasonIcon(item.season)} " in shop_js


def test_shelf_grid_is_seven_by_four_and_four_columns_on_narrow_screens():
    office = read(CSS_DIR / "office.css")
    grid = rule(office, ".shelf-grid")
    assert "--shelf-cols: 7;" in grid
    assert "grid-template-columns: repeat(var(--shelf-cols), minmax(0, 1fr));" in grid
    assert "grid-template-rows: repeat(4, 1fr);" in grid
    narrow = office[office.index("@media (max-width: 768px) {\n  .shelf-grid {") :]
    assert "--shelf-cols: 4;" in narrow[: narrow.index("}")]
    assert "min-height:" in rule(office, ".shelf-slot.empty")


def test_wreath_only_for_christmas():
    shop_js = read(JS_DIR / "shop.js")
    assert '$("shop-wreath").hidden = season?.id !== "christmas";' in shop_js
