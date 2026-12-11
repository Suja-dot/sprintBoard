// 복도에 함께 있기(F25): 지금 복도를 보고 있는 다른 사용자들의 캐릭터가 내 복도에도 보인다.
// 서버는 '누가 지금 복도에 있는지'만 알려 주고(lobby.js 가 3초마다 /api/hall/here), 걷는 자리·이야기 상대는
// 이 화면이 따로 정한다 (교실 안 돌아다니기 wander.js 와 같은 방식). 그래서 두 사람 화면에서 같은 사람이 다른 자리에 보일 수 있다.
// 복도가 여러 쪽(페이지)이면 사람을 쪽마다 번갈아 나눠 한 쪽에 최대 12명까지 보인다 (넘으면 늦게 들어온 사람부터 뺀다).
// 각자 복도 바닥 띠(문 앞, '나'의 걷는 줄과 같은 높이) 안에서 무작위로 몇 초~십몇 초씩 한 가지를 한다:
//   idle  앞을 보고 서 있다 (반쯤은 두리번거린다)
//   walk  좌우로 몇 걸음, 가끔은 한쪽 끝까지 걸어가 선다
//   chat  한가한 둘이 서로에게 걸어가 옆모습으로 마주 보고 말풍선 점을 번갈아 띄운다 (교실의 chat 모양·CSS 를 같이 쓴다)
// 새로 온 사람은 가까운 복도 끝(첫 쪽 왼쪽은 매점 계단)에서 걸어 들어오고, 목록에서 빠진 사람은 가까운 끝으로 걸어 나가 사라진다.
// 한꺼번에 걷는 사람은 1/3 정도로 줄인다. 움직임 줄이기 설정이면 걷지 않고 자리에 서 있기만 한다.
// 캐릭터는 문·계단·화살표·단추를 가리지 않는다: 누르면(마우스·터치) 바로 아래의 문·단추를 대신 누르고,
// 아래에 누를 것이 없을 때만 이름 보기(올리기·초점·터치, F23 과 같은 말풍선)에 쓴다. 내 캐릭터('나')는 lobby.js 가 따로 움직인다.
// 걷기·무작위 고르기·한꺼번에 걷는 사람 줄이기는 교실(wander.js)과 같은 walk.js 공용 도우미를 쓴다.
// 4차(F54): 사람마다 그 사람의 애완동물(HallPerson.pets)이 따라다닌다(pet-follow.js, 한 쪽 8마리, 내 동물 먼저).
// 매점(shop-people.js)도 사람 노드·터치 처리를 여기 것으로 쓴다.

import { el } from "./api.js";
import { drawCharacter, nameBubble } from "./character.js";
import { between, clamp, forEachReady, pathLength, placeAt, removeWalker, WALK_POSES, walkPath, weightedChoice }
  from "./walk.js";

const TICK_MS = 800;
const MAX_PER_PAGE = 12;
const STAY_MS = { idle: [4000, 11000], walk: [2500, 7000], chat: [9000, 16000] };
const CHOICES = [["idle", 4], ["walk", 4], ["chat", 3]];
const FIRST_WAIT_MS = [1500, 7000];   // 처음 보일 때는 조금씩 엇갈려 움직이기 시작한다
const RETRY_MS = [1500, 4000];        // 걷는 사람이 많으면 이만큼 기다렸다 다시
const WALKERS_SHARE = 1 / 3;          // 한꺼번에 걷는 사람은 이 정도까지
const MIN_CHAT_MS = 5000;             // 늦게 도착해도 이만큼은 이야기한다
const WALK_SPEED_REM = 2.6;
const COME_GO_SPEED_REM = 3.6;        // 들어오고 나갈 때는 조금 빠른 걸음
const MAX_WALK_S = 8;                 // 아무리 멀어도 이 안에 닿게 걸음을 재촉한다
const STROLL_REM = [3, 9];            // 좌우로 몇 걸음
const END_CHANCE = 0.35;              // 이만큼은 한쪽 끝까지 걸어간다
const END_JITTER_REM = 2;
const LOOK_CHANCE = 0.5;              // 서 있을 때 두리번거리는 비율
const CHAT_GAP_REM = 1.6;             // 마주 볼 때 둘 사이 가운데에서 각자 떨어진 거리 (복도 캐릭터는 교실보다 작다)
const SPACE_REM = 3;                  // 서로 이만큼은 떨어져 선다
const SPOT_TRIES = 8;
const POSE_LABELS = {
  front: (member) => `${member.name}, 복도에 서 있는 중`,
  "standing-side": (member) => `${member.name}, 복도에서 이야기하는 중`,
  walking: (member) => `${member.name}, 복도를 걷는 중`,
  "walking-side": (member) => `${member.name}, 복도를 걷는 중`,
  "walking-back": (member) => `${member.name}, 복도를 걷는 중`,
};

// 이름·모습이 바뀌었는지 (바뀌면 다시 그린다). 매점(shop-people.js)도 함께 쓴다
export function sameLook(a, b) {
  return a.name === b.name && JSON.stringify(a.character) === JSON.stringify(b.character);
}

// 캐릭터 바로 아래(그 자리)의 문·계단·화살표·단추
function controlBelow(x, y) {
  const below = document.elementsFromPoint(x, y).find((node) => !node.closest(".hall-person"));
  return below?.closest("a, button") ?? null;
}

// 마우스로 캐릭터를 누르면 그 아래의 문·단추를 대신 누른다. 터치는 wireTouch 가 맡는다
let lastPointer = "mouse";

function passClick(event) {
  if (lastPointer === "touch") return;
  controlBelow(event.clientX, event.clientY)?.click();
}

// 터치로 캐릭터를 누르면: 아래에 문·단추가 있으면 그것을 누르고(좁은 화면에서 사람이 문을 막지 않게),
// 없으면 이름을 켜고 끈다. 다른 곳을 누르면 켜 둔 이름은 숨긴다
export function wireTouch(layer) {
  document.addEventListener("pointerdown", (event) => {
    lastPointer = event.pointerType;
  }, true);
  document.addEventListener("pointerup", (event) => {
    const holder = event.target.closest?.(".hall-person") ?? null;
    layer.querySelectorAll(".show-name").forEach((node) => {
      if (node !== holder) node.classList.remove("show-name");
    });
    if (!holder || event.pointerType !== "touch") return;
    const control = controlBelow(event.clientX, event.clientY);
    if (control) control.click();
    else holder.classList.toggle("show-name");
  });
}

// 다른 사람 한 명의 노드: 캐릭터·이름 말풍선(F23)·이야기 말풍선. 누르면 아래의 문·단추를 대신 누른다
export function personNode(member, label, className = "") {
  const node = el("div", { class: `person hall-person ${className}`.trim(), tabindex: "0",
    dataset: { memberId: member.id } },
  drawCharacter(member.character, "front", label), nameBubble(member),
  el("span", { class: "talk-bubble", "aria-hidden": "true" }));
  node.addEventListener("click", passClick);
  return node;
}

// geometry(): 지금 복도에서 잰 자리(layer 기준 px).
//   { rem, x0, x1: 서는 바닥의 왼쪽·오른쪽 끝, y0, y1: 바닥 띠의 위·아래(발밑),
//     ways: { left: [...], right: [...] } 복도 밖에서 바닥까지 들어오는 길 (첫 점은 화면 밖, 끝 점은 바닥) }
// reduced(): 움직임 줄이기 설정인지
// follow: pet-follow.js (동물 따라다니기), mine(): 내 캐릭터 {key, node, pets} (내 동물이 먼저 자리를 받는다)
export function createHallPeople({ layer, geometry, reduced, follow = null, mine = () => null }) {
  const people = new Map();     // 지금 쪽에 보이는 사람: id → walker
  const pageOfPerson = new Map();  // id → 몇째 쪽 복도에 있는지 (한 번 정하면 쪽 수가 바뀔 때까지 그대로)
  let roster = [];
  let page = 0;
  let pages = 1;
  let started = false;

  function setPose(walker, pose, { left = false, mood = "" } = {}) {
    walker.node.classList.toggle("face-left", left);
    walker.node.classList.toggle("looking", mood === "look");
    walker.node.classList.toggle("talking", mood === "chat");
    if (walker.pose === pose && !walker.redraw) return;
    walker.node.querySelector(":scope > svg.char")
      .replaceWith(drawCharacter(walker.member.character, pose, POSE_LABELS[pose](walker.member)));
    walker.pose = pose;
    walker.redraw = false;
  }

  function put(walker, spot) {
    walker.x = spot.x;
    walker.y = spot.y;
    walker.goal = { x: spot.x, y: spot.y };
    placeAt(walker.node, spot.x, spot.y);
  }

  function walk(walker, points, speed) {
    return walkPath(walker, points, speed, (facing) => setPose(walker, WALK_POSES[facing.view], { left: facing.left }));
  }

  function pathSpeed(walker, points, geo, base) {
    return Math.max(base, pathLength(walker, points) / geo.rem / MAX_WALK_S);
  }

  // 다른 사람이 서 있거나 가고 있는 자리와 겹치지 않게 몇 군데 뽑아 보고 가장 넉넉한 곳으로
  function roomySpot(geo, selves, pickX = () => between(geo.x0, geo.x1)) {
    const others = [...people.values()].filter((other) => !selves.includes(other) && !other.leaving);
    const gapOf = (spot) => Math.min(Infinity,
      ...others.map((other) => Math.hypot(other.goal.x - spot.x, (other.goal.y - spot.y) * 2)));
    let best = null;
    for (let tries = 0; tries < SPOT_TRIES; tries += 1) {
      const spot = { x: clamp(pickX(), geo.x0, geo.x1), y: between(geo.y0, geo.y1) };
      const gap = gapOf(spot);
      if (gap >= geo.rem * SPACE_REM) return spot;
      if (!best || gap > best.gap) best = { ...spot, gap };
    }
    return { x: best.x, y: best.y };
  }

  function stand(walker, stayKey) {
    walker.busy = false;
    walker.kind = "idle";
    setPose(walker, "front", { mood: !reduced() && Math.random() < LOOK_CHANCE ? "look" : "" });
    walker.until = performance.now() + between(...STAY_MS[stayKey]);
  }

  async function go(walker, kind, target, geo) {
    walker.busy = true;
    walker.kind = kind;
    walker.goal = { x: target.x, y: target.y };
    if (await walk(walker, [target], pathSpeed(walker, [target], geo, WALK_SPEED_REM))) stand(walker, kind);
  }

  // 좌우로 몇 걸음, 가끔은 한쪽 끝까지
  function strollX(walker, geo) {
    if (Math.random() < END_CHANCE) {
      const end = Math.random() < 0.5 ? geo.x0 : geo.x1;
      return end + (end === geo.x0 ? 1 : -1) * between(0, geo.rem * END_JITTER_REM);
    }
    const side = Math.random() < 0.5 ? -1 : 1;
    return walker.x + side * between(...STROLL_REM) * geo.rem;
  }

  // 마주 보고 이야기하기: left 는 왼쪽을 보고 서는 사람(오른쪽 자리), second 는 말풍선이 반 박자 늦다
  async function goChat(walker, spot, chat, geo) {
    walker.busy = true;
    walker.kind = "chat";
    walker.goal = { x: spot.x, y: spot.y };
    if (!(await walk(walker, [spot], pathSpeed(walker, [spot], geo, WALK_SPEED_REM)))) return;
    walker.busy = false;
    setPose(walker, "standing-side", { left: chat.left, mood: "chat" });
    walker.node.classList.toggle("talk-1", chat.second);
    walker.until = Math.max(chat.until, performance.now() + MIN_CHAT_MS);
  }

  // 한가한(걷지도 이야기하지도 않는) 사람 하나를 불러 둘 사이 가운데쯤에서 만난다
  function startChat(walker, geo) {
    const partner = [...people.values()].find((other) => other !== walker && !other.busy && !other.leaving
      && other.kind !== "chat");
    if (!partner) return false;
    const gap = geo.rem * CHAT_GAP_REM;
    const middle = roomySpot(geo, [walker, partner], () => (walker.x + partner.x) / 2);
    const x = clamp(middle.x, geo.x0 + gap, geo.x1 - gap);
    const [first, second] = walker.x <= partner.x ? [walker, partner] : [partner, walker];
    const until = performance.now() + between(...STAY_MS.chat);
    goChat(first, { x: x - gap, y: middle.y }, { left: false, second: false, until }, geo);
    goChat(second, { x: x + gap, y: middle.y }, { left: true, second: true, until }, geo);
    return true;
  }

  // walking: 지금 걷는 사람 수. 이야기는 둘이 함께 걸으므로 아무도 안 걷거나 두 자리가 남을 때만 (1/3 을 크게 넘지 않게)
  function next(walker, geo, walking, limit) {
    walker.node.classList.remove("talk-1");
    const kind = weightedChoice(CHOICES);
    const chatFits = walking === 0 || limit - walking >= 2;
    if (kind === "chat" && chatFits && startChat(walker, geo)) return;
    if (kind === "idle") {
      stand(walker, "idle");
      return;
    }
    go(walker, "walk", roomySpot(geo, [walker], () => strollX(walker, geo)), geo);
  }

  function tick() {
    if (document.hidden || reduced() || !people.size) return;
    let geo = null;
    forEachReady(people, { share: WALKERS_SHARE, retry: RETRY_MS }, (walker, walking, limit) => {
      geo ??= geometry();
      next(walker, geo, walking, limit);
    });
  }

  function nearestWay(x, geo) {
    return x - geo.x0 <= geo.x1 - x ? geo.ways.left : geo.ways.right;
  }

  function makeNode(member) {
    return personNode(member, POSE_LABELS.front(member));
  }

  // 새로 보이는 사람. comeIn 이면 가까운 복도 끝(또는 계단)에서 걸어 들어온다
  async function add(member, geo, comeIn) {
    const walker = { member, node: makeNode(member), pose: "front", kind: "idle", x: 0, y: 0, goal: { x: -1e6, y: -1e6 },
      busy: false, until: 0, plan: 0, gone: false, leaving: false, redraw: false };
    people.set(member.id, walker);
    layer.append(walker.node);
    const spot = roomySpot(geo, [walker]);
    if (!comeIn || reduced()) {
      put(walker, spot);
      walker.until = performance.now() + between(...FIRST_WAIT_MS);
      return;
    }
    const way = nearestWay(spot.x, geo);
    put(walker, way[0]);
    walker.busy = true;
    walker.goal = spot;
    const path = [...way.slice(1), spot];
    if (await walk(walker, path, pathSpeed(walker, path, geo, COME_GO_SPEED_REM))) stand(walker, "walk");
  }

  function remove(walker) {
    removeWalker(people, walker);
  }

  // 목록에서 빠진 사람: 가까운 복도 끝(또는 계단)으로 걸어 나가 사라진다 (복도 밖은 잘려 안 보인다)
  async function walkAway(walker, geo) {
    walker.leaving = true;
    walker.node.classList.remove("talk-1", "talking", "looking", "show-name");
    walker.node.classList.add("leaving");
    const path = [...nearestWay(walker.x, geo)].reverse();
    await walk(walker, path, pathSpeed(walker, path, geo, COME_GO_SPEED_REM));
    if (!walker.gone) remove(walker);
  }

  // 쪽마다 번갈아 나눈다: 새 사람은 지금 사람이 가장 적은 쪽으로 (한 번 정한 쪽은 쪽 수가 바뀔 때까지 그대로)
  function assignPages() {
    const ids = new Set(roster.map((person) => person.id));
    for (const id of [...pageOfPerson.keys()]) if (!ids.has(id)) pageOfPerson.delete(id);
    const counts = Array.from({ length: pages }, () => 0);
    for (const at of pageOfPerson.values()) counts[at] += 1;
    for (const person of roster) {
      if (pageOfPerson.has(person.id)) continue;
      const at = counts.indexOf(Math.min(...counts));
      pageOfPerson.set(person.id, at);
      counts[at] += 1;
    }
  }

  function update(walker, member) {
    walker.member.pets = member.pets;  // 동물은 모습과 따로 맞춘다 (syncPets)
    if (sameLook(walker.member, member)) return;
    walker.member = member;
    walker.redraw = true;
    walker.node.querySelector(":scope > .name-bubble").replaceWith(nameBubble(member));
    setPose(walker, walker.pose, { left: walker.node.classList.contains("face-left"),
      mood: walker.node.classList.contains("talking") ? "chat" : "" });
  }

  // 지금 쪽에 보일 사람으로 맞춘다. animate 면 새 사람은 걸어 들어오고 빠진 사람은 걸어 나간다
  function refresh(animate) {
    // 들어온 순서 그대로라 넘치면 늦게 들어온 사람부터 빠진다
    const wanted = roster.filter((person) => pageOfPerson.get(person.id) === page).slice(0, MAX_PER_PAGE);
    const ids = new Set(wanted.map((person) => person.id));
    const geo = geometry();
    const moving = animate && !reduced();
    for (const walker of [...people.values()]) {
      const keep = ids.has(walker.member.id);
      if (walker.leaving) {
        // 나가던 사람이 돌아왔으면 지우고 다시 걸어 들어온다. 아니면 마저 걸어 나간다
        if (keep || !moving) remove(walker);
      } else if (!keep) {
        if (moving) walkAway(walker, geo);
        else remove(walker);
      }
    }
    for (const member of wanted) {
      const walker = people.get(member.id);
      if (walker) update(walker, member);
      else add(member, geo, animate);
    }
    syncPets();
  }

  // 화면의 동물을 지금 보이는 사람들(나 먼저, 걸어 나가는 사람도 사라질 때까지)에 맞춘다
  function syncPets() {
    if (!follow) return;
    follow.sync([mine(), ...[...people.values()].map((walker) => ({ key: walker.member.id, node: walker.node,
      pets: walker.member.pets || [] }))]);
  }

  // 서버가 준 '지금 복도에 있는 사람들'(들어온 순서). 처음 받을 때는 걸어오지 않고 이미 서 있다
  function sync(list) {
    roster = list;
    assignPages();
    refresh(started);
    started = true;
  }

  // 옆 복도로 넘어가거나 쪽 수가 바뀌면 그 쪽 사람들로 곧장 바꾼다 (이미 그 복도에 있던 사람들이다)
  function show(newPage, newPages) {
    if (newPages !== pages) pageOfPerson.clear();
    page = newPage;
    pages = newPages;
    assignPages();
    refresh(false);
  }

  // 화면 폭이 바뀌면 자리 기준이 달라지므로 각자 새 자리로 곧장 옮긴다 (이야기하던 둘은 흩어진다)
  function resettle() {
    const geo = geometry();
    for (const walker of [...people.values()]) {
      if (walker.leaving) {
        remove(walker);
        continue;
      }
      walker.plan += 1;
      walker.node.getAnimations().forEach((animation) => animation.cancel());
      walker.node.classList.remove("talk-1");
      walker.goal = { x: -1e6, y: -1e6 };
      put(walker, roomySpot(geo, [walker]));
      stand(walker, "idle");
    }
  }

  wireTouch(layer);
  setInterval(tick, TICK_MS);
  return { sync, show, resettle, syncPets };
}
