// 매점에 함께 있기 (4차 F56): 지금 매점을 보고 있는 다른 사람들과 나('나')가 매점 앞에 함께 보인다.
// 3초마다 POST /api/hall/here {place: "shop", browsing} (presence-loop.js) — browsing 은 마지막 진열대 조작(탭·카드·
// 사기 창을 누르거나 키를 누름) 뒤 10초 안인지. 서버는 같은 장소(매점) 사람만 돌려준다.
// 가게 앞 양옆(좁은 화면이면 바닥 앞쪽)에 테이블 두 개, 의자는 둘씩. 사람마다 자리를 하나 고른다:
//   front    진열대를 보는 중이면 가게 앞에 뒷모습으로 서서 고개를 갸웃 (tilt)
//   seat     아니면 빈 의자에 옆으로 앉아 간식을 먹는다. 같은 테이블 두 의자가 다 찼으면 둘이 이야기 (말풍선 점)
//   standby  의자가 다 찼으면 테이블 옆에 서서 먹는다
// 한 번 고른 자리는 할 일(진열대 보기·쉬기)이 바뀔 때까지 그대로 두고, 바뀌면 새 자리로 걸어간다.
// 새로 온 사람은 계단을 내려와 들어오고, 목록에서 빠진 사람은 계단을 올라가며 사라진다. 처음 받은 사람들은 이미 자리에 있다.
// 나도 같은 규칙으로 움직인다(누른 곳으로 걸어가기는 매점에 없다). 계단을 누르면 shop.js 가 나를 계단으로 데려간다.
// 동물은 주인을 따라와 옆에 앉는다(pet-follow.js). 움직임 줄이기면 걷지 않고 자리에 바로 놓이고 멈춘 모습이다.
// 두 사람 화면에서 같은 사람이 다른 의자에 보일 수 있다(자리는 화면마다 정한다, 복도와 같은 방식).

import { byId, el } from "./api.js";
import { drawCharacter } from "./character.js";
import { personNode, sameLook, wireTouch } from "./hall-people.js";
import { createPetFollow } from "./pet-follow.js";
import { createPresenceLoop } from "./presence-loop.js";
import { drawShopChair, drawShopTable } from "./shop-art.js";
import { clamp, pathLength, placeAt, remPx, WALK_POSES, walkPath, watchResize } from "./walk.js";

export const BROWSE_WINDOW_MS = 10000;
const TICK_MS = 1000;
const ME = "me";
const WALK_SPEED_REM = 3.6;
const MAX_WALK_S = 3;
const STAIRS_SPEED_REM = 4.5;
const APPEAR_MS = 50;          // 숨은 모습이 한 번 그려진 뒤에 나타나기 시작한다
const COUNTS = { front: 5, seat: 4, standby: 4 };
const FRONT_SHARES = [0, -0.2, 0.2, -0.38, 0.38];  // 가게 앞 서는 자리: 가게 가운데에서 가게 폭의 이 비율만큼
const FRONT_DEPTH_REM = 0.2;
const OVERFLOW_STEP_REM = 0.7;  // 자리가 모자라면 이만큼씩 앞(아래)으로 한 줄 더
const TABLE_SPAN_REM = 8;      // 테이블 하나와 양쪽에 앉은 두 사람이 차지하는 폭
const DECOR_ROOM_REM = 8;      // 가게 오른쪽은 시즌 트리·눈사람 자리(F45)로 비워 둔다
const TABLE_DEPTH_REM = 0.9;   // 양옆 테이블은 가게 앞 서는 줄보다 이만큼 앞(아래)
const FLOOR_EDGE_REM = 0.25;   // 바닥 앞쪽 테이블은 매점 아래 끝에서 이만큼 위
const TABLE_SHARES = [0.3, 0.72];  // 양옆이 좁으면 계단 오른쪽 바닥의 이 비율 자리
const SEAT_GAP_REM = 1.9;      // 테이블 가운데에서 의자에 앉은 사람 발밑까지
const CHAIR_SHIFT_REM = 0.55;  // 의자는 앉은 사람보다 조금 등 쪽
const STANDBY_GAP_REM = 4.3;
const STANDBY_BACK_REM = 0.5;
const EDGE_REM = 1;
const POSE_LABELS = {
  tilt: (member) => `${member.name}, 매점 진열대를 보는 중`,
  "eating-side": (member) => `${member.name}, 매점에서 간식 먹는 중`,
  "sitting-side": (member) => `${member.name}, 매점에서 이야기하는 중`,
  eating: (member) => `${member.name}, 매점에서 서서 먹는 중`,
};
const labelOf = (pose, member) => (POSE_LABELS[pose] || ((who) => `${who.name}, 매점을 걷는 중`))(member);

// --- 순수 규칙 (Block 시험이 글자로, node 로 맞춰 본다) -----------------------------------------------
// people: [{id, browsing}] (나 먼저, 그다음 들어온 순서), previous: id → {kind, index}.
// 하는 일이 같으면 예전 자리를 그대로 두고, 아니면 빈자리 중 앞 번호로. 의자가 없으면 standby
export function assignSpots(people, previous, counts = COUNTS) {
  const result = new Map();
  const taken = { front: new Set(), seat: new Set(), standby: new Set() };
  const take = (id, kind, index) => {
    taken[kind].add(index);
    result.set(id, { kind, index });
  };
  const free = (kind) => {
    let index = 0;
    while (taken[kind].has(index)) index += 1;
    return index;
  };
  for (const person of people) {
    const before = previous.get(person.id);
    const same = before && (person.browsing ? before.kind === "front" : before.kind === "seat");
    if (same && !taken[before.kind].has(before.index)) take(person.id, before.kind, before.index);
  }
  for (const person of people) {
    if (result.has(person.id)) continue;
    const before = previous.get(person.id);
    let kind = person.browsing ? "front" : "seat";
    if (kind === "seat" && free("seat") >= counts.seat) kind = "standby";
    const keep = kind === "standby" && before?.kind === "standby" && !taken.standby.has(before.index);
    take(person.id, kind, keep ? before.index : free(kind));
  }
  return result;
}

// 같은 테이블 두 의자(0·1, 2·3)가 다 찼으면 둘은 이야기한다
export function chattingIds(spots) {
  const seated = new Map([...spots].filter(([, spot]) => spot.kind === "seat").map(([id, spot]) => [spot.index, id]));
  return new Set([...seated].filter(([index]) => seated.has(index ^ 1)).map(([, id]) => id));
}

// 테이블 두 개의 가운데 x: 가게 양옆에 자리가 있으면 한쪽에 하나씩(오른쪽은 시즌 장식 자리 다음),
// 한쪽만 넉넉하면 그쪽에 둘, 둘 다 좁으면(좁은 화면) 바닥 앞쪽에 (front: true)
export function tablePlan({ width, stairsRight, frontLeft, frontRight, rem }) {
  const span = rem * TABLE_SPAN_REM;
  const left = frontLeft - stairsRight;
  const right = width - frontRight - rem * DECOR_ROOM_REM;
  if (left >= span && right >= span) return { xs: [stairsRight + left / 2, width - right / 2], front: false };
  if (left >= span * 2) return { xs: [stairsRight + left / 4, stairsRight + (left * 3) / 4], front: false };
  if (right >= span * 2) return { xs: [width - (right * 3) / 4, width - right / 4], front: false };
  return { xs: TABLE_SHARES.map((share) => stairsRight + (width - stairsRight) * share), front: true };
}

// --- 매점 장면 ------------------------------------------------------------------------------------
// me: shop.js 의 내 캐릭터 {character, node, x, y, pose} (계단 오르내리기는 shop.js 가 맡는다)
// scene: shop.js 의 자리 재기 { stairsTop(), stairsFoot(), floorY() } (매점 기준 px)
// pets: 내 동물 [{item_id, variant}] (shop.js 가 받은 /api/me 의 pets)
export function startShopPeople(me, scene, pets = []) {
  const layer = byId("shop-people");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const reduced = () => reducedMotion.matches;
  const crowd = new Map();   // id → 사람 (나 포함)
  const departing = new Set();  // 계단으로 나가는 중인 사람 (동물이 끝까지 따라간다)
  const furniture = [];
  const follow = createPetFollow({ layer, reduced });
  let spots = new Map();
  let geo = null;
  let lastShelfAt = performance.now();  // 막 도착해 진열대를 본 참이다
  let myPets = pets;
  let started = false;
  let leaving = false;

  const isBrowsing = () => performance.now() - lastShelfAt < BROWSE_WINDOW_MS;

  function local(rect) {
    const base = layer.getBoundingClientRect();
    return { left: rect.left - base.left, right: rect.right - base.left, width: rect.width };
  }

  function measure() {
    const rem = remPx();
    const width = layer.clientWidth;
    const front = local(byId("shop-front").getBoundingClientRect());
    const floorY = scene.floorY();
    const bottom = layer.clientHeight - rem * FLOOR_EDGE_REM;
    const plan = tablePlan({ width, stairsRight: scene.stairsFoot().x, frontLeft: front.left,
      frontRight: front.right, rem });
    const tableY = plan.front ? bottom : Math.min(floorY + rem * TABLE_DEPTH_REM, bottom);
    return { rem, width, front, floorY, tables: plan.xs.map((x) => ({ x, y: tableY })) };
  }

  function spotAt(spot) {
    const { rem, width, front, floorY, tables } = geo;
    const row = Math.floor(spot.index / (spot.kind === "front" ? COUNTS.front : COUNTS.seat));
    const side = spot.index % 2 ? 1 : -1;
    let point;
    if (spot.kind === "front") {
      const share = FRONT_SHARES[spot.index % COUNTS.front];
      point = { x: front.left + front.width * (0.5 + share), y: floorY + rem * (FRONT_DEPTH_REM + row * OVERFLOW_STEP_REM) };
    } else {
      const table = tables[Math.floor(spot.index / 2) % tables.length];
      const gap = spot.kind === "seat" ? SEAT_GAP_REM : STANDBY_GAP_REM;
      const back = spot.kind === "seat" ? 0 : STANDBY_BACK_REM + row * OVERFLOW_STEP_REM;
      point = { x: table.x + side * rem * gap, y: table.y - rem * back };
    }
    return { x: clamp(point.x, rem * EDGE_REM, width - rem * EDGE_REM), y: point.y };
  }

  // 테이블과 의자: 앉은 사람(발밑 y)보다 의자는 뒤, 테이블은 앞에 그려지게 쌓는 순서를 한 칸씩 어긋낸다
  function placePiece(node, x, y, z) {
    placeAt(node, x, y);
    node.style.setProperty("--z", String(Math.round(y) + z));
  }

  function drawFurniture() {
    furniture.splice(0).forEach((node) => node.remove());
    for (const table of geo.tables) {
      for (const side of [-1, 1]) {
        const chair = el("div", { class: `shop-chair shop-piece${side > 0 ? " face-left" : ""}`, "aria-hidden": "true" },
          drawShopChair());
        layer.append(chair);
        placePiece(chair, table.x + side * geo.rem * (SEAT_GAP_REM + CHAIR_SHIFT_REM), table.y, -1);
        furniture.push(chair);
      }
      const node = el("div", { class: "shop-table shop-piece", "aria-hidden": "true" }, drawShopTable());
      layer.append(node);
      placePiece(node, table.x, table.y, 1);
      furniture.push(node);
    }
  }

  // --- 사람 그리기 ---------------------------------------------------------------------------------
  function setPose(walker, pose, { left = false, talking = false, second = false, seated = false } = {}) {
    const node = walker.node;
    node.classList.toggle("face-left", left);
    node.classList.toggle("talking", talking);
    node.classList.toggle("talk-1", talking && second);
    node.classList.toggle("seated", seated);
    if (walker.pose === pose && !walker.redraw) return;
    const label = walker.member.id === ME ? "" : labelOf(pose, walker.member);
    const svg = drawCharacter(walker.member.character, pose, label);
    const old = node.querySelector(":scope > svg.char");
    if (old) old.replaceWith(svg);
    else node.prepend(svg);
    walker.pose = pose;
    walker.redraw = false;
  }

  // 자리에 닿았을 때의 모습
  function showSpot(walker, chatting) {
    const { kind, index } = walker.spot;
    if (kind === "front") setPose(walker, "tilt");
    else if (kind === "standby") setPose(walker, "eating");
    else {
      const talking = chatting.has(walker.member.id);
      setPose(walker, talking ? "sitting-side" : "eating-side",
        { left: index % 2 === 1, talking, second: index % 2 === 1, seated: true });
    }
  }

  function put(walker, point) {
    walker.x = point.x;
    walker.y = point.y;
    placeAt(walker.node, point.x, point.y);
  }

  function turnFor(walker, onStairs = false) {
    return (facing) => {
      if (onStairs) setPose(walker, WALK_POSES.side, { left: facing.left });
      else setPose(walker, WALK_POSES[facing.view], { left: facing.left });
    };
  }

  function speedTo(walker, points, base) {
    return Math.max(base, pathLength(walker, points) / geo.rem / MAX_WALK_S);
  }

  // 새 자리로 걸어간다 (움직임 줄이기면 바로). 다 왔으면 자리 모습
  async function goToSpot(walker, path = []) {
    walker.settled = false;
    const target = spotAt(walker.spot);
    if (reduced() || !started) {
      walker.plan += 1;
      put(walker, target);
    } else {
      const points = [...path, target];
      if (!(await walkPath(walker, points, speedTo(walker, points, WALK_SPEED_REM), turnFor(walker)))) return;
    }
    walker.settled = true;
    showSpot(walker, chattingIds(spots));
  }

  // 계단 맨 위에서 나타나 계단을 내려온 뒤 자리로
  async function comeDown(walker) {
    walker.settled = false;
    put(walker, scene.stairsTop());
    walker.node.classList.add("stairs-out");
    setPose(walker, WALK_POSES.side);
    await new Promise((resolve) => {
      setTimeout(resolve, APPEAR_MS);
    });
    walker.node.classList.remove("stairs-out");
    const foot = scene.stairsFoot();
    if (!(await walkPath(walker, [foot], STAIRS_SPEED_REM, turnFor(walker, true)))) return;
    goToSpot(walker);
  }

  // 목록에서 빠진 사람: 계단 발치까지 걸어가 계단을 올라가며 사라진다
  async function goUpstairs(walker) {
    walker.leaving = true;
    walker.node.classList.remove("talking", "talk-1", "seated", "show-name");
    crowd.delete(walker.member.id);
    departing.add(walker);
    if (!reduced()) {
      const foot = scene.stairsFoot();
      if (await walkPath(walker, [foot], speedTo(walker, [foot], WALK_SPEED_REM), turnFor(walker))) {
        walker.node.classList.add("stairs-out");
        await walkPath(walker, [scene.stairsTop()], STAIRS_SPEED_REM, turnFor(walker, true));
      }
    }
    walker.gone = true;
    walker.node.remove();
    departing.delete(walker);
  }

  function newWalker(member, node) {
    return { member, node, x: 0, y: 0, plan: 0, gone: false, leaving: false, settled: false, spot: null,
      pose: "", redraw: false };
  }

  // --- 자리 고르기 ---------------------------------------------------------------------------------
  function people() {
    return [...crowd.values()].map((walker) => ({ id: walker.member.id,
      browsing: walker.member.id === ME ? isBrowsing() : Boolean(walker.member.browsing) }));
  }

  // 하는 일이 바뀐 사람은 새 자리로 걷고, 앉아 있는 사람은 이야기 상대가 생기거나 떠나면 모습을 바꾼다
  function arrange(entering = new Set()) {
    if (leaving) return;
    const before = spots;
    spots = assignSpots(people(), before);
    const chatting = chattingIds(spots);
    for (const walker of crowd.values()) {
      const spot = spots.get(walker.member.id);
      const old = before.get(walker.member.id);
      walker.spot = spot;
      if (entering.has(walker.member.id)) continue;
      if (!old || old.kind !== spot.kind || old.index !== spot.index) goToSpot(walker);
      else if (walker.settled) showSpot(walker, chatting);
    }
  }

  function syncPets() {
    follow.sync([...crowd.values(), ...departing].map((walker) => ({ key: walker.member.id, node: walker.node,
      pets: walker.member.id === ME ? myPets : walker.member.pets || [] })));
  }

  // 서버가 준 '지금 매점에 있는 다른 사람들'(들어온 순서)
  function sync(list) {
    const ids = new Set(list.map((person) => person.id));
    for (const walker of [...crowd.values()]) {
      if (walker.member.id !== ME && !ids.has(walker.member.id)) goUpstairs(walker);
    }
    const entering = new Set();
    for (const person of list) {
      const walker = crowd.get(person.id);
      if (walker) {
        if (!sameLook(walker.member, person)) walker.redraw = true;
        walker.member = person;
        continue;
      }
      const node = personNode(person, labelOf("front", person), "shop-person");
      layer.append(node);
      crowd.set(person.id, newWalker(person, node));
      if (started && !reduced()) entering.add(person.id);
    }
    arrange(entering);
    for (const id of entering) comeDown(crowd.get(id));
    syncPets();
    started = true;
  }

  // 진열대(탭·카드·사기 창)를 만지면 지금부터 10초 동안 '보는 중'
  function markBrowsing() {
    const was = isBrowsing();
    lastShelfAt = performance.now();
    if (!was) arrange();
  }

  function resettle() {
    geo = measure();
    drawFurniture();
    for (const walker of crowd.values()) {
      walker.plan += 1;
      walker.node.getAnimations().forEach((animation) => animation.cancel());
      if (walker.spot) {
        put(walker, spotAt(walker.spot));
        walker.settled = true;
      }
    }
    const chatting = chattingIds(spots);
    for (const walker of crowd.values()) if (walker.spot) showSpot(walker, chatting);
  }

  // 계단을 누르면 shop.js 가 나를 계단으로 데려간다: 자리 고르기를 멈추고 앉은 모습을 푼다
  function onLeave(event) {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    leaving = true;
    presence.stop();
    const mine = crowd.get(ME);
    mine.plan += 1;
    mine.node.classList.remove("talking", "talk-1", "seated");
  }

  const presence = createPresenceLoop({ body: () => ({ place: "shop", browsing: isBrowsing() }), onPeople: sync });

  // 나: shop.js 가 계단을 내려와 가게 앞에 세워 둔 캐릭터를 이어받는다
  const mine = Object.assign(me, newWalker({ id: ME, name: "나", character: me.character }, me.node),
    { x: me.x, y: me.y, pose: me.pose });
  me.node.append(el("span", { class: "talk-bubble", "aria-hidden": "true" }));
  crowd.set(ME, mine);
  geo = measure();
  drawFurniture();
  arrange();
  wireTouch(layer);
  for (const panel of [byId("shop-shelf"), byId("buy-dialog")]) {
    panel.addEventListener("pointerdown", markBrowsing);
    panel.addEventListener("keydown", markBrowsing);
  }
  byId("to-hall").addEventListener("click", onLeave, true);
  watchResize(layer, resettle);
  setInterval(() => {
    if (!document.hidden) arrange();
  }, TICK_MS);
  presence.start();
  syncPets();
  // 매점에서 동물을 사면 바로 따라오게
  function setPets(list) {
    myPets = list;
    syncPets();
  }
  return { markBrowsing, setPets };
}
