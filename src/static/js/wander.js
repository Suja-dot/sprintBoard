// 쉬는 사람들(진행 중인 일도, 쓰는 메모도 없는 참여자)이 교실을 돌아다닌다.
// 각자 한동안(열 초 안팎) 한 가지를 하다가 다음 할 일을 무작위로 고른다:
//   think  화이트보드 앞에 서서 보드를 보며 생각한다 (머리를 갸웃, 물음표 생각 풍선)
//   look   메모판 앞에 서서 두리번거린다 (머리를 좌우로)
//   roam   교실 바닥 가운데(책상 사이 통로·책상 줄 사이·빈 바닥)로 걸어가 멈춰 선다. 반쯤은 서서 생각에 잠긴다
//   chat   한가한 사람 둘이 바닥에서 만나 옆모습으로 마주 보고 이야기한다 (말풍선이 번갈아)
//   use    (3단계 F42·F44) 쉼터 가구를 쓴다 — USES 표: 소파·빈백에 앉아 쉬기(소파에 앉으면 TV 가 켜진다),
//          탕비실에서 커피를 내리고(김) 돌아서 마시기, 정수기 물 마시기, 책장에서 책을 꺼내 읽기, 화분에 물 주기,
//          벽난로 앞에서 손 쬐기, (4차 F55) 게임기 앞 방석에 둘이 나란히 앉아 게임하기(화면이 깜박).
//          한 가구는 한 사람만(소파는 둘, 게임기는 한가한 사람이 둘 있을 때만 둘이 함께)
//   pet    (3단계 F41) 바닥에 쉬고 있는 동물에게 다가가 옆모습으로 쓰다듬는다 (하트)
// 걷는 길은 책상을 가로지르지 않게 가로 통로(보드 앞·책상 줄 사이·맨 뒤)와 세로 통로(책상 옆·책상 사이)로만 다닌다.
// 산만하지 않게 동시에 걷는 사람 수를 줄인다. 자리는 화면마다 따로 정한다. 움직임 줄이기 설정이면 보드 앞에 가만히 선다.
// 할 일을 막 끝낸 사람(cheer)은 그 자리에서 (걷던 중이면 도착해서) 잠깐 두 팔을 들고 만세한다.

import { el } from "./api.js";
import { drawCharacter } from "./character.js";
import { drawProp } from "./room-view.js";
import { between, forEachReady, LANE_EPS_PX as EPS, pathLength, pick, placeAt, removeWalker, WALK_POSES, walkPath,
  watchResize, weightedChoice } from "./walk.js";

const TICK_MS = 800;
const STAY_MS = { think: [9000, 16000], look: [7000, 12000], roam: [8000, 15000], chat: [14000, 22000],
  pet: [5000, 8000] };
const CHOICES = [["think", 3], ["look", 2], ["roam", 4], ["chat", 2], ["use", 3], ["pet", 2]];
const POSE_AT = { think: "standing", look: "standing", roam: "front", chat: "standing-side", pet: "standing-side" };
// 쉼터 가구 쓰기 (F42·F44): 어디에(seat 앉는 자리·front 가구 앞·side 오른쪽 옆) 어떤 자세로 얼마나,
// 다 쓰면 이어서 할 자세(then: 탕비실 → 컵 들고 마시기, 책장 → 책 읽기)
const USES = {
  sofa: { seats: 2, at: "seat", pose: "lounging", stay: [12000, 22000] },
  beanbag: { seats: 1, at: "seat", pose: "lounging", stay: [10000, 18000] },
  pantry: { seats: 1, at: "front", pose: "standing", stay: [3500, 5000], then: { pose: "sipping", stay: [6000, 9000] } },
  water_cooler: { seats: 1, at: "side", pose: "standing-side", mood: "drink", left: true, stay: [4000, 6000] },
  bookshelf: { seats: 1, at: "front", pose: "standing", stay: [2500, 4000], then: { pose: "reading", stay: [8000, 14000] } },
  big_plant: { seats: 1, at: "side", pose: "standing-side", mood: "water", left: true, stay: [5000, 8000] },
  fireplace: { seats: 1, at: "front", pose: "warming", stay: [8000, 14000] },
  game_console: { seats: 2, at: "seat", pose: "lounging", together: true, stay: [12000, 20000] },
};
const MOOD_CLASSES = { think: "thinking", look: "looking", chat: "talking", cheer: "cheering", drink: "drinking",
  water: "watering", pet: "petting" };
const SIP_STEP_REM = 2.5;  // 커피를 내린 뒤 이만큼 비켜 서서 마신다
const PET_GAP_REM = 1.9;   // 동물 옆 이만큼에 서서 쓰다듬는다
const PONDER_CHANCE = 0.5;        // 바닥에 멈춰 서면 이만큼은 생각에 잠긴다
const FIRST_WAIT_MS = [2500, 12000];
const RETRY_MS = [1500, 4000];    // 걷는 사람이 많으면 이만큼 기다렸다 다시
const WALKERS_SHARE = 1 / 3;      // 한꺼번에 걷는 사람은 쉬는 사람의 이 정도까지
const MIN_CHAT_MS = 5000;         // 늦게 도착해도 이만큼은 이야기한다
const CHEER_MS = 3500;            // 할 일을 끝내고 만세하는 동안
const WALK_SPEED_REM = 2.8;
const MAX_TRIP_REM = 24;          // 바닥을 돌아다닐 때는 이 거리 안쪽 자리를 고른다 (멀리 가로지르지 않게)
const MAX_WALK_S = 7;             // 보드 앞까지처럼 먼 길도 이 안에 닿게 걸음을 조금 재촉한다
const SPOT_TRIES = 8;
const PERSONAL_SPACE_REM = 4.5;  // 서로 이만큼은 떨어져 선다
const CROWDED_REM = 3;           // 이보다 붙어야 하면 붐비니 다른 데로 (좁은 화면)
const CHAT_GAP_REM = 2.2;        // 마주 보고 이야기할 때 둘 사이 가운데에서 각자 떨어진 거리
const LANE_TOP_REM = 3;          // 세로 통로에 멈춰 설 때 보드 앞 통로에서 이만큼은 내려온다
const EXIT_SPEED_REM = 4.5;  // 나갈 때는 평소보다 조금 빠른 걸음으로
const EXIT_MAX_S = 3.2;      // 아무리 멀어도 이 안에 나간다

const spread = (range) => (range.x1 > range.x0 ? between(range.x0, range.x1) : (range.x0 + range.x1) / 2);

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

// 쉼터(lounge)까지 가는 길. 쉼터는 줄마다 앞 통로(levels[].y)가 있고, 책상 바닥 맨 뒤 통로에서 가구 사이 틈
// (gates)으로만 내려간다. 쉼터가 없거나 쉼터를 지나지 않으면 routeBetween 그대로. 동물(pets.js)도 같은 길로 다닌다
export function routeAll(from, to, geo) {
  const levels = geo.lounge?.levels;
  if (!levels?.length) return routeBetween(from, to, geo);
  const levelOf = (point) => levels.findIndex((level) => Math.abs(point.y - level.y) < EPS);
  const goal = levelOf(to);
  let level = levelOf(from);
  if (level < 0 && goal < 0) return routeBetween(from, to, geo);
  const back = geo.corridors.at(-1);
  const path = [];
  let at = from;
  if (level < 0) {
    const top = { x: nearestVia(levels[0].gates, from.x, to.x), y: back };
    path.push(...routeBetween(from, top, geo));
    at = top;
  }
  while (level !== goal) {
    const down = goal > level;
    const crossing = levels[down ? level + 1 : level];
    const gate = nearestVia(crossing.gates, at.x, to.x);
    level += down ? 1 : -1;
    const y = level < 0 ? back : levels[level].y;
    path.push({ x: gate, y: at.y }, { x: gate, y });
    at = { x: gate, y };
  }
  path.push(...(goal < 0 ? routeBetween(at, to, geo) : [to]));
  return path.filter((point, index) => {
    const before = index ? path[index - 1] : from;
    return Math.hypot(point.x - before.x, point.y - before.y) >= 1;
  });
}

// places(): 지금 화면에서 잰 자리들(layer 기준 px).
//   { rem, board, memo, front: {x0, x1, y}, corridors: [y...] (위에서 아래로, 맨 앞이 보드 앞 통로),
//     lanes: [x...], floorX: [x0, x1], exit: {x, y},
//     avoid: [[x0, x1]...] 보드 앞 통로에서 서지 않을 곳(복합기·쓰레기통, 화이트보드 앞에서 할 일을 쓰는 사람),
//     lounge: 쉼터 자리(lounge.js measure, 없으면 null) }
// makePerson(member, pose): 이름 말풍선이 달린 .person 노드. poseLabel(member, pose): 화면 읽기용 이름표
// onUse(가구 id, 쓰는 중): 가구 움직임(TV·김·물방울)을 켜고 끈다. pets(): 쓰다듬을 동물 (pets.js)
export function createWander({ layer, places, makePerson, poseLabel, reduced, onUse = () => {}, pets = () => null }) {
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
    for (const [name, className] of Object.entries(MOOD_CLASSES)) walker.node.classList.toggle(className, mood === name);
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
      || pathLength(from, routeAll(from, spot, geo)) <= geo.rem * MAX_TRIP_REM;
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
  function walk(walker, points, speed = WALK_SPEED_REM) {
    return walkPath(walker, points, speed, (facing) => setPose(walker, WALK_POSES[facing.view], "", facing.left));
  }

  function moodAt(kind) {
    if (kind === "roam") return Math.random() < PONDER_CHANCE ? "think" : "";
    return { think: "think", look: "look", chat: "chat", pet: "pet" }[kind] ?? "";
  }

  // 쓰던 가구를 놓는다 (같은 가구를 쓰는 사람이 없으면 가구 움직임도 끈다)
  function release(walker) {
    const used = walker.use;
    if (!used) return;
    walker.use = null;
    if (![...people.values()].some((other) => other.use === used)) onUse(used, false);
  }

  // plan: { pose, mood, left, stay, chat: { second, until }, seat: 앉는 자리(통로에서 한 걸음 더), use: 가구 id,
  //         then: 다 쓴 뒤 이어서 할 자세 } — 없으면 kind 의 기본값
  async function go(walker, kind, target, geo, plan = {}) {
    release(walker);
    walker.busy = true;
    walker.kind = kind;
    walker.goal = { x: target.x, y: target.y };
    // 소파·빈백에 앉아 있었으면 먼저 앞 통로로 내려선다
    const start = walker.exitTo;
    walker.exitTo = plan.seat ? target : null;
    const path = [...(start ? [start] : []), ...routeAll(start || walker, target, geo), ...(plan.seat ? [plan.seat] : [])];
    const speed = Math.max(WALK_SPEED_REM, pathLength(walker, path) / geo.rem / MAX_WALK_S);
    if (!(await walk(walker, path, speed))) return;
    if (walker.cheerUntil > performance.now()) {
      // 걷는 동안 일을 끝냈으면 도착해서 만세부터
      walker.busy = false;
      startCheer(walker);
      return;
    }
    setPose(walker, plan.pose || POSE_AT[kind], plan.mood ?? moodAt(kind), plan.left ?? plan.chat?.left ?? false);
    walker.node.classList.toggle("talk-1", Boolean(plan.chat?.second));
    walker.busy = false;
    const now = performance.now();
    walker.until = plan.chat ? Math.max(plan.chat.until, now + MIN_CHAT_MS) : now + between(...(plan.stay || STAY_MS[kind]));
    walker.then = plan.then || null;
    if (plan.use) {
      walker.use = plan.use;
      onUse(plan.use, true);
    }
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
    go(first, "chat", leftSpot, geo, { chat: { left: false, second: false, until } });
    go(second, "chat", rightSpot, geo, { chat: { left: true, second: true, until } });
    return true;
  }

  // 가구 쓰기: 놓인 가구 중 자리가 남은 것 하나 (움직임 줄이기면 tick 이 돌지 않아 쓰지 않는다).
  // 둘이 함께 쓰는 가구(게임기)는 비어 있고 같이 갈 한가한 사람이 있을 때만
  function usersOf(id) {
    return [...people.values()].filter((other) => other.use === id || other.heading === id).length;
  }

  function idlePartner(walker) {
    return [...people.values()].find((other) => other !== walker && !other.busy && !other.leaving && !other.use);
  }

  function freeUses(geo, walker) {
    const pieces = geo.lounge?.pieces;
    if (!pieces) return [];
    return Object.entries(USES).filter(([id, use]) => pieces.has(id)
      && (use.together ? usersOf(id) === 0 && idlePartner(walker) : usersOf(id) < use.seats));
  }

  function useSpot(walker, id, use, piece) {
    if (use.at === "front") return { target: piece.front };
    if (use.at === "side") return { target: piece.side };
    // 앉은 사람은 지금 자리, 걸어가는 중인 사람은 고른 자리(seatX)를 빼고 고른다
    const taken = [...people.values()].filter((other) => other !== walker)
      .map((other) => (other.use === id ? other.x : other.heading === id ? other.seatX : null))
      .filter((x) => x !== null && x !== undefined);
    const seat = piece.seats.find((spot) => !taken.some((x) => Math.abs(x - spot.x) < 1)) || piece.seats[0];
    return { target: { x: seat.x, y: piece.walkY }, seat };
  }

  function goUse(walker, id, use, geo) {
    const { target, seat } = useSpot(walker, id, use, geo.lounge.pieces.get(id));
    walker.heading = id;
    walker.seatX = seat?.x ?? null;
    go(walker, "use", target, geo, { pose: use.pose, mood: use.mood || "", left: use.left, stay: use.stay, seat, use: id,
      then: use.then }).finally(() => {
      walker.heading = null;
      walker.seatX = null;
    });
  }

  function startUse(walker, geo) {
    const choices = freeUses(geo, walker);
    if (!choices.length) return false;
    const [id, use] = pick(choices);
    const partner = use.together ? idlePartner(walker) : null;
    goUse(walker, id, use, geo);
    if (partner) goUse(partner, id, use, geo);  // 옆 방석은 앞사람이 고른 자리(seatX)를 빼고 고른다
    return true;
  }

  // 다 쓴 뒤 이어서: 커피는 몇 걸음 비켜서 컵을 들고, 책은 그 자리에서 돌아서 읽는다
  function startThen(walker, geo) {
    const { pose, stay } = walker.then;
    walker.then = null;
    release(walker);
    if (pose !== "sipping") {
      setPose(walker, pose, "");
      walker.until = performance.now() + between(...stay);
      return;
    }
    const level = geo.lounge?.levels.find((row) => Math.abs(row.y - walker.y) < EPS);
    const x0 = level ? level.x0 : geo.floorX[0];
    const x1 = level ? level.x1 : geo.floorX[1];
    const x = Math.min(Math.max(walker.x + geo.rem * SIP_STEP_REM * (Math.random() < 0.5 ? -1 : 1), x0), x1);
    go(walker, "use", { x, y: walker.y }, geo, { pose, mood: "", stay });
  }

  // 쓰다듬기: 바닥에 쉬고 있는 동물 옆에 서서 그쪽을 본다. 동물은 그동안 가만히 있다
  function startPet(walker, geo) {
    const herd = pets();
    const animal = herd ? pick(herd.restingOnFloor()) : null;
    if (!animal) return false;
    const gap = geo.rem * PET_GAP_REM;
    const right = animal.x - gap < geo.floorX[0];
    const spot = { x: animal.x + (right ? gap : -gap), y: animal.y };
    const stay = between(...STAY_MS.pet);
    herd.hold(animal.key, stay + pathLength(walker, routeAll(walker, spot, geo)) / geo.rem / WALK_SPEED_REM * 1000);
    go(walker, "pet", spot, geo, { left: right, stay: [stay, stay] });
    return true;
  }

  function next(walker, geo) {
    if (walker.then) {
      startThen(walker, geo);
      return;
    }
    const kind = weightedChoice(CHOICES);
    if (kind === "chat" && startChat(walker, geo)) return;
    if (kind === "use" && startUse(walker, geo)) return;
    if (kind === "pet" && startPet(walker, geo)) return;
    const chosen = spotFor(["chat", "use", "pet"].includes(kind) ? "roam" : kind, geo, walker, walker);
    go(walker, chosen.kind, chosen.spot, geo);
  }

  function tick() {
    if (document.hidden || reduced() || !people.size) return;
    const now = performance.now();
    for (const walker of people.values()) {
      if (walker.pose === "cheer" && now >= walker.cheerUntil && !walker.busy) setPose(walker, "front");
    }
    let geo = null;
    forEachReady(people, { share: WALKERS_SHARE, retry: RETRY_MS }, (walker) => {
      geo ??= places();
      next(walker, geo);
    });
  }

  function add(member, geo, from = null) {
    const node = makePerson(member, "standing");
    node.append(el("span", { class: "think-bubble", "aria-hidden": "true", text: "?" }),
      el("span", { class: "talk-bubble", "aria-hidden": "true" }),
      el("span", { class: "cheer-bubble", "aria-hidden": "true", text: "만세!" }),
      el("span", { class: "pet-heart", "aria-hidden": "true", text: "♥" }),
      el("span", { class: "hand-prop prop-cup", "aria-hidden": "true" }, drawProp("cup")),
      el("span", { class: "hand-prop prop-can", "aria-hidden": "true" }, drawProp("can")));
    const walker = { member, node, pose: "standing", mood: "", kind: "think", x: 0, y: 0,
      goal: { x: -1e6, y: -1e6 }, busy: false, until: 0, gone: false, leaving: false, redraw: false, plan: 0,
      cheerUntil: 0, use: null, heading: null, then: null, exitTo: null };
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
    release(walker);
    removeWalker(people, walker);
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
      release(walker);
      walker.then = null;
      walker.exitTo = null;
      const chosen = spotFor(["think", "look"].includes(walker.kind) ? walker.kind : "roam", geo, walker);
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
    release(walker);
    const door = { x: geo.exit.x, y: geo.exit.y };
    const start = walker.exitTo;
    const path = [...(start ? [start] : []), ...routeAll(start || walker, door, geo)];
    const distance = pathLength(walker, path) + geo.rem * 3;
    const speed = Math.max(EXIT_SPEED_REM, distance / geo.rem / EXIT_MAX_S);
    if (!(await walk(walker, path, speed))) return;
    walker.node.classList.add("leaving");
    await walk(walker, [{ x: door.x - geo.rem * 3, y: door.y }], speed);
  }

  watchResize(layer, () => {
    if (people.size) resettle();
  });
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

  // 동물(pets.js)이 따라갈 사람: 지금 걷고 있거나 서 있는 쉬는 사람들의 가는 곳
  function positions() {
    return [...people.values()].filter((walker) => !walker.leaving && !walker.use)
      .map((walker) => ({ id: walker.member.id, x: walker.goal.x, y: walker.goal.y, busy: walker.busy }));
  }

  return { sync, walkOut, cheer, makeWay, positions, has: (memberId) => people.has(memberId) };
}
