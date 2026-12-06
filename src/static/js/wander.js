// 쉬는 사람들(진행 중인 일도, 쓰는 메모도 없는 참여자)이 교실을 돌아다닌다.
// 각자 한동안(열 초 안팎) 한 가지를 하다가 다음 할 일을 무작위로 고른다:
//   think  화이트보드 앞에 서서 보드를 보며 생각한다 (머리를 갸웃, 물음표 생각 풍선)
//   look   메모판 앞에 서서 두리번거린다 (머리를 좌우로)
//   roam   교실 바닥 가운데(책상 사이 통로·책상 줄 사이·빈 바닥)로 걸어가 멈춰 선다. 반쯤은 서서 생각에 잠긴다
//   chat   한가한 사람 둘이 바닥에서 만나 옆모습으로 마주 보고 이야기한다 (말풍선이 번갈아)
// 걷는 길은 책상을 가로지르지 않게 가로 통로(보드 앞·책상 줄 사이·맨 뒤)와 세로 통로(책상 옆·책상 사이)로만 다닌다.
// 산만하지 않게 동시에 걷는 사람 수를 줄인다. 자리는 화면마다 따로 정한다. 움직임 줄이기 설정이면 보드 앞에 가만히 선다.
// 할 일을 막 끝낸 사람(cheer)은 그 자리에서 (걷던 중이면 도착해서) 잠깐 두 팔을 들고 만세한다.

import { el } from "./api.js";
import { drawCharacter } from "./character.js";
import { placeAt, stepTo, WALK_POSES, walkFacing } from "./walk.js";

const TICK_MS = 800;
const STAY_MS = { think: [9000, 16000], look: [7000, 12000], roam: [8000, 15000], chat: [14000, 22000] };
const CHOICES = [["think", 3], ["look", 2], ["roam", 4], ["chat", 2]];
const POSE_AT = { think: "standing", look: "standing", roam: "front", chat: "standing-side" };
const PONDER_CHANCE = 0.5;        // 바닥에 멈춰 서면 이만큼은 생각에 잠긴다
const FIRST_WAIT_MS = [2500, 12000];
const RETRY_MS = [1500, 4000];    // 걷는 사람이 많으면 이만큼 기다렸다 다시
const WALKERS_SHARE = 1 / 3;      // 한꺼번에 걷는 사람은 쉬는 사람의 이 정도까지
const MIN_CHAT_MS = 5000;         // 늦게 도착해도 이만큼은 이야기한다
const CHEER_MS = 3500;            // 할 일을 끝내고 만세하는 동안
const WALK_SPEED_REM = 2.8;
const MAX_TRIP_REM = 24;          // 바닥을 돌아다닐 때는 이 거리 안쪽 자리를 고른다 (멀리 가로지르지 않게)
const MAX_WALK_S = 7;             // 보드 앞까지처럼 먼 길도 이 안에 닿게 걸음을 조금 재촉한다
const RESIZE_SETTLE_MS = 200;
const SPOT_TRIES = 8;
const PERSONAL_SPACE_REM = 4.5;  // 서로 이만큼은 떨어져 선다
const CROWDED_REM = 3;           // 이보다 붙어야 하면 붐비니 다른 데로 (좁은 화면)
const CHAT_GAP_REM = 2.2;        // 마주 보고 이야기할 때 둘 사이 가운데에서 각자 떨어진 거리
const LANE_TOP_REM = 3;          // 세로 통로에 멈춰 설 때 보드 앞 통로에서 이만큼은 내려온다
const EXIT_SPEED_REM = 4.5;  // 나갈 때는 평소보다 조금 빠른 걸음으로
const EXIT_MAX_S = 3.2;      // 아무리 멀어도 이 안에 나간다
const EPS = 2;              // 통로 위에 있는지 볼 때의 오차(px)

const between = (min, max) => min + Math.random() * (max - min);
const spread = (range) => (range.x1 > range.x0 ? between(range.x0, range.x1) : (range.x0 + range.x1) / 2);
const pick = (items) => items[Math.floor(Math.random() * items.length)];

function weightedChoice() {
  const total = CHOICES.reduce((sum, [, weight]) => sum + weight, 0);
  let roll = Math.random() * total;
  for (const [kind, weight] of CHOICES) {
    roll -= weight;
    if (roll < 0) return kind;
  }
  return CHOICES[0][0];
}

function pathLength(from, points) {
  let length = 0;
  let at = from;
  for (const point of points) {
    length += Math.hypot(point.x - at.x, point.y - at.y);
    at = point;
  }
  return length;
}

// 가장 덜 돌아가는 통로: from 에서 통로까지 + 통로에서 to 까지가 가장 짧은 것
function nearestVia(values, from, to) {
  return values.reduce((best, value) =>
    (Math.abs(from - value) + Math.abs(value - to) < Math.abs(from - best) + Math.abs(best - to) ? value : best));
}

// 통로 길 찾기. 모든 자리는 가로 통로(corridors: y) 위나 세로 통로(lanes: x) 위에 있다.
// 가로 통로에서는 옆으로, 세로 통로에서는 위아래로만 걸어 책상을 가로지르지 않는다
export function routeBetween(from, to, geo) {
  if (!geo.lanes.length) return [to];
  const corridorOf = (point) => geo.corridors.find((y) => Math.abs(point.y - y) < EPS);
  const laneOf = (point) => geo.lanes.find((x) => Math.abs(point.x - x) < EPS);
  const toCorridor = corridorOf(to);
  const fromLane = laneOf(from);
  if (corridorOf(from) !== undefined && toCorridor !== undefined && Math.abs(from.y - to.y) < EPS) return [to];
  if (fromLane !== undefined && fromLane === laneOf(to)) return [to];
  const path = [];
  let at = from;
  if (corridorOf(from) === undefined) {
    // 세로 통로 가운데에 서 있으면 먼저 위아래 가로 통로로
    const y = toCorridor ?? nearestVia(geo.corridors, from.y, to.y);
    at = { x: from.x, y };
    path.push(at);
    if (toCorridor !== undefined) {
      path.push(to);
      return path;
    }
  }
  const lane = toCorridor === undefined ? laneOf(to) ?? nearestVia(geo.lanes, at.x, to.x)
    : nearestVia(geo.lanes, at.x, to.x);
  path.push({ x: lane, y: at.y });
  if (toCorridor !== undefined) path.push({ x: lane, y: to.y });
  path.push(to);
  return path.filter((point, index) => {
    const before = index ? path[index - 1] : from;
    return Math.hypot(point.x - before.x, point.y - before.y) >= 1;
  });
}

// places(): 지금 화면에서 잰 자리들(layer 기준 px).
//   { rem, board, memo, front: {x0, x1, y}, corridors: [y...] (위에서 아래로, 맨 앞이 보드 앞 통로),
//     lanes: [x...], floorX: [x0, x1], exit: {x, y},
//     avoid: [[x0, x1]...] 보드 앞 통로에서 서지 않을 곳(복합기·쓰레기통, 화이트보드 앞에서 할 일을 쓰는 사람) }
// makePerson(member, pose): 이름 말풍선이 달린 .person 노드. poseLabel(member, pose): 화면 읽기용 이름표
export function createWander({ layer, places, makePerson, poseLabel, reduced }) {
  const people = new Map();
  let started = false;

  // left: 옆모습으로 왼쪽을 본다(그림을 좌우로 뒤집는다)
  function setPose(walker, pose, mood = "", left = false) {
    walker.node.classList.toggle("face-left", left);
    if (walker.pose !== pose || walker.redraw) {
      const svg = drawCharacter(walker.member.character, pose, poseLabel(walker.member, pose));
      walker.node.querySelector(":scope > svg.char").replaceWith(svg);
      walker.pose = pose;
      walker.redraw = false;
      walker.node.dataset.pose = pose;
    }
    walker.mood = mood;
    walker.node.classList.toggle("thinking", mood === "think");
    walker.node.classList.toggle("looking", mood === "look");
    walker.node.classList.toggle("talking", mood === "chat");
    walker.node.classList.toggle("cheering", mood === "cheer");
  }

  // 만세: 그 자리에 앞모습으로 서서 두 팔을 번쩍. 끝나면(tick) 다시 돌아다닌다
  function startCheer(walker) {
    walker.node.classList.remove("talk-1");
    setPose(walker, "cheer", "cheer");
    walker.until = Math.max(walker.until, walker.cheerUntil);
  }

  function put(walker, spot) {
    walker.x = spot.x;
    walker.y = spot.y;
    walker.goal = { x: spot.x, y: spot.y };
    placeAt(walker.node, spot.x, spot.y);
  }

  // 책상 앞·메모판 앞처럼 통로 밖 자리는 바로 아래(또는 가까운) 가로 통로 위로 옮긴다
  function snap(point, geo) {
    const y = geo.corridors.find((corridor) => corridor >= point.y - geo.rem) ?? geo.corridors.at(-1);
    return { x: Math.min(Math.max(point.x, geo.floorX[0]), geo.floorX[1]), y };
  }

  // 보드 앞 통로에서 비켜야 할 자리(avoid)에 걸리면 가까운 쪽 옆으로 비켜 선다 (통로 왼쪽 끝을 넘으면 오른쪽으로)
  function clearOf(x, geo) {
    let spot = x;
    for (const [left, right] of geo.avoid) {
      if (spot > left && spot < right) spot = spot - left < right - spot && left > geo.front.x0 ? left : right;
    }
    return spot;
  }

  function rawSpot(kind, geo) {
    if (kind === "think") return { x: clearOf(spread(geo.board), geo), y: geo.board.y };
    if (kind === "look") return { x: clearOf(spread(geo.memo), geo), y: geo.memo.y };
    const inner = geo.corridors.slice(1);
    if (kind === "roam" && geo.lanes.length && Math.random() < 0.5) {
      return { x: pick(geo.lanes), y: between(geo.corridors[0] + geo.rem * LANE_TOP_REM, geo.corridors.at(-1)) };
    }
    const margin = kind === "chat" ? geo.rem * CHAT_GAP_REM : 0;
    return { x: between(geo.floorX[0] + margin, geo.floorX[1] - margin), y: pick(inner) };
  }

  // 이야기는 둘이 설 자리 두 곳, 나머지는 한 곳
  function standSpots(kind, spot, geo) {
    if (kind !== "chat") return [spot];
    const gap = geo.rem * CHAT_GAP_REM;
    return [{ x: spot.x - gap, y: spot.y }, { x: spot.x + gap, y: spot.y }];
  }

  // 다른 사람이 서 있거나 가고 있는 자리와 겹치지 않게 몇 군데 뽑아 보고 가장 넉넉한 곳으로.
  // from(지금 서 있는 곳)이 있으면 바닥 돌아다니기·이야기는 가까운 자리(MAX_TRIP_REM 안)를 먼저 고른다
  function roomiest(kind, geo, selves, from = null) {
    const others = [...people.values()].filter((other) => !selves.includes(other));
    const gapOf = (spot) => Math.min(Infinity, ...standSpots(kind, spot, geo).flatMap((stand) =>
      others.map((other) => Math.hypot(other.goal.x - stand.x, (other.goal.y - stand.y) * 2))));
    const near = (spot) => !from || !["roam", "chat"].includes(kind)
      || pathLength(from, routeBetween(from, spot, geo)) <= geo.rem * MAX_TRIP_REM;
    let best = { spot: rawSpot(kind, geo), gap: -1, near: false };
    for (let tries = 0; tries < SPOT_TRIES * 2; tries += 1) {
      const spot = rawSpot(kind, geo);
      const candidate = { spot, gap: gapOf(spot), near: near(spot) };
      if (candidate.near && candidate.gap >= geo.rem * PERSONAL_SPACE_REM) return candidate;
      if (candidate.near > best.near || (candidate.near === best.near && candidate.gap > best.gap)) best = candidate;
    }
    return best;
  }

  // 하려던 곳이 붐비면(좁은 화면에 사람이 많을 때) 가장 넉넉한 다른 할 일로 바꾼다
  function spotFor(kind, geo, self, from = null) {
    let best = { kind, ...roomiest(kind, geo, [self], from) };
    if (best.gap >= geo.rem * CROWDED_REM) return best;
    for (const other of ["roam", "think", "look"]) {
      const alternative = roomiest(other, geo, [self], from);
      if (alternative.gap > best.gap) best = { kind: other, ...alternative };
    }
    return best;
  }

  // 새로 걷기 시작하면(다른 할 일·나가기·화면 크기 바뀜) 하던 걸음은 그 자리에서 그친다
  async function walk(walker, points, speed = WALK_SPEED_REM) {
    walker.plan += 1;
    const plan = walker.plan;
    for (const point of points) {
      if (walker.gone || walker.plan !== plan) return false;
      const facing = walkFacing(point.x - walker.x, point.y - walker.y);
      setPose(walker, WALK_POSES[facing.view], "", facing.left);
      const from = { x: walker.x, y: walker.y };
      walker.x = point.x;
      walker.y = point.y;
      if (!(await stepTo(walker.node, from, point, speed))) return false;
    }
    return !walker.gone && walker.plan === plan;
  }

  function moodAt(kind) {
    if (kind === "roam") return Math.random() < PONDER_CHANCE ? "think" : "";
    return { think: "think", look: "look", chat: "chat" }[kind];
  }

  // chat: { left: 왼쪽을 보고 선다, second: 말풍선을 반 박자 늦게, until: 함께 끝낼 때 }
  async function go(walker, kind, target, geo, chat = null) {
    walker.busy = true;
    walker.kind = kind;
    walker.goal = { x: target.x, y: target.y };
    const path = routeBetween(walker, target, geo);
    const speed = Math.max(WALK_SPEED_REM, pathLength(walker, path) / geo.rem / MAX_WALK_S);
    if (!(await walk(walker, path, speed))) return;
    if (walker.cheerUntil > performance.now()) {
      // 걷는 동안 일을 끝냈으면 도착해서 만세부터
      walker.busy = false;
      startCheer(walker);
      return;
    }
    setPose(walker, POSE_AT[kind], moodAt(kind), chat?.left ?? false);
    walker.node.classList.toggle("talk-1", Boolean(chat?.second));
    walker.busy = false;
    const now = performance.now();
    walker.until = chat ? Math.max(chat.until, now + MIN_CHAT_MS) : now + between(...STAY_MS[kind]);
  }

  // 이야기: 한가한(걷고 있지 않은) 사람 하나를 불러 바닥 한가운데서 만나 마주 본다
  function startChat(walker, geo) {
    const partner = [...people.values()].find((other) => other !== walker && !other.busy && !other.leaving);
    if (!partner) return false;
    const { spot, gap } = roomiest("chat", geo, [walker, partner], walker);
    if (gap < geo.rem * CROWDED_REM) return false;
    const [leftSpot, rightSpot] = standSpots("chat", spot, geo);
    const [first, second] = walker.x <= partner.x ? [walker, partner] : [partner, walker];
    const until = performance.now() + between(...STAY_MS.chat);
    go(first, "chat", leftSpot, geo, { left: false, second: false, until });
    go(second, "chat", rightSpot, geo, { left: true, second: true, until });
    return true;
  }

  function next(walker, geo) {
    const kind = weightedChoice();
    if (kind === "chat" && startChat(walker, geo)) return;
    const chosen = spotFor(kind === "chat" ? "roam" : kind, geo, walker, walker);
    go(walker, chosen.kind, chosen.spot, geo);
  }

  function tick() {
    if (document.hidden || reduced() || !people.size) return;
    const now = performance.now();
    const limit = Math.max(1, Math.ceil(people.size * WALKERS_SHARE));
    let geo = null;
    for (const walker of people.values()) {
      if (walker.pose === "cheer" && now >= walker.cheerUntil && !walker.busy) setPose(walker, "front");
      if (walker.busy || walker.leaving || now < walker.until) continue;
      const walking = [...people.values()].filter((other) => other.busy).length;
      if (walking >= limit) {
        walker.until = now + between(...RETRY_MS);
        continue;
      }
      geo ??= places();
      next(walker, geo);
    }
  }

  function add(member, geo, from = null) {
    const node = makePerson(member, "standing");
    node.append(el("span", { class: "think-bubble", "aria-hidden": "true", text: "?" }),
      el("span", { class: "talk-bubble", "aria-hidden": "true" }),
      el("span", { class: "cheer-bubble", "aria-hidden": "true", text: "만세!" }));
    const walker = { member, node, pose: "standing", mood: "", kind: "think", x: 0, y: 0,
      goal: { x: -1e6, y: -1e6 }, busy: false, until: 0, gone: false, leaving: false, redraw: false, plan: 0,
      cheerUntil: 0 };
    people.set(member.id, walker);
    layer.append(node);
    if (from) {
      // 책상에서 막 일어난 사람: 책상 앞 통로에서 잠깐 섰다가 다음 할 일을 고른다
      put(walker, snap(from, geo));
      setPose(walker, "front");
      walker.kind = "roam";
      return walker;
    }
    // 처음 들어왔을 때는 걸어오지 않고 곧장 어딘가에 서 있다가, 조금씩 엇갈려 움직이기 시작한다
    const wanted = reduced() ? "think" : pick(["think", "look", "roam"]);
    const { kind, spot } = spotFor(wanted, geo, walker);
    walker.kind = kind;
    put(walker, spot);
    setPose(walker, POSE_AT[kind], reduced() ? "" : moodAt(kind));
    walker.until = performance.now() + between(...FIRST_WAIT_MS);
    return walker;
  }

  function remove(walker) {
    walker.gone = true;
    walker.node.getAnimations().forEach((animation) => animation.cancel());
    walker.node.remove();
    people.delete(walker.member.id);
  }

  // 쉬는 사람 목록이 바뀌면: 빠진 사람은 거두고(일을 맡아 책상으로 간다), 새로 쉬게 된 사람은 책상 앞에서 일어난다
  function sync(members, deskSpot) {
    const ids = new Set(members.map((member) => member.id));
    for (const walker of [...people.values()]) {
      if (!ids.has(walker.member.id) && !walker.leaving) remove(walker);
    }
    let geo = null;
    for (const member of members) {
      const walker = people.get(member.id);
      if (walker) {
        if (JSON.stringify(walker.member.character) !== JSON.stringify(member.character)) {
          walker.member = member;
          walker.redraw = true;
          setPose(walker, walker.pose, walker.mood, walker.node.classList.contains("face-left"));
        }
        walker.member = member;
        continue;
      }
      geo ??= places();
      const from = started && !reduced() ? deskSpot(member.id) : null;
      const added = add(member, geo, from);
      if (from) added.until = performance.now() + between(...RETRY_MS);
    }
    started = true;
  }

  // 화면 크기가 바뀌면 자리 기준이 달라지므로 각자 하던 일의 자리로 곧장 옮긴다 (이야기하던 둘은 흩어진다)
  function resettle() {
    const geo = places();
    for (const walker of people.values()) {
      if (walker.leaving) continue;
      walker.plan += 1;
      walker.node.getAnimations().forEach((animation) => animation.cancel());
      walker.busy = false;
      const chosen = spotFor(walker.kind === "chat" ? "roam" : walker.kind, geo, walker);
      walker.kind = chosen.kind;
      walker.node.classList.remove("talk-1");
      put(walker, chosen.spot);
      setPose(walker, POSE_AT[chosen.kind], reduced() ? "" : moodAt(chosen.kind));
      walker.until = performance.now() + between(...FIRST_WAIT_MS);
    }
  }

  // 로비로 나가기: 내 캐릭터가 (없으면 from 자리에서 나타나) 통로를 따라 나가는 화살표까지 빠르게 걸어가 사라진다
  async function walkOut(member, from) {
    const geo = places();
    let walker = people.get(member.id);
    if (!walker) walker = add(member, geo, from || { x: spread(geo.board), y: geo.board.y });
    walker.leaving = true;
    walker.node.getAnimations().forEach((animation) => animation.cancel());
    walker.node.classList.remove("talk-1");
    setPose(walker, walker.pose, "");
    const door = { x: geo.exit.x, y: geo.exit.y };
    const path = routeBetween(walker, door, geo);
    const distance = pathLength(walker, path) + geo.rem * 3;
    const speed = Math.max(EXIT_SPEED_REM, distance / geo.rem / EXIT_MAX_S);
    if (!(await walk(walker, path, speed))) return;
    walker.node.classList.add("leaving");
    await walk(walker, [{ x: door.x - geo.rem * 3, y: door.y }], speed);
  }

  // 책상이 한 줄 늘거나 메모 쓰는 사람이 서는 정도로는 그대로 두고, 화면 폭이 바뀌거나 높이가 크게 달라질 때만
  let resizeTimer = null;
  let size = { width: layer.clientWidth, height: layer.clientHeight };
  new ResizeObserver(() => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      const now = { width: layer.clientWidth, height: layer.clientHeight };
      const moved = Math.abs(now.width - size.width) > 4 || Math.abs(now.height - size.height) > 48;
      size = now;
      if (moved && people.size) resettle();
    }, RESIZE_SETTLE_MS);
  }).observe(layer);
  setInterval(tick, TICK_MS);

  // 화이트보드 앞에 누가 할 일을 쓰러 나오면, 그 자리에 서 있던 사람은 옆으로 몇 걸음 비켜 선다
  function makeWay() {
    if (!people.size) return;
    const geo = places();
    for (const walker of people.values()) {
      if (walker.busy || walker.leaving || Math.abs(walker.y - geo.corridors[0]) > geo.rem) continue;
      const x = clearOf(walker.x, geo);
      if (x === walker.x) continue;
      if (reduced()) put(walker, { x, y: walker.y });
      else go(walker, walker.kind, { x, y: walker.y }, geo);
    }
  }

  // 할 일을 끝낸 사람. 쉬는 사람 중에 없으면(책상에서 일하는 중 등) false
  function cheer(memberId) {
    const walker = people.get(memberId);
    if (!walker || walker.leaving || reduced()) return false;
    walker.cheerUntil = performance.now() + CHEER_MS;
    if (!walker.busy) startCheer(walker);
    return true;
  }

  return { sync, walkOut, cheer, makeWay, has: (memberId) => people.has(memberId) };
}
