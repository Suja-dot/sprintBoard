"""B10 frontend 시험 (5차 F63·F64): 셋째 묶음 이펙트·걸음 자국 그림과 자국 미리보기 고침.

정적 파일만 읽는다.
"""

import re
from pathlib import Path

from src import shop

STATIC = Path(__file__).resolve().parents[2] / "src" / "static"
JS_DIR = STATIC / "js"
CSS_DIR = STATIC / "css"
# 예전 자국 7개는 CSS 도형, 5차 것은 픽셀 그림(look-art.js 의 TRAILS)
OLD_TRAILS = {
    "footprints",
    "dust",
    "rainbow",
    "snow_steps",
    "petals",
    "shooting_star",
    "afterimage",
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _table(text: str, start: str) -> str:
    block = text[text.index(start) :]
    return block[: block.index("\n};")]


def _ids(slot: str) -> set[str]:
    return {entry.id for entry in shop.catalog() if entry.slot == slot}


def _rule(css: str, selector: str) -> str:
    block = css[css.index(selector) :]
    return block[: block.index("}")]


def _sprite_rows(table: str, item_id: str) -> list[list[str]]:
    """TRAILS 표 한 줄의 a·b 픽셀 지도들."""
    line = next(row for row in table.splitlines() if row.strip().startswith(f"{item_id}:"))
    return [re.findall(r'"([^"]*)"', part) for part in re.findall(r"\[([^\]]*)\]", line)]


def test_every_new_trail_has_a_pixel_sprite_of_even_frames():
    table = _table(_read(JS_DIR / "look-art.js"), "export const TRAILS = {")
    new_trails = _ids("trail") - OLD_TRAILS
    assert len(new_trails) == 17  # 8차(F86) 쿠키 부스러기, 10차(F102) 엽전·양 발굽
    for item_id in new_trails:
        frames = _sprite_rows(table, item_id)
        assert frames, item_id
        for rows in frames:  # 둘째 프레임도 첫 프레임과 같은 크기(viewBox 를 첫 프레임으로 정함)
            assert {len(row) for row in rows} == {len(frames[0][0])}, item_id
            assert len(rows) == len(frames[0]), item_id


def test_new_trail_classes_are_sized_for_sprites():
    # 그림 자국은 이름을 CSS 에 다시 적지 않고 그림(svg.trail-art)이 든 자국 전체에 한 규칙
    css = _read(CSS_DIR / "character.css")
    trails = _table(_read(JS_DIR / "look-art.js"), "export const TRAILS = {")
    for item_id in _ids("trail") - OLD_TRAILS:
        assert f"\n  {item_id}: {{" in trails, item_id
    # 7차(F72): 그림 한 칸 = 캐릭터 한 칸(--trail-cell)
    assert "--trail-cell: 0.1875em;" in _rule(css, ".trail-mark {")
    assert "calc(var(--cells) * var(--trail-cell))" in _rule(css, ".trail-art {")


def test_buy_preview_keeps_small_trail_walker():
    # 사기 창의 큰 캐릭터 규칙은 :where 로 우선순위를 그대로 두어
    # 자국 미리보기 캐릭터(2.2em) 규칙이 이긴다
    css = _read(CSS_DIR / "office.css")
    assert ".buy-preview svg.char:where(:not(.desk *)) {" in css
    assert "width: 2.2em;" in _rule(css, ".buy-preview .trail-walker > svg.char")


def test_new_effects_are_drawn_and_second_frame_shape_is_used():
    table = _table(_read(JS_DIR / "look-art.js"), "export const EFFECTS = {")
    for item_id in _ids("effect"):
        assert f"\n  {item_id}: {{" in table, item_id
    assert "effect.spriteB || effect.sprite" in _read(JS_DIR / "character.js")


def test_step_to_uses_default_trail_values():
    """7차 추가 F75: stepTo 는 자국 선택값을 받지 않고, 수명·개수는 dropMark 기본값(잔상만 따로)."""
    walk = _read(JS_DIR / "walk.js")
    assert "export async function stepTo(node, from, to, speed = SPEED_REM_PER_S) {" in walk
    assert "const { lifeMs = TRAIL_LIFE_MS, max = TRAIL_MAX } = trail;" in walk
    assert 'mark.style.setProperty("--trail-life"' in walk  # CSSOM 으로만 (CSP)
    assert "drawTrailSprite(kind)" in walk


def test_shop_preview_uses_the_normal_trail_life():
    """7차 추가 F75: 미리보기도 교실·복도와 같은 수명·개수로 빨리 흩날린다."""
    art = _read(JS_DIR / "shop-art.js")
    walk_across = art[art.index("async function walkAcross") :]
    walk_across = walk_across[: walk_across.index("\n}\n")]
    assert "lifeMs" not in walk_across and "TRAIL_EVERY_MS" not in art
    assert "PREVIEW_SPEED_REM))) break;" in walk_across
    assert "drawTrailSprite(kind)" in art[art.index("export function trailSample") :]


def test_trail_marks_follow_font_size_and_life():
    css = _read(CSS_DIR / "character.css")
    mark = _rule(css, ".trail-mark {")
    assert "font-size: 1rem;" in mark
    assert "var(--trail-life, 0.7s)" in mark
    stage = _rule(css, ".trail-stage .trail-mark {")
    assert "font-size: 1.5em;" in stage
    trails = css[css.index("/* 걸음 자국 (F37") : css.index(".trail-sample {")]
    assert not re.search(
        r"(width|height): [0-9.]+rem;", trails
    )  # 도형은 em 이라 미리보기에서 함께 커진다


def test_reduced_motion_covers_trail_frames():
    css = _read(CSS_DIR / "character.css")
    start = css.index("@media (prefers-reduced-motion: reduce) {\n  .fx-particle,")
    reduced = css[start : css.index("\n}\n", start)]
    assert ".trail-mark {\n    display: none;" in reduced
    assert ".trail-art :is(.trail-frame-a, .trail-frame-b)" in reduced
    assert ".char-effect.fx-frame-b" in reduced
