"""쉼터 바닥 자리 계산 단위 시험 (B21 room_layout 순수 함수, 8차 2단계 F87).

겹침(맞닿음·띄움)·바닥 안·빈자리 찾기·한꺼번에 검사·방향에 따른 크기(8차 3단계 F92).
"""

import pytest

from src.errors import ValidationError
from src.room_layout import (
    LOUNGE_COLS,
    LOUNGE_ROWS,
    Box,
    check_layout,
    free_spot,
    inside,
    overlaps,
    turned,
)


def test_touching_boxes_do_not_overlap_but_gap_counts_them():
    left = Box(0, 0, 4, 2)
    right = Box(4, 0, 3, 2)
    assert not overlaps(left, right)
    assert overlaps(left, right, gap=1)
    assert overlaps(left, Box(3, 1, 2, 2))
    assert not overlaps(left, Box(0, 2, 4, 1))  # 바로 아랫줄


@pytest.mark.parametrize(
    ("box", "expected"),
    [
        (Box(0, 0, 4, 2), True),
        (Box(LOUNGE_COLS - 4, LOUNGE_ROWS - 2, 4, 2), True),
        (Box(-1, 0, 4, 2), False),
        (Box(0, -1, 4, 2), False),
        (Box(LOUNGE_COLS - 3, 0, 4, 2), False),
        (Box(0, LOUNGE_ROWS - 1, 4, 2), False),
    ],
)
def test_inside_checks_all_four_edges(box, expected):
    assert inside(box) is expected


def test_free_spot_starts_top_left_and_keeps_one_cell_apart():
    assert free_spot([], (7, 3)) == (0, 0)
    assert free_spot([Box(0, 0, 7, 3)], (5, 2)) == (8, 0)


def test_free_spot_moves_down_a_row_and_gives_up_when_full():
    wide = Box(0, 0, LOUNGE_COLS, 2)
    assert free_spot([wide], (4, 2)) == (0, 3)
    assert free_spot([Box(0, 0, LOUNGE_COLS, LOUNGE_ROWS)], (1, 1)) is None


def test_check_layout_names_what_is_wrong():
    check_layout({"소파": Box(0, 0, 7, 3), "TV": Box(7, 0, 5, 2)})  # 맞닿음은 괜찮다
    with pytest.raises(ValidationError, match="소파와\\(과\\) TV"):
        check_layout({"소파": Box(0, 0, 7, 3), "TV": Box(6, 0, 5, 2)})
    with pytest.raises(ValidationError, match="TV이\\(가\\) 쉼터 바닥 밖"):
        check_layout({"TV": Box(LOUNGE_COLS - 2, 0, 5, 2)})


@pytest.mark.parametrize(
    ("facing", "expected"), [("front", (7, 3)), ("right", (3, 7)), ("left", (3, 7))]
)
def test_turning_sideways_swaps_width_and_depth(facing, expected):
    assert turned((7, 3), facing) == expected
