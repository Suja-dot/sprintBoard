// 도트 캐릭터 걷기: 발밑 가운데(x, y)를 기준점으로 놓고, 칸 단위(steps)로 뚝뚝 끊어 옮긴다.
// 교실(wander.js)과 복도(lobby.js)가 함께 쓴다.

import { drawTrailSprite } from "./character.js";

const STEP_MS = 150;
const SPEED_REM_PER_S = 3.2;
// 걸음 자국(F37): 걷는 동안 이만큼마다 발밑에 하나 찍고, 0.6초 뒤 지운다. 한 사람 최대 8개
const TRAIL_EVERY_MS = 300;
const TRAIL_LIFE_MS = 600;
const TRAIL_MAX = 8;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const trailMarks = new WeakMap();  // 걷는 노드 → 지금 남아 있는 자국들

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

// 잔상(4차 F55): 걷는 캐릭터 그림을 그대로 베껴 반투명하게 남긴다 (크기는 지금 그려진 너비로)
const GHOST_TRAIL = "afterimage";

function addGhost(mark, node) {
  const svg = node.querySelector(":scope > svg.char");
  if (!svg) return;
  const ghost = svg.cloneNode(true);
  ghost.removeAttribute("aria-label");
  mark.style.width = `${svg.getBoundingClientRect().width}px`;
  mark.append(ghost);
}

// trail: { lifeMs, max } — 자국이 남는 시간과 한 사람 최대 개수. 매점 미리보기(5차 F64)는 칸을 건너는 동안 남긴다
function dropMark(node, kind, point, trail) {
  const { lifeMs = TRAIL_LIFE_MS, max = TRAIL_MAX } = trail;
  const marks = trailMarks.get(node) || [];
  const mark = document.createElement("span");
  mark.className = `trail-mark trail-${kind}`;
  mark.setAttribute("aria-hidden", "true");
  mark.style.transform = `translate(${point.x}px, ${point.y}px) translate(-50%, -50%)`;
  if (lifeMs !== TRAIL_LIFE_MS) mark.style.setProperty("--trail-life", `${lifeMs}ms`);  // 사라지는 CSS 시간도 같게
  if (kind === GHOST_TRAIL) addGhost(mark, node);
  else {
    const art = drawTrailSprite(kind);  // 5차 F63 의 자국은 픽셀 그림, 예전 자국은 CSS 도형
    if (art) mark.append(art);
  }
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

// 입은 걸음 자국(캐릭터 SVG 의 data-trail)이 있으면 걷는 동안 지나간 자리에 찍는다. 멈추는 함수를 돌려준다
function leaveTrail(node, path, duration, trail) {
  const kind = node.querySelector(":scope > svg.char")?.dataset.trail;
  if (!kind || reducedMotion.matches) return () => {};
  const { from, to } = path;
  const started = performance.now();
  const timer = setInterval(() => {
    const progress = Math.min(1, (performance.now() - started) / duration);
    const point = { x: from.x + (to.x - from.x) * progress, y: from.y + (to.y - from.y) * progress };
    dropMark(node, kind, point, trail);
  }, TRAIL_EVERY_MS);
  return () => clearInterval(timer);
}

// from → to 로 걷는다. 끝나면 true, 중간에 취소되면 false. trail 은 자국 선택값({ lifeMs, max }, 없으면 복도·교실 값)
export async function stepTo(node, from, to, speed = SPEED_REM_PER_S, trail = {}) {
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
  const stopTrail = leaveTrail(node, { from, to }, duration, trail);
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
