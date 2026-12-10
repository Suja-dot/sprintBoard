// 로비(복도): 학교 복도처럼 교실 문이 늘어서 있고, 문 위 벽에 붙은 반 표지판에 프로젝트 이름이 적혀 있다.
// 문은 실제 교실 미닫이 문처럼 두 짝이고, 열 때는 오른쪽 문짝이 왼쪽 문짝 앞으로 밀려 반쪽만 열린다.
// 복도에는 내가 참여한 교실 문만 있다(관리자는 모든 교실, 참여한 교실이 먼저). 남의 교실은 이름도 보이지 않는다.
// 복도에는 내 캐릭터가 서 있다. 교실 문을 누르면 내 캐릭터가 그 문 앞까지 걸어가서 문을 드르륵 열고 열린 반쪽으로 들어간다.
// 실제 학교 복도처럼 문과 문 사이에는 교실 창문이 있다. 창문마다 커튼이 쳐져 있거나, 화분이 놓여 있거나,
//   블라인드가 내려와 있거나, 그림이 붙어 있는 식으로 교실마다 다르다 (교실 번호로 정해져 늘 같다).
// 복도는 한 줄이라 한 화면에 들어가는 만큼만 문이 보이고, 교실이 더 있으면 양 끝 벽의 화살표를 눌러
//   옆 복도로 넘어간다: 내 캐릭터가 그쪽 끝까지 걸어가면 화면이 옆으로 밀려 넘어가고, 걷던 나는 반대쪽 끝에서 이어 걷는다.
// 교실에서 나오면(?from=교실 번호) 그 교실이 있는 복도에서, 그 교실 문이 열리며 내 캐릭터가 걸어 나온다.
// 복도 그림 바로 아래 오른쪽 '프로젝트 추가' 단추로 누구나 새 교실(프로젝트)을 만들 수 있고, 그 왼쪽 '프로젝트 참여'에
//   담당자에게 받은 초대 코드를 넣으면 바로 그 교실 참여자가 되어 내 캐릭터가 새로 생긴 그 교실 문으로 걸어 들어간다.
//   참여한 교실이 하나도 없으면 복도 가운데에 안내 쪽지가 붙는다.
// 지금 복도를 보고 있는 다른 사람들도 함께 보인다(F25, hall-people.js): 3초마다 /api/hall/here 로 신호를 보내고
//   지금 복도의 다른 사람들을 받는다. 교실 문·계단으로 떠날 때는 /api/hall/leave.
// 복도 첫머리(첫 쪽 복도 맨 왼쪽, 첫 교실 앞)에는 아래층 매점으로 내려가는 계단이 있다. 교실이 늘면 복도가
//   오른쪽으로 길어지므로 계단은 첫머리에 두고, 옆 복도로 넘어가면 첫 쪽 문들과 함께 밀려 간다.
//   옆에서 본 계단처럼 바닥이 한 단씩 왼쪽 아래로 내려가 복도 아래 끝 밖으로 이어지고, 벽에는 같은 기울기의 난간,
//   그 위에 아래쪽 초록 화살표. 누르면 내 캐릭터가 계단참까지 걸어가 계단을 따라 왼쪽 아래로 내려가며 복도 아래 끝으로
//   사라진 뒤 매점(/shop)으로 간다. 매점에서 올라오면(?from=shop) 첫 쪽 복도에서 그 계단을 올라와 계단참에 선다.

import { api, byId, el, initTopbar, sendOnLeave, showError, toast, wireDialogCloses } from "./api.js";
import { drawCharacter } from "./character.js";
import { createHallPeople } from "./hall-people.js";
import { seasonSnow } from "./season.js";
import { placeAt, remPx, stepTo, WALK_POSES, walkFacing } from "./walk.js";

const $ = byId;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const DOOR_MS = 500;
const COME_OUT_DOOR_MS = 650;   // 교실에서 나올 때 문이 열리기를 기다리는 시간
const COME_OUT_SPEED_REM = 1.2;  // 문 안쪽에서 복도로 걸어 나오는 걸음 (천천히)
const CLOSE_PAUSE_MS = 350;      // 다 나온 뒤 문을 닫기 전에 잠깐
const WALK_SPEED_REM = 7;   // 복도에서는 빠른 걸음
const WALK_MAX_S = 1.2;     // 멀리 있는 문이어도 이 안에 닿는다
const OPEN_SIDE = 0.75;  // 열리는 반쪽(오른쪽)의 가운데: 문 너비의 이 비율 자리에 서서 드나든다
const PAN_MS = 700;      // 옆 복도로 화면이 밀려 넘어가는 시간
const STAIR_STEPS = 6;        // 매점 계단: 계단참 아래로 보이는 단 수 (CSS --hall-start 와 같게)
const STAIRS_SPEED_REM = 5.5;
const PAN_STEPS = 10;    // 도트 게임처럼 뚝뚝 끊겨 넘어간다
const HALL_BEAT_MS = 3000;   // 복도에 있다는 신호·다른 사람 목록 받기 (서버는 15초 소식이 없으면 뺀다)
const PEOPLE_EDGE_REM = 3;   // 다른 사람들이 들어오고 나가는 복도 밖 자리 (화면 끝에서 이만큼 바깥)
const PEOPLE_MARGIN_REM = 1.5;  // 다른 사람들이 서는 바닥: 양 끝 계단·화살표 자리에서 이만큼 떨어진 곳까지
const PEOPLE_BAND_REM = [1.3, 3.2];  // 다른 사람들의 발밑 높이: 바닥 선 아래 이만큼 (굽도리와 복도 아래 끝 사이)
const ARROW_SRC = "/static/img/exit-arrow.svg";
const RAIL_SRC = "/static/img/stair-rail.svg";
// 교실 창문 모습: 그냥 유리 · 커튼 침 · 화분 · 커튼 묶음 · 선인장 · 블라인드 · 붙여 둔 그림 (이웃한 교실은 서로 다르게)
const WINDOW_LOOKS = ["plain", "curtain", "flower", "tied", "cactus", "blind", "drawing"];
const CLOTH_COLORS = ["pink", "sky", "mint", "lemon"];
const WINDOW_PROPS = { flower: "win-flower.svg", cactus: "win-cactus.svg", drawing: "win-drawing.svg" };
const wait = (ms) => new Promise((resolve) => {
  setTimeout(resolve, ms);
});

// 복도의 내 캐릭터: 어느 문 앞(at: 교실 번호, 없으면 처음 자리)에 서 있는지
const walker = { me: null, node: null, x: 0, y: 0, at: null, busy: false, pose: "" };
// 복도 쪽 나누기: 모든 교실, 지금 보는 쪽(0부터), 한 쪽에 들어가는 문 수,
// 넘어가는 중인지, 넘어가는 동안 또 누른 화살표(끝나면 이어서 넘어간다)
const hall = { rooms: [], page: 0, perPage: 1, turning: false, queued: 0 };
// 복도를 떠나는 중(문·계단으로 걸어가기 시작함)이면 신호를 멈추고, 다 떠났으면 나가기를 한 번만 알린다.
// 신호는 한 번에 하나만 보내고(beat: 보내는 중인 신호), 떠날 때는 보내던 신호가 끝난 뒤에 나가기를 보낸다 —
// 늦게 닿은 신호가 나가기 뒤에 서버에 닿아 나를 다시 복도에 남기지 않게
const hallState = { leaving: false, left: false, beat: null };

// 문 위 벽의 반 표지판, 그리고 교실 안(문틀)과 그 앞의 미닫이 문 두 짝(왼쪽은 고정, 오른쪽이 열린다)
function doorParts(plateText) {
  const leaf = (kind, ...extra) => el("span", { class: `door-panel ${kind}` }, el("span", { class: "door-window" }), ...extra);
  return [
    el("span", { class: "door-plate", "aria-hidden": "true" },
      el("span", { class: "plate-face" }, el("span", { class: "plate-text", text: plateText }))),
    el("span", { class: "door-way", "aria-hidden": "true" },
      leaf("door-fixed"), leaf("door-slide", el("span", { class: "door-handle" }))),
  ];
}

// 문 옆(오른쪽) 벽의 교실 창문. 복도의 교실은 모두 들어갈 수 있는 교실이라 불이 켜져 있다
function hallWindow(room) {
  const look = WINDOW_LOOKS[room.id % WINDOW_LOOKS.length];
  const cloth = CLOTH_COLORS[room.id % CLOTH_COLORS.length];
  const side = (name) => [el("span", { class: `${name} left` }), el("span", { class: `${name} right` })];
  const inside = {
    plain: [el("span", { class: "win-shine" })],
    curtain: side("win-curtain"),
    tied: side("win-drape"),
    blind: [el("span", { class: "win-blind" })],
  }[look] || [el("img", { class: `win-prop prop-${look}`, src: `/static/img/${WINDOW_PROPS[look]}`, alt: "",
    draggable: "false" })];
  return el("span", { class: `hall-window look-${look} cloth-${cloth}`, "aria-hidden": "true" },
    el("span", { class: "win-glass" }, ...inside), el("span", { class: "win-sill" }));
}

// 문 위 반 표지판 옆의 도트 쪽지: 남이 나에게 맡긴, 아직 그 교실 보드에서 못 본 진행중 일 수 (F28)
function newTaskNote(count) {
  if (!count) return null;
  return el("span", { class: "new-task-note", "aria-hidden": "true", text: `새 일 ${count}` });
}

function door(room) {
  const fresh = room.new_for_me || 0;
  const label = `${room.name} 교실에 들어가기${fresh ? `, 새로 맡은 일 ${fresh}개` : ""}`;
  return el("li", { class: "classroom", dataset: { room: room.id } },
    el("a", { class: "classroom-door", href: `/p/${room.id}`, "aria-label": label,
      onclick: (event) => enter(event, room) }, ...doorParts(room.name), newTaskNote(fresh)), hallWindow(room));
}

// 첫 쪽 복도 맨 왼쪽의 매점 계단: 맨 위 계단참(0)부터 한 단씩 왼쪽 아래로 내려가는 단들(CSS 가 --i 로 내린다),
// 벽 난간, 그 위 아래쪽 초록 화살표 (글자 없음). live 가 아니면 옆 복도로 밀려 들어오는 그림용이라 누를 수 없다
function stairsItem(live) {
  const steps = Array.from({ length: STAIR_STEPS + 1 }, (_, i) => {
    const step = el("span", { class: "stair-step" });
    step.style.setProperty("--i", String(i));
    return step;
  });
  const link = el("a", { class: "hall-stairs", href: "/shop", "aria-label": "매점으로 내려가기", title: "매점으로 내려가기",
    id: live ? "to-shop" : null, tabindex: live ? null : "-1", onclick: live ? goShop : (event) => event.preventDefault() },
  ...steps,
  el("img", { class: "stair-rail", src: RAIL_SRC, alt: "", width: 104, height: 96, draggable: "false" }),
  el("img", { class: "stairs-down-arrow", src: ARROW_SRC, alt: "", width: 48, height: 40, draggable: "false" }));
  return el("li", { class: "hall-start" }, link);
}

// --- 복도의 내 캐릭터 ---------------------------------------------------------------------
function classroom(at) {
  return document.querySelector(`#doors .classroom[data-room="${at}"]`);
}

// 문 앞 바닥 자리 (복도 기준 px): 열리는 반쪽 앞, 문 아래 바닥 띠 위
function doorSpot(item) {
  const base = $("hallway").getBoundingClientRect();
  const rect = item.querySelector(".door-way").getBoundingClientRect();
  return { x: rect.left + rect.width * OPEN_SIDE - base.left, y: rect.bottom - base.top + remPx() * 1.9 };
}

// 복도 한 줄 높이·바닥 띠(CSS 의 --hall-row·--hall-floor)
function hallMeasure(name) {
  return parseFloat(getComputedStyle($("hallway")).getPropertyValue(name)) * remPx();
}

function floorY() {
  return hallMeasure("--hall-row") - hallMeasure("--hall-floor") + remPx() * 1.9;
}

// 처음 자리: 첫 문과 둘째 문 사이 (fromEnd 면 끝에서 둘째 문과 마지막 문 사이). 교실이 없으면 빈 복도 바닥 왼쪽
function startSpot(fromEnd = false) {
  const items = [...document.querySelectorAll("#doors .classroom")];
  if (fromEnd) items.reverse();
  if (!items.length) return { x: hallMeasure("--hall-start") + remPx() * 4, y: floorY() };
  const first = doorSpot(items[0]);
  const second = items[1] ? doorSpot(items[1]) : null;
  const shift = (fromEnd ? -1 : 1) * remPx() * 5;
  return { x: second ? (first.x + second.x) / 2 : first.x + shift, y: first.y };
}

// --- 복도 쪽 나누기 -----------------------------------------------------------------------
// 문들이 보이는 창의 너비 (복도에서 오른쪽 끝 계단 자리를 뺀 곳)
function viewWidth() {
  return $("hall-view").clientWidth;
}

// 한 쪽에 들어가는 문 수: 보이는 창 너비에서 왼쪽 첫머리(계단·앞 화살표)와 오른쪽 화살표 자리를 빼고
// 문 한 칸(--door-slot)으로 나눈다
function doorsPerPage() {
  const ends = hallMeasure("--hall-start") + hallMeasure("--hall-side");
  return Math.max(1, Math.floor((viewWidth() - ends) / hallMeasure("--door-slot")));
}

function pageCount() {
  return Math.max(1, Math.ceil(hall.rooms.length / hall.perPage));
}

function pageOf(roomId) {
  const index = hall.rooms.findIndex((room) => String(room.id) === String(roomId));
  return index < 0 ? null : Math.floor(index / hall.perPage);
}

// 한 쪽의 문들. 첫 쪽에는 맨 앞에 매점 계단 입구가 있다
function doorsOf(page, live = true) {
  const doors = hall.rooms.slice(page * hall.perPage, (page + 1) * hall.perPage).map(door);
  return page === 0 ? [stairsItem(live), ...doors] : doors;
}

function showPage() {
  const count = pageCount();
  hall.page = Math.min(Math.max(hall.page, 0), count - 1);
  $("hallway").style.setProperty("--per-page", String(hall.perPage));
  $("doors").replaceChildren(...doorsOf(hall.page));
  $("hall-prev").hidden = hall.page === 0;
  $("hall-next").hidden = hall.page >= count - 1;
  $("hall-prev").setAttribute("aria-label", `앞 교실들로 가기 (${hall.page}/${count}쪽)`);
  $("hall-next").setAttribute("aria-label", `다음 교실들로 가기 (${hall.page + 2}/${count}쪽)`);
  $("hall-page").hidden = count < 2;
  $("hall-page").textContent = `${hall.page + 1} / ${count}`;
  $("hall-empty").hidden = hall.rooms.length > 0;
  crowd.show(hall.page, count);
}

// 화면 폭이 바뀌면 한 쪽의 문 수가 달라진다. 보던 쪽의 첫 교실이 들어 있는 쪽을 이어서 본다
function refit() {
  const perPage = doorsPerPage();
  if (perPage === hall.perPage) return false;
  const first = hall.page * hall.perPage;
  hall.perPage = perPage;
  hall.page = Math.floor(first / perPage);
  showPage();
  return true;
}

// left: 옆모습으로 왼쪽을 보며 걷는다(그림을 좌우로 뒤집는다)
function setPose(pose, left = false) {
  walker.node.classList.toggle("face-left", left);
  if (walker.pose === pose) return;
  walker.pose = pose;
  walker.node.querySelector(":scope > svg.char")?.remove();
  walker.node.prepend(drawCharacter(walker.me.character, pose));
}

function put(spot) {
  walker.x = spot.x;
  walker.y = spot.y;
  placeAt(walker.node, spot.x, spot.y);
}

function settle() {
  const item = walker.at === null ? null : classroom(walker.at);
  put(item ? doorSpot(item) : startSpot());
}

async function walkTo(target) {
  const legs = [{ x: target.x, y: walker.y }, target];
  const distance = Math.abs(target.x - walker.x) + Math.abs(target.y - walker.y);
  const speed = Math.max(WALK_SPEED_REM, distance / remPx() / WALK_MAX_S);
  for (const leg of legs) {
    if (Math.hypot(leg.x - walker.x, leg.y - walker.y) < 1) continue;
    const facing = walkFacing(leg.x - walker.x, leg.y - walker.y);
    setPose(WALK_POSES[facing.view], facing.left);
    const from = { x: walker.x, y: walker.y };
    walker.x = leg.x;
    walker.y = leg.y;
    await stepTo(walker.node, from, leg, speed);
  }
}

// 복도를 떠난다: 다른 사람 화면에서 바로 빠지게 알리고(페이지를 떠나는 중에도 끝까지 보낸다) 신호를 멈춘다
function leaveHall() {
  hallState.leaving = true;
  if (hallState.left) return;
  hallState.left = true;
  sendOnLeave("/api/hall/leave", {});
}

async function goTo(href) {
  hallState.leaving = true;
  if (hallState.beat) await hallState.beat;
  leaveHall();
  window.location.href = href;
}

// 교실 문 앞까지 걸어가 문을 열고 들어간다. 움직임 줄이기 설정이거나 걷는 중이면 바로 들어간다
async function walkIn(roomId) {
  const item = classroom(roomId);
  const href = `/p/${roomId}`;
  if (!walker.node || !item || reducedMotion.matches || walker.busy) {
    goTo(href);
    return;
  }
  walker.busy = true;
  hallState.leaving = true;
  try {
    const spot = doorSpot(item);
    await walkTo(spot);
    setPose("standing");
    item.classList.add("opening");
    await wait(DOOR_MS);
    setPose("walking-back");
    walker.node.classList.add("entering");
    await stepTo(walker.node, spot, { x: spot.x, y: spot.y - remPx() * 1.6 }, 2);
  } finally {
    goTo(href);
  }
}

// 교실 문을 누르면 걸어가 들어간다. 새 탭으로 열기는 그대로 두고, 움직임이 없으면 링크가 그대로 연다
function enter(event, room) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  if (!walker.node || !classroom(room.id) || reducedMotion.matches) {
    leaveHall();
    return;
  }
  event.preventDefault();
  if (walker.busy) return;
  walkIn(room.id);
}

// 매점 계단 (복도 기준 px): 계단참 가운데, 첫 단이 시작하는 계단참 왼쪽 끝,
// 계단 기울기대로 내려가 내 캐릭터가 복도 아래 끝 밖으로 다 가려지는 곳, 올라와서 비켜서는 계단 오른쪽 복도 바닥
function stairsSpots() {
  const base = $("hallway").getBoundingClientRect();
  const right = $("to-shop").getBoundingClientRect().right - base.left;
  const landing = hallMeasure("--landing");
  const slope = hallMeasure("--stair-rise") / hallMeasure("--stair-run");
  const edge = { x: right - landing, y: floorY() };
  const drop = base.height - edge.y + walker.node.getBoundingClientRect().height + remPx();
  return { top: { x: right - landing / 2, y: edge.y }, edge, below: { x: edge.x - drop / slope, y: edge.y + drop },
    aside: { x: right + remPx() * 1.75, y: edge.y } };
}

// 매점으로: 계단참까지 걸어가 계단을 따라 왼쪽 아래로 내려가며 복도 아래 끝으로 사라진 뒤 매점 화면으로.
// 새 탭으로 열기는 그대로 둔다. 내 캐릭터가 다른 데로 걷는 중이면 기다리지 않고 바로 매점으로 간다
async function goShop(event) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  if (!walker.node || reducedMotion.matches || walker.busy || hall.turning) {
    leaveHall();
    return;
  }
  event.preventDefault();
  walker.busy = true;
  hallState.leaving = true;
  const href = event.currentTarget.href;
  try {
    const { top, edge, below } = stairsSpots();
    await walkTo(top);
    setPose(WALK_POSES.side, true);
    await stepTo(walker.node, top, edge, STAIRS_SPEED_REM);
    await stepTo(walker.node, edge, below, STAIRS_SPEED_REM);
  } finally {
    goTo(href);
  }
}

// 매점에서 올라오면 복도 아래 끝 밖에서 계단을 따라 오른쪽 위로 올라와, 계단 옆 복도 바닥으로 비켜서서 앞을 본다
async function comeUp() {
  const { edge, below, aside } = stairsSpots();
  walker.busy = true;
  put(below);
  setPose(WALK_POSES.side, false);
  await stepTo(walker.node, below, edge, STAIRS_SPEED_REM);
  await stepTo(walker.node, edge, aside, STAIRS_SPEED_REM);
  put(aside);
  setPose("front");
  walker.busy = false;
}

// 옆 복도로 넘어가기(step: 1 다음, -1 앞): 내 캐릭터가 그쪽 끝까지 걸어가면 옆 복도 문들이 밀려 들어오고,
// 화면과 함께 반대쪽 끝으로 옮겨진 나는 첫(앞으로 가면 마지막) 문 쪽으로 이어 걷는다
async function turnPage(step) {
  if (hall.turning) {
    hall.queued = step;
    return;
  }
  const target = hall.page + step;
  if (walker.busy || target < 0 || target >= pageCount()) return;
  if (!walker.node || reducedMotion.matches) {
    hall.page = target;
    walker.at = null;
    showPage();
    settle();
    return;
  }
  walker.busy = true;
  hall.turning = true;
  try {
    const width = viewWidth();
    const right = hallMeasure("--hall-side") / 2;
    const left = hallMeasure("--hall-start") / 2;
    const [edge, far] = step > 0 ? [width - right, left] : [left, width - right];
    await walkTo({ x: edge, y: walker.y });
    const incoming = el("ul", { class: `classrooms incoming ${step > 0 ? "from-right" : "from-left"}`,
      "aria-hidden": "true" }, ...doorsOf(target, false));
    $("hall-track").append(incoming);
    const pan = $("hall-track").animate(
      [{ transform: "translateX(0)" }, { transform: `translateX(${step > 0 ? -100 : 100}%)` }],
      { duration: PAN_MS, easing: `steps(${PAN_STEPS})`, fill: "forwards" });
    // 지금 복도에 있던 다른 사람들도 문들과 함께 밀려 나간다
    const crowdPan = $("hall-people").animate(
      [{ transform: "translateX(0)" }, { transform: `translateX(${(step > 0 ? -1 : 1) * width}px)` }],
      { duration: PAN_MS, easing: `steps(${PAN_STEPS})`, fill: "forwards" });
    const from = { x: walker.x, y: walker.y };
    walker.x = far;
    const speed = Math.abs(edge - far) / remPx() / (PAN_MS / 1000);
    await Promise.all([pan.finished, stepTo(walker.node, from, { x: far, y: walker.y }, speed)]);
    // 같은 순간에 바꿔 끼우고 밀린 자리를 되돌려, 화면에는 옆 복도가 그대로 남는다
    incoming.remove();
    hall.page = target;
    walker.at = null;
    showPage();
    pan.cancel();
    crowdPan.cancel();
    await walkTo(startSpot(step < 0));
    setPose("front");
  } finally {
    walker.busy = false;
    hall.turning = false;
  }
  const queued = hall.queued;
  hall.queued = 0;
  if (queued) turnPage(queued);
}

// 교실에서 막 나왔으면 그 교실 문이 열리고 걸어 나온 뒤 문이 닫힌다
async function comeOut(item) {
  const spot = doorSpot(item);
  const inside = { x: spot.x, y: spot.y - remPx() * 1.6 };
  walker.busy = true;
  put(inside);
  setPose("walking");
  item.classList.add("opening");
  await wait(COME_OUT_DOOR_MS);
  walker.node.classList.remove("entering");
  await stepTo(walker.node, inside, spot, COME_OUT_SPEED_REM);
  walker.y = spot.y;
  await wait(CLOSE_PAUSE_MS);
  item.classList.remove("opening");
  setPose("front");
  walker.busy = false;
}

function placeWalker(me) {
  if (!walker.node) {
    walker.me = me;
    walker.node = el("div", { class: "hall-me", "aria-hidden": "true" }, el("span", { class: "hall-me-tag", text: "나" }));
    const from = new URLSearchParams(window.location.search).get("from");
    const item = from ? classroom(from) : null;
    // 교실에서 나오는 길이면 문 안쪽에 숨은 채로 시작한다
    if (item && !reducedMotion.matches) walker.node.classList.add("entering");
    // 매점에서 올라오는 길이면 복도 아래 끝 밖(계단 아래)에서 시작한다
    const fromShop = from === "shop" && !reducedMotion.matches;
    $("hallway").append(walker.node);
    setPose("front");
    if (fromShop) {
      comeUp();
      return;
    }
    if (item) {
      walker.at = from;
      if (reducedMotion.matches) settle();
      else comeOut(item);
      return;
    }
  }
  walker.me = me;
  if (!walker.busy) settle();
}

async function load() {
  const { rooms, me } = await api("/api/lobby");
  const first = !walker.node;
  hall.rooms = rooms;  // 서버가 정한 순서 그대로 (관리자는 참여한 교실이 먼저)
  hall.perPage = doorsPerPage();
  // 처음 열 때 교실에서 나오는 길이면 그 교실이 있는 쪽부터 본다
  const from = first ? new URLSearchParams(window.location.search).get("from") : null;
  if (from !== null && pageOf(from) !== null) hall.page = pageOf(from);
  showPage();
  placeWalker(me);
}

function openNewRoom() {
  $("new-room-form").reset();
  $("new-room-error").textContent = "";
  $("new-room-dialog").showModal();
}

async function createRoom(event) {
  event.preventDefault();
  try {
    const { project } = await api("/api/projects", { method: "POST", body: { name: $("new-room-name").value } });
    window.location.href = `/p/${project.id}`;
  } catch (error) {
    showError($("new-room-error"), error);
  }
}

// 초대 코드로 참여: 맞으면 창을 닫고 복도를 새로 그린 뒤, 내 캐릭터가 그 교실 문으로 걸어가 들어간다
function openJoin() {
  $("join-form").reset();
  $("join-error").textContent = "";
  $("join-dialog").showModal();
}

async function joinRoom(event) {
  event.preventDefault();
  const submit = $("join-submit");
  if (submit.disabled) return;
  submit.disabled = true;
  try {
    const { project_id: roomId } = await api("/api/join", { method: "POST", body: { code: $("join-code").value } });
    $("join-dialog").close();
    await load();
    const page = pageOf(roomId);
    if (page !== null && page !== hall.page && !walker.busy) {
      hall.page = page;
      walker.at = null;
      showPage();
      settle();
    }
    walkIn(roomId);
  } catch (error) {
    showError($("join-error"), error);
  } finally {
    submit.disabled = false;
  }
}

// --- 복도의 다른 사람들 (F25) ---------------------------------------------------------------
// 다른 사람들이 서는 바닥과, 복도 밖에서 들어오는 길 (첫 쪽 왼쪽은 매점 계단을 올라온다)
function crowdGeometry() {
  const rem = remPx();
  const width = viewWidth();
  const y = floorY();
  const line = hallMeasure("--hall-row") - hallMeasure("--hall-floor");
  const stairs = hall.page === 0 && walker.node && $("to-shop") ? stairsSpots() : null;
  return {
    rem,
    x0: hallMeasure("--hall-start") + rem * PEOPLE_MARGIN_REM,
    x1: width - hallMeasure("--hall-side") - rem * PEOPLE_MARGIN_REM,
    y0: line + rem * PEOPLE_BAND_REM[0],
    y1: line + rem * PEOPLE_BAND_REM[1],
    ways: {
      left: stairs ? [stairs.below, stairs.edge] : [{ x: -rem * PEOPLE_EDGE_REM, y }],
      right: [{ x: width + rem * PEOPLE_EDGE_REM, y }],
    },
  };
}

const crowd = createHallPeople({ layer: $("hall-people"), geometry: crowdGeometry,
  reduced: () => reducedMotion.matches });

async function sendBeat() {
  try {
    const { people } = await api("/api/hall/here", { method: "POST", body: {} });
    if (!hallState.leaving) crowd.sync(people);
  } catch (error) {
    // 잠깐 끊긴 것은 3초 뒤 다음 신호로 다시 받으므로 알림 대신 기록만 남긴다
    console.warn("복도 신호 실패:", error.message);
  }
}

// 복도에 있다는 신호. 탭이 안 보이거나 앞 신호의 답을 아직 못 받았으면 보내지 않는다(15초 뒤 다른 사람 화면에서 빠진다)
function hallBeat() {
  if (document.hidden || hallState.leaving || hallState.beat) return;
  hallState.beat = sendBeat().finally(() => {
    hallState.beat = null;
  });
}

function showDenied() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("denied")) {
    $("lobby-message").textContent = "그 교실은 초대 코드로 참여한 뒤에 들어갈 수 있어요.";
  }
}

// 뒤로 가기로 돌아오면(페이지 캐시) 문을 열고 들어가던 모습이 남아 있으므로 새로 그린다
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});

let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    if (!walker.node || walker.busy) return;
    if (refit() && walker.at !== null && !classroom(walker.at)) walker.at = null;
    settle();
    crowd.resettle();
  }, 150);
});

// 탭을 닫거나 다른 주소로 가면 바로 복도에서 빠진다. 탭이 다시 보이면 곧장 신호를 보낸다
window.addEventListener("pagehide", leaveHall);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) hallBeat();
});

initTopbar();
wireDialogCloses();
$("new-room-form").addEventListener("submit", createRoom);
$("create-class").addEventListener("click", openNewRoom);
$("join-class").addEventListener("click", openJoin);
$("join-form").addEventListener("submit", joinRoom);
$("hall-prev").addEventListener("click", () => turnPage(-1));
$("hall-next").addEventListener("click", () => turnPage(1));
showDenied();
load()
  .then(() => {
    // 새로 고침해도 다시 문에서 나오지 않게 주소의 from 은 지운다
    if (new URLSearchParams(window.location.search).has("from")) window.history.replaceState(null, "", "/");
    hallBeat();
    setInterval(hallBeat, HALL_BEAT_MS);
    return seasonSnow($("hallway"));  // 시즌이면 복도에 작은 눈 (F39)
  })
  .catch((error) => toast(error.message));
