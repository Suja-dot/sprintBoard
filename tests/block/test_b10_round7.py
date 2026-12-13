"""7차 피드백 B10 (F72 걸음 자국 흩날리기 · F73 잔상 · F74 주변 이펙트) — 정적 파일 시험."""

import json
import re

from src import shop
from tests.block.static_helpers import CSS_DIR, JS_DIR, read, rule, table

TRAIL_MOTIONS = {"puff", "rise", "fall", "streak"}
EFFECT_MOTIONS = {"float", "fall", "twinkle", "bob", "orbit", "worn"}
OLD_SHAPE_TRAILS = ("footprints", "dust", "rainbow", "snow_steps", "petals", "shooting_star")
GHOST = "afterimage"
# 몸 칸(가로 1~14, 세로 0~21)에서 2칸 이상 떨어진 경계: 오른쪽 끝 ≤ -2 · 왼쪽 끝 ≥ 17 · 아래 끝 ≤ -3
LEFT_EDGE, RIGHT_EDGE, TOP_EDGE = -2, 17, -3
EIGHTH_NOTE_SIZE = (5, 6)


def _ids(slot: str) -> set[str]:
    return {item.id for item in shop.catalog() if item.slot == slot}


def _entries(block: str) -> dict[str, str]:
    """`  id: { ... },` 줄 묶음을 id → 본문으로 (본문은 다음 id 앞까지)."""
    parts = re.split(r"\n  (\w+): \{", block)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def _named_sprites(art: str) -> dict[str, list[str]]:
    """look-art.js 의 `const NAME = ["..", ".."];` 모양 상수들."""
    found = re.findall(r'\nconst ([A-Z_]+) = (\[(?:"[^"]*",? ?)+\]);', art)
    return {name: re.findall(r'"([^"]*)"', rows) for name, rows in found}


def _sprite_size(body: str, named: dict[str, list[str]]) -> tuple[int, int]:
    """한 이펙트가 쓰는 그림들 중 가장 큰 너비·높이 (자리를 넉넉하게 따지려고)."""
    arrays = re.findall(r"\[((?:\"[^\"]*\",? ?)+)\]", body)
    sprites = [re.findall(r'"([^"]*)"', rows) for rows in arrays]
    sprites += [named[name] for name in re.findall(r"\b([A-Z_]{3,})\b", body) if name in named]
    sizes = [(max(len(row) for row in rows), len(rows)) for rows in sprites if rows]
    if "EIGHTH_NOTE(" in body:
        sizes.append(EIGHTH_NOTE_SIZE)
    return max(width for width, _ in sizes), max(height for _, height in sizes)


def test_every_trail_is_a_flying_pixel_sprite():
    """F72: 잔상 말고 21종 모두 TRAILS 그림, 움직임은 넷 중 하나, 예전 CSS 도형 규칙은 없다."""
    trails = _entries(table(read(JS_DIR / "look-art.js"), "export const TRAILS = {"))
    assert set(trails) == _ids("trail") - {GHOST}
    for item_id, body in trails.items():
        assert re.search(r'motion: "(\w+)"', body).group(1) in TRAIL_MOTIONS, item_id
    css = read(CSS_DIR / "character.css")
    for item_id in OLD_SHAPE_TRAILS:
        assert f".trail-{item_id} {{" not in css, item_id
    assert "@keyframes trail-fly {" in css
    for motion in TRAIL_MOTIONS:
        assert f".trail-{motion} {{" in css, motion
    # 뒤집기는 transform 목록 맨 끝에서(그림만 뒤집고 날아가는 방향은 그대로). 따로 쓴 scale 속성은
    # transform 보다 나중에 곱해져 왼쪽으로 걸을 때 흩날림까지 뒤집으므로 쓰지 않는다
    fly = css[css.index("@keyframes trail-fly {") :]
    fly = fly[: fly.index("\n}\n")]
    assert fly.count("scale(var(--flip, 1), 1);") == 3
    assert "scale:" not in rule(css, ".trail-mark > .trail-art")


def test_walk_flings_marks_behind_the_walker():
    """F72: 걷는 방향 반대쪽 뒤에 놓고, 흩날림은 CSS 변수로(CSSOM). 간격·수명·최대는 미정 55."""
    walk = read(JS_DIR / "walk.js")
    constants = ("TRAIL_GAP_REM = 0.8", "TRAIL_MIN_MS = 150", "TRAIL_MAX_MS = 400",
                 "TRAIL_LIFE_MS = 700", "TRAIL_MAX = 10",
                 "BEHIND_REM = 0.6", "DRIFT_REM = 1.2")
    for constant in constants:
        assert f"const {constant};" in walk, constant
    assert "const dir = { x: (to.x - from.x) / length, y: (to.y - from.y) / length };" in walk
    for name in ("--drift-x", "--drift-y", "--turn", "--flip"):
        assert f'mark.style.setProperty("{name}"' in walk, name
    assert "trail-${TRAILS[kind]?.motion" in walk
    assert 'const small = count % 2 ? "" : " trail-small";' in walk  # 날린 수로 둘에 하나



def test_trail_spacing_follows_distance_walked():
    """7차 추가 2 F77: 걸은 거리마다(0.15~0.4초), 짧은 구간을 넘어 사람마다 이어 센다."""
    walk = read(JS_DIR / "walk.js")
    assert "TRAIL_EVERY_MS" not in walk and "trailEveryMs" not in walk
    assert "const TRAIL_TICK_MS = 50;" in walk
    assert "const trailWalked = new WeakMap();" in walk
    due = walk[walk.index("function trailDue(state, now, gapPx) {") :]
    due = due[: due.index("\n}\n")]
    assert "if (since < TRAIL_MIN_MS) return false;" in due
    assert "state.walked >= gapPx || since >= TRAIL_MAX_MS" in due
    dust = walk[walk.index("function leaveDust(") :]
    dust = dust[: dust.index("\n}\n")]
    assert "trailWalked.get(node)" in dust and "}, TRAIL_TICK_MS);" in dust
    assert "const gapPx = TRAIL_GAP_REM * remPx();" in dust
    assert "state.walked = 0;" in dust
    assert "walkTo(pointAt(performance.now()));" in dust  # 멈출 때 남은 몫도 넘긴다
    assert "}, GHOST.everyMs);" in walk  # 잔상은 제 간격 그대로


def test_afterimage_is_an_own_color_copy_sliding_back():
    """7차 추가 F76: 제 색 그대로 지나간 자리에, 넷까지 0.44초, 뒤로 밀리며 옅어진다."""
    walk = read(JS_DIR / "walk.js")
    assert "const GHOST = { everyMs: 110, lifeMs: 440, max: 4 };" in walk
    assert "GHOST_BEHIND" not in walk
    # 재승인: 걷는 반대쪽(위·아래도)으로 미는 값을 CSSOM 으로, 왼쪽이면 가로 부호를 뒤집는다
    assert "const GHOST_SLIDE = 0.45;" in walk
    for name in ("--ghost-x", "--ghost-y"):
        assert f'mark.style.setProperty("{name}"' in walk, name
    assert "-at.dir.x * slide * flip" in walk and "-at.dir.y * slide" in walk
    assert "const flip = facingLeft ? -1 : 1;" in walk
    assert 'const facingLeft = node.classList.contains("face-left");' in walk
    assert 'facingLeft ? " ghost-left" : ""' in walk
    css = read(CSS_DIR / "character.css")
    assert ".trail-afterimage svg :is(rect, path)" not in css and "--lavender" not in css
    fade = css[css.index("@keyframes ghost-fade {") :]
    fade = fade[: fade.index("\n}\n")]
    assert "opacity: 0.55;" in fade and "scale(" not in fade
    assert "translate(var(--ghost-x, -45%), var(--ghost-y, 0))" in fade
    sample = rule(css, ".trail-sample .trail-afterimage")
    assert "background: var(--rug-pink);" in sample
    # 견본 상자는 셋(옷장)이든 다섯(멈춘 미리보기)이든 앞(오른쪽 끝)에서 뒤로 갈수록 옅게
    assert "opacity: 0.7;" in rule(css, ".trail-sample .trail-afterimage:last-child")
    assert "opacity: 0.45;" in rule(css, ".trail-sample .trail-afterimage:nth-last-child(2)")


def test_afterimage_copy_keeps_the_walker_size():
    """7차 추가 F76: 매점 카드의 `.shelf-art svg.char` 보다 강한 선택자로 복사본 크기를 맞춘다."""
    css = read(CSS_DIR / "character.css")
    copy = rule(css, ".trail-mark.trail-afterimage > svg.char")
    assert "width: 100%;" in copy and "ghost-fade" in copy
    assert ".shelf-art svg.char {" in read(CSS_DIR / "office.css")


def test_effect_particles_keep_two_cells_away_from_the_body():
    """F74: 움직임 값이 있고, 몸에 붙는 것(worn) 말고는 입자 자리가 몸 칸에서 2칸 이상 떨어진다."""
    art = read(JS_DIR / "look-art.js")
    effects = _entries(table(art, "export const EFFECTS = {"))
    assert set(effects) == _ids("effect")
    named = _named_sprites(art)
    for item_id, body in effects.items():
        motion = re.search(r'motion: "(\w+)"', body).group(1)
        assert motion in EFFECT_MOTIONS, item_id
        if motion == "worn":
            continue
        width, height = _sprite_size(body, named)
        places = json.loads(re.search(r"at: (\[\[.*?\]\])", body, re.S).group(1))
        for x, y in places:
            away = x + width - 1 <= LEFT_EDGE or x >= RIGHT_EDGE or y + height - 1 <= TOP_EDGE
            assert away, (item_id, x, y)


def test_fairy_lights_wrap_diagonally_and_music_floats_in_three_colors():
    """F74: 반짝 전구는 사선으로 감긴 줄(가로 막대 아님), 음표는 셋·서 있을 때도."""
    effects = _entries(table(read(JS_DIR / "look-art.js"), "export const EFFECTS = {"))
    sprite = re.search(r"sprite: \[([^\]]*)\]", effects["fairy_lights"]).group(1)
    lights = re.findall(r'"([^"]*)"', sprite)
    wire_starts = [row.index("O") for row in lights[:3]]
    assert wire_starts == sorted(set(wire_starts))  # 아래 줄로 갈수록 줄이 오른쪽으로
    assert all(row.count("O") < len(row) // 2 for row in lights)  # 한 줄을 가로지르는 막대가 없다
    music = effects["music"]
    assert "workingOnly" not in read(JS_DIR / "look-art.js")
    sprites = music[music.index("sprites: [") : music.index("at: ")]
    assert len(re.findall(r'EIGHTH_NOTE\("\w"\)|\["[^\]]*\]', sprites[len("sprites: [") :])) == 3
    assert 'const pose = slot === "hat" ? "face" : "front";' in read(JS_DIR / "shop-art.js")


def test_effect_particles_move_with_css_and_stop_for_reduced_motion():
    """F74: 바깥 g 는 자리, 안쪽 g 가 움직임·시차. 움직임 줄이기면 멈춘다."""
    character_js = read(JS_DIR / "character.js")
    assert "fx-particle fx-${effect.motion} fx-delay-${delay}" in character_js
    assert 'svgNode("g", { transform: `translate(${x} ${y})` })' in character_js
    css = read(CSS_DIR / "character.css")
    for motion in EFFECT_MOTIONS - {"worn"}:
        assert f".fx-{motion} {{" in css and f"@keyframes fx-{motion} {{" in css, motion
    reduced = css[css.rindex("@media (prefers-reduced-motion: reduce)") :]
    assert ".fx-particle,\n  .fx-particle .fx-frame-a {\n    animation: none;" in reduced
    assert ".fx-particle .fx-frame-b," in reduced
