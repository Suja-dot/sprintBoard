// 매점: 복도 첫머리(첫 쪽 복도 맨 왼쪽) 계단으로 내려오면 있다. 상품은 아직 없어 내려진 셔터에 '준비중..' 쪽지만 붙어 있다.
// 내 캐릭터는 왼쪽 계단을 걸어 내려와 가게 앞에 서서 쪽지를 본다.
// 계단(위 화살표)을 누르면 계단 발치까지 걸어가 계단을 올라가며 사라지고, 복도(/?from=shop)로 돌아간다.

import { api, byId, el, initTopbar, toast } from "./api.js";
import { drawCharacter } from "./character.js";
import { placeAt, remPx, stepTo, WALK_POSES, walkFacing } from "./walk.js";

const $ = byId;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const WALK_SPEED_REM = 7;   // 복도처럼 빠른 걸음
const WALK_MAX_S = 1.4;     // 멀리 있어도 이 안에 닿는다
const STAIRS_SPEED_REM = 4.5;
const LOOK_MS = 900;  // 가게 앞에서 셔터 쪽지를 보는 시간
const wait = (ms) => new Promise((resolve) => {
  setTimeout(resolve, ms);
});

const walker = { character: null, node: null, x: 0, y: 0, busy: false, pose: "" };

// 매점 앞 한 줄 높이·바닥 띠 (CSS 의 --hall-row·--hall-floor)
function measure(name) {
  return parseFloat(getComputedStyle($("shop-hall")).getPropertyValue(name)) * remPx();
}

function floorY() {
  return measure("--hall-row") - measure("--hall-floor") + remPx() * 1.9;
}

function local(rect) {
  const base = $("shop-hall").getBoundingClientRect();
  return { left: rect.left - base.left, right: rect.right - base.left, top: rect.top - base.top,
    bottom: rect.bottom - base.top, width: rect.width };
}

// 계단 맨 위 칸(복도로 이어지는 곳)과 계단 발치(매점 바닥)
function stairsTop() {
  const rect = local($("to-hall").querySelector(".stairs-img").getBoundingClientRect());
  return { x: rect.left + rect.width * 0.15, y: rect.top + remPx() * 0.25 };
}

function stairsFoot() {
  const rect = local($("to-hall").querySelector(".stairs-img").getBoundingClientRect());
  return { x: rect.right + remPx() * 1.25, y: floorY() };
}

// 가게 앞: 셔터 가운데 아래
function shopSpot() {
  const rect = local($("shop-front").getBoundingClientRect());
  return { x: rect.left + rect.width / 2, y: floorY() };
}

function setPose(pose, left = false) {
  walker.node.classList.toggle("face-left", left);
  if (walker.pose === pose) return;
  walker.pose = pose;
  walker.node.querySelector(":scope > svg.char")?.remove();
  walker.node.prepend(drawCharacter(walker.character, pose));
}

function put(spot) {
  walker.x = spot.x;
  walker.y = spot.y;
  placeAt(walker.node, spot.x, spot.y);
}

// onStairs: 계단은 비스듬히 오르내리므로 늘 옆모습으로 걷는다
async function walkTo(target, speed = WALK_SPEED_REM, onStairs = false) {
  if (Math.hypot(target.x - walker.x, target.y - walker.y) < 1) return;
  const facing = walkFacing(target.x - walker.x, target.y - walker.y);
  if (onStairs) setPose(WALK_POSES.side, target.x < walker.x);
  else setPose(WALK_POSES[facing.view], facing.left);
  const from = { x: walker.x, y: walker.y };
  const distance = Math.hypot(target.x - from.x, target.y - from.y) / remPx();
  walker.x = target.x;
  walker.y = target.y;
  await stepTo(walker.node, from, target, onStairs ? speed : Math.max(speed, distance / WALK_MAX_S));
}

// 들어오기: 계단 맨 위에서 나타나 계단을 걸어 내려오고, 가게 앞까지 가서 쪽지를 본 뒤 앞을 본다
async function arrive() {
  walker.busy = true;
  try {
    put(stairsTop());
    walker.node.classList.add("stairs-out");
    setPose("walking-side");
    await wait(50);  // 숨은 모습이 한 번 그려진 뒤에 나타나기 시작한다
    walker.node.classList.remove("stairs-out");
    await walkTo(stairsFoot(), STAIRS_SPEED_REM, true);
    await walkTo(shopSpot());
    setPose("standing");
    await wait(LOOK_MS);
    setPose("front");
  } finally {
    walker.busy = false;
  }
}

// 복도로: 계단 발치까지 걸어가 계단을 올라가며 사라진다. 새 탭으로 열기는 그대로 둔다.
// 아직 걸어 들어오는 중이면 기다리지 않고 바로 복도로 간다
async function goUp(event) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  if (!walker.node || reducedMotion.matches || walker.busy) return;
  event.preventDefault();
  walker.busy = true;
  const href = event.currentTarget.href;
  try {
    await walkTo(stairsFoot());
    walker.node.classList.add("stairs-out");
    await walkTo(stairsTop(), STAIRS_SPEED_REM, true);
  } finally {
    window.location.href = href;
  }
}

async function init() {
  const { character } = await api("/api/me");
  walker.character = character;
  walker.node = el("div", { class: "hall-me", "aria-hidden": "true" }, el("span", { class: "hall-me-tag", text: "나" }));
  $("shop-hall").append(walker.node);
  if (reducedMotion.matches) {
    put(shopSpot());
    setPose("front");
    return;
  }
  await arrive();
}

// 뒤로 가기로 돌아오면(페이지 캐시) 계단을 오르던 모습이 남아 있으므로 새로 그린다
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});

let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    if (!walker.node || walker.busy) return;
    put(shopSpot());
    setPose("front");
  }, 150);
});

initTopbar();
$("to-hall").addEventListener("click", goUp);
init().catch((error) => toast(error.message));
