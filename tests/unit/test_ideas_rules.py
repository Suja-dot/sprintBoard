"""B22 ideas 단위 시험: 선·글 상자 검사 (DB 없음, 9차 F99)."""

import pytest

from src import ideas
from src.errors import ValidationError

INK = ideas.PEN_COLORS[0]
THIN = ideas.PEN_SIZES[0]


def test_stroke_keeps_points_on_the_board_edges():
    points = [[0, 0], [ideas.BOARD_W, ideas.BOARD_H]]
    assert ideas.check_stroke(points, INK, THIN) == points


@pytest.mark.parametrize(
    "points",
    [
        [[1, 1]],  # 점 하나
        [[1, 1]] * (ideas.MAX_POINTS + 1),  # 너무 많음
        [[0, 0], [ideas.BOARD_W + 1, 0]],  # 판 밖
        [[0, 0], [-1, 0]],
        [[0, 0], [1.5, 2]],  # 소수
        [[0, 0], [True, 2]],  # 참·거짓
        [[0, 0], [1, 2, 3]],  # 점 모양이 아님
        "0,0 1,1",
        None,
    ],
)
def test_bad_strokes_are_refused(points):
    with pytest.raises(ValidationError):
        ideas.check_stroke(points, INK, THIN)


def test_most_points_allowed():
    points = [[index % ideas.BOARD_W, 0] for index in range(ideas.MAX_POINTS)]
    assert len(ideas.check_stroke(points, INK, THIN)) == ideas.MAX_POINTS


@pytest.mark.parametrize(("color", "size"), [("pink", THIN), (INK, 7), (INK, True), (None, THIN)])
def test_bad_color_or_size_is_refused(color, size):
    with pytest.raises(ValidationError):
        ideas.check_stroke([[0, 0], [1, 1]], color, size)


def test_text_is_trimmed():
    assert ideas.check_text("  아이디어  ") == "아이디어"
    assert ideas.check_text("가" * ideas.MAX_TEXT_LEN) == "가" * ideas.MAX_TEXT_LEN


@pytest.mark.parametrize("text", ["", "   ", "가" * (ideas.MAX_TEXT_LEN + 1), None, 3])
def test_bad_text_is_refused(text):
    with pytest.raises(ValidationError):
        ideas.check_text(text)
