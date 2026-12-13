// 도트 캐릭터 걷기: 발밑 가운데(x, y)를 기준점으로 놓고, 칸 단위(steps)로 뚝뚝 끊어 옮긴다.
// 교실(wander.js)과 복도(lobby.js)가 함께 쓴다.

import { drawTrailSprite } from "./character.js";
import { TRAILS } from "./look-art.js";

const STEP_MS = 150;
const SPEED_REM_PER_S = 3.2;
// 걸음 자국(F37 · 7차 F72): 걷는 동안 발 뒤쪽에 하나씩 날리고, 0.7초 뒤 지운다. 한 사람 최대 10개.
// 7차 추가 2(F77): 시간 대신 걸은 거리 0.8rem 마다 찍어 빠르기와 상관없이 사이가 고르게. 다만 0.15초보다 자주
// (빠른 복도)·0.4초보다 드물게(느린 걸음, 그보다 드물면 0.7초 수명 안에 자국이 거의 안 보인다) 찍지 않는다
const TRAIL_GAP_REM = 0.8;
const TRAIL_MIN_MS = 150;
const TRAIL_MAX_MS = 400;
// 재승인: 구간(stepTo)마다 타이머를 새로 켜면 짧은 구간엔 자국이 없고 꺾이는 곳 사이가 벌어져, 이만큼마다 발 자리를 보고
// 사람마다 지난 자국 뒤 걸은 거리·시각(trailWalked)을 구간 너머로 이어 센다
const TRAIL_TICK_MS = 50;
const TRAIL_LIFE_MS = 700;
const TRAIL_MAX = 10;
// 흩날림 (rem): 발밑에서 걷는 반대쪽으로 BEHIND 뒤·LIFT 위에서 생겨, 뒤쪽으로 DRIFT 만큼 날린다. 옆으로는 조금씩 흔들린다
const BEHIND_REM = 0.6;
const LIFT_REM = 0.2;
const SIDE_JITTER_REM = 0.2;
const DRIFT_REM = 1.2;
const DRIFT_JITTER_REM = 0.4;
const TURN_DEG = 30;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const trailMarks = new WeakMap();  // 걷는 노드 → 지금 남아 있는 자국들
const trailCounts = new WeakMap();  // 걷는 노드 → 지금까지 날린 자국 수 (둘에 하나 작게)
const trailWalked = new WeakMap();  // 걷는 노드 → { walked: 지난 자국 뒤 걸은 px, lastAt: 지난 자국 시각 }

// 걷는 방향에 맞는 모습: 옆으로 더 많이 가면 옆모습(왼쪽으로 가면 .face-left 로 뒤집는다),
// 위로 가면 뒷모습, 아래로 가면 앞모습. 게걸음처럼 앞모습으로 옆으로 가지 않는다
export const WALK_POSES = { side: "walking-side", back: "walking-back", front: "walking" };

export function walkFacing(dx, dy) {
  if (Math.abs(dx) >= Math.abs(dy)) return { view: "side", left: dx < 0 };
  return { view: dy < 0 ? "back" : "front", left: false };
}

export function remPx() {
  return parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
}

function anchor(x, y) {
  return `translate(${x}px, ${y}px) translate(-50%, -100%)`;
}

// 바로 그 자리에 둔다. 아래쪽에 선 사람이 앞(위 층)에 보이게 쌓는 순서도 y 로
export function placeAt(node, x, y) {
  node.style.transform = anchor(x, y);
  node.style.setProperty("--z", String(Math.round(y)));
}

// 잔상(4차 F55 · 7차 추가 F76): 걷는 캐릭터 그림을 제 색 그대로 베껴 지나간 자리에 남긴다. CSS 가 뒤로 밀며 옅게 한다.
// 0.11초마다, 한 사람 넷까지, 0.44초
const GHOST_TRAIL = "afterimage";
const GHOST = { everyMs: 110, lifeMs: 440, max: 4 };
const GHOST_SLIDE = 0.45;  // 사라지는 동안 뒤로 밀리는 거리(몸 너비 비율)

function jitter(range) {
  return (Math.random() * 2 - 1) * range;
}

function addGhost(mark, svg, width) {
  const ghost = svg.cloneNode(true);
  ghost.removeAttribute("aria-label");
  mark.style.width = `${width}px`;
  mark.append(ghost);
}

// 자국 하나의 자리와 흩날림: dir 은 걷는 방향 단위 벡터. 자리는 발 뒤쪽, 흩날림은 CSS 변수로(CSSOM, CSP)
function placeFlying(mark, point, dir) {
  const rem = remPx();
  const side = { x: -dir.y, y: dir.x };
  const sway = jitter(SIDE_JITTER_REM);
  const x = point.x + (-dir.x * BEHIND_REM + side.x * sway) * rem;
  const y = point.y + (-dir.y * BEHIND_REM + side.y * sway - LIFT_REM) * rem;
  mark.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
  const drift = jitter(DRIFT_JITTER_REM);
  mark.style.setProperty("--drift-x", `${(-dir.x * DRIFT_REM + side.x * drift).toFixed(2)}rem`);
  mark.style.setProperty("--drift-y", `${(-dir.y * DRIFT_REM + side.y * drift).toFixed(2)}rem`);
  mark.style.setProperty("--turn", `${Math.round(jitter(TURN_DEG))}deg`);
  if (dir.x < 0) mark.style.setProperty("--flip", "-1");  // 별똥별처럼 머리가 있는 그림은 걷는 쪽을 본다
}

// 잔상 자리: 지나간 발 자리 그대로(CSS 가 반 칸 올려 발밑을 맞춘다). 밀리는 방향은 걷는 반대쪽(위·아래·비스듬히도).
// 왼쪽으로 걸으면 ghost-left 의 scale: -1 1 이 밀림까지 뒤집으므로 가로 값 부호를 한 번 더 바꿔 넣는다
function placeGhost(mark, at, svg, facingLeft) {
  mark.style.transform = `translate(${at.point.x}px, ${at.point.y}px) translate(-50%, -50%)`;
  const width = svg.getBoundingClientRect().width;
  const slide = width * GHOST_SLIDE;
  const flip = facingLeft ? -1 : 1;
  mark.style.setProperty("--ghost-x", `${(-at.dir.x * slide * flip).toFixed(1)}px`);
  mark.style.setProperty("--ghost-y", `${(-at.dir.y * slide).toFixed(1)}px`);
  addGhost(mark, svg, width);
}

function newMark(node, kind, at) {
  const mark = document.createElement("span");
  mark.setAttribute("aria-hidden", "true");
  if (kind === GHOST_TRAIL) {
    const facingLeft = node.classList.contains("face-left");
    mark.className = `trail-mark trail-${kind}${facingLeft ? " ghost-left" : ""}`;
    const svg = node.querySelector(":scope > svg.char");
    if (svg) placeGhost(mark, at, svg, facingLeft);
    return mark;
  }
  const count = (trailCounts.get(node) || 0) + 1;
  trailCounts.set(node, count);
  const small = count % 2 ? "" : " trail-small";
  mark.className = `trail-mark trail-${kind} trail-${TRAILS[kind]?.motion || "puff"}${small}`;
  placeFlying(mark, at.point, at.dir);
  const art = drawTrailSprite(kind);
  if (art) mark.append(art);
  return mark;
}

// trail: { lifeMs, max } — 자국이 남는 시간과 한 사람 최대 개수(없으면 자국 기본값, 잔상은 GHOST 값).
// at: { point, dir } — 지금 발 자리와 걷는 방향
function dropMark(node, kind, at, trail) {
  const { lifeMs = TRAIL_LIFE_MS, max = TRAIL_MAX } = trail;
  const marks = trailMarks.get(node) || [];
  const mark = newMark(node, kind, at);
  if (lifeMs !== TRAIL_LIFE_MS) mark.style.setProperty("--trail-life", `${lifeMs}ms`);  // 사라지는 CSS 시간도 같게
  node.before(mark);
  marks.push(mark);
  if (marks.length > max) marks.shift().remove();
  trailMarks.set(node, marks);
  setTimeout(() => {
    mark.remove();
    const index = marks.indexOf(mark);
    if (index >= 0) marks.splice(index, 1);
  }, lifeMs);
}

// 자국을 찍을 때: 지난 자국 뒤 MIN 이상 지났고, 걸은 거리가 GAP 이상이거나 MAX 이상 지났을 때
function trailDue(state, now, gapPx) {
  const since = now - state.lastAt;
  if (since < TRAIL_MIN_MS) return false;
  return state.walked >= gapPx || since >= TRAIL_MAX_MS;
}

// 잔상: 자국과 달리 정해진 간격(GHOST.everyMs)마다 베낀다
function leaveGhosts(node, pointAt, dir) {
  const options = { lifeMs: GHOST.lifeMs, max: GHOST.max };
  const timer = setInterval(() => {
    dropMark(node, GHOST_TRAIL, { point: pointAt(performance.now()), dir }, options);
  }, GHOST.everyMs);
  return () => clearInterval(timer);
}

// 흩날리는 자국: 틱마다 걸은 거리를 사람의 trailWalked 에 더해 가며 trailDue 일 때 찍는다
function leaveDust(node, kind, pointAt, dir, from) {
  const state = trailWalked.get(node) || { walked: 0, lastAt: performance.now() };
  trailWalked.set(node, state);
  const gapPx = TRAIL_GAP_REM * remPx();  // 틱마다 getComputedStyle 을 부르지 않게 구간 시작에 한 번
  let last = from;
  const walkTo = (point) => {
    state.walked += Math.hypot(point.x - last.x, point.y - last.y);
    last = point;
  };
  const timer = setInterval(() => {
    const now = performance.now();
    const point = pointAt(now);
    walkTo(point);
    if (!trailDue(state, now, gapPx)) return;
    dropMark(node, kind, { point, dir }, {});
    state.walked = 0;
    state.lastAt = now;
  }, TRAIL_TICK_MS);
  return () => {
    clearInterval(timer);
    walkTo(pointAt(performance.now()));  // 마지막 틱 뒤에 걸은 몫도 다음 구간으로 넘긴다
  };
}

// 입은 걸음 자국(캐릭터 SVG 의 data-trail)이 있으면 걷는 동안 지나간 자리에 찍는다. 멈추는 함수를 돌려준다
function leaveTrail(node, path, duration) {
  const kind = node.querySelector(":scope > svg.char")?.dataset.trail;
  if (!kind || reducedMotion.matches) return () => {};
  const { from, to } = path;
  const length = Math.hypot(to.x - from.x, to.y - from.y) || 1;
  const dir = { x: (to.x - from.x) / length, y: (to.y - from.y) / length };
  const started = performance.now();
  const pointAt = (now) => {
    const progress = Math.min(1, (now - started) / duration);
    return { x: from.x + (to.x - from.x) * progress, y: from.y + (to.y - from.y) * progress };
  };
  if (kind === GHOST_TRAIL) return leaveGhosts(node, pointAt, dir);
  return leaveDust(node, kind, pointAt, dir, from);
}

// from → to 로 걷는다. 끝나면 true, 중간에 취소되면 false. 자국은 어디서나(매점 미리보기도, 7차 추가 F75) 같은 값
export async function stepTo(node, from, to, speed = SPEED_REM_PER_S) {
  const distance = Math.hypot(to.x - from.x, to.y - from.y);
  if (distance < 1) {
    placeAt(node, to.x, to.y);
    return true;
  }
  const duration = (distance / (speed * remPx())) * 1000;
  placeAt(node, to.x, to.y);
  node.style.setProperty("--z", String(Math.round(Math.max(from.y, to.y))));
  const animation = node.animate([{ transform: anchor(from.x, from.y) }, { transform: anchor(to.x, to.y) }],
    { duration, easing: `steps(${Math.max(1, Math.round(duration / STEP_MS))})` });
  const stopTrail = leaveTrail(node, { from, to }, duration);
  try {
    await animation.finished;
  } catch {
    return false;
  } finally {
    stopTrail();
  }
  node.style.setProperty("--z", String(Math.round(to.y)));
  return true;
}

// --- 돌아다니는 사람들 공용 (교실 wander.js·복도 hall-people.js) ---------------------------------
// 사람(walker)은 { member, node, x, y, busy, leaving, gone, until, plan } 를 가진다.

export const between = (min, max) => min + Math.random() * (max - min);
export const clamp = (value, min, max) => Math.min(Math.max(value, min), max);
export const pick = (items) => items[Math.floor(Math.random() * items.length)];
export const LANE_EPS_PX = 2;  // 통로·줄 위에 있는지 볼 때의 오차(px)

const RESIZE_SETTLE_MS = 200;
const RESIZE_WIDTH_PX = 4;    // 화면 폭이 바뀌면 다시 자리 잡는다
const RESIZE_HEIGHT_PX = 48;  // 책상 한 줄·메모 쓰는 사람 정도의 높이 변화는 그대로 둔다

// 층 크기가 크게 바뀌면(잠깐 기다렸다가) onMoved() — 교실 사람·동물이 새 자리로 옮겨 서게
export function watchResize(layer, onMoved) {
  let timer = null;
  let size = { width: layer.clientWidth, height: layer.clientHeight };
  new ResizeObserver(() => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const now = { width: layer.clientWidth, height: layer.clientHeight };
      const moved = Math.abs(now.width - size.width) > RESIZE_WIDTH_PX
        || Math.abs(now.height - size.height) > RESIZE_HEIGHT_PX;
      size = now;
      if (moved) onMoved();
    }, RESIZE_SETTLE_MS);
  }).observe(layer);
}

// choices: [[종류, 무게], ...] 에서 무게만큼의 확률로 하나
export function weightedChoice(choices) {
  const total = choices.reduce((sum, [, weight]) => sum + weight, 0);
  let roll = Math.random() * total;
  for (const [kind, weight] of choices) {
    roll -= weight;
    if (roll < 0) return kind;
  }
  return choices[0][0];
}

export function pathLength(from, points) {
  let length = 0;
  let at = from;
  for (const point of points) {
    length += Math.hypot(point.x - at.x, point.y - at.y);
    at = point;
  }
  return length;
}

// 점들을 따라 걷는다. turn(facing) 이 걷는 방향의 모습을 정한다. 새로 걷기 시작하면(다른 할 일·나가기·
// 화면 크기 바뀜 — walker.plan 이 바뀜) 하던 걸음은 그 자리에서 그친다. 끝까지 걸었으면 true
export async function walkPath(walker, points, speed, turn) {
  walker.plan += 1;
  const plan = walker.plan;
  for (const point of points) {
    if (walker.gone || walker.plan !== plan) return false;
    turn(walkFacing(point.x - walker.x, point.y - walker.y));
    const from = { x: walker.x, y: walker.y };
    walker.x = point.x;
    walker.y = point.y;
    if (!(await stepTo(walker.node, from, point, speed))) return false;
  }
  return !walker.gone && walker.plan === plan;
}

// 화면에서 거둔다 (걷던 중이면 그 자리에서 그친다)
export function removeWalker(people, walker) {
  walker.gone = true;
  walker.node.getAnimations().forEach((animation) => animation.cancel());
  walker.node.remove();
  people.delete(walker.member.id);
}

// 하던 일을 마친(머무를 시간이 지난) 사람마다 act(walker, walking, limit) 로 다음 할 일을 고르게 한다.
// 산만하지 않게 한꺼번에 걷는 사람은 share(전체의 몫)까지만, 넘으면 retry(ms 범위)만큼 뒤로 미룬다
export function forEachReady(people, { share, retry }, act) {
  const now = performance.now();
  const limit = Math.max(1, Math.ceil(people.size * share));
  for (const walker of people.values()) {
    if (walker.busy || walker.leaving || now < walker.until) continue;
    const walking = [...people.values()].filter((other) => other.busy).length;
    if (walking >= limit) {
      walker.until = now + between(...retry);
      continue;
    }
    act(walker, walking, limit);
  }
}
