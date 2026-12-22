// 매점: 복도 첫머리(첫 쪽 복도 맨 왼쪽) 계단으로 내려오면 있다. 내 캐릭터는 왼쪽 계단을 걸어 내려와 가게 앞에 선다.
// 셔터가 말려 올라가면 아래에 진열대가 열린다(F35): 칸 탭 일곱(옷·모자·이펙트·자국·책상·애완동물·교실, 4차 F53 부터
// 글자 대신 픽셀 아이콘), 상품 카드(그림·이름·가격·그날 할인 F36·시즌 F39·가짐, 할인은 빨간 테두리·시즌은 초록과
// 금색 테두리). 카드를 누르면 확인 창(내가 입은·내 책상에 놓은 미리보기, 걸음 자국은 걷는 미리보기, 가격, 내 코인)
// → 사기 → 위 막대 코인이 줄고 '입어 보기'(꾸미기 화면의 그 탭), 창구 안의 매점 아주머니가 '고마워요!'.
// 교실 칸(3단계 F40)은 교실 상품: 교실을 골라 사고, 사면 '교실에 가 보기' (shop-room.js).
// 애완동물 칸(4차 F54)은 내 것: 털색을 골라 산다. 가게 진열장에는 과자·음료 그림 줄(F52).
// 계단(위 화살표)을 누르면 계단 발치까지 걸어가 계단을 올라가며 사라지고, 복도(/?from=shop)로 돌아간다.

import { api, ApiError, byId, el, initTopbar, nextTabKey, setTopbarCoins, showError, toast, wireDialogCloses }
  from "./api.js";
import { drawCharacter } from "./character.js";
import { deskPreview } from "./desk-view.js";
import { NPC_LOOKS } from "./npc.js";
import { seasonDecor } from "./season.js";
import { deskArt, drawCounter, shopProps, snackShelves, tabIcon, trailPreview, wearArt } from "./shop-art.js";
import { startShopPeople } from "./shop-people.js";
import {
  afterRoomBuy, buyBody, fillRoomBuy, forgetRoomChoice, isPet, isRoomItem, markRoomBought, PET_SLOT, ROOM_TAB, roomArt,
  roomOrder, shelfPage, splitSeason, whereTag,
} from "./shop-room.js";
import { placeAt, remPx, stepTo, WALK_POSES, walkFacing } from "./walk.js";

const $ = byId;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const WALK_SPEED_REM = 7;   // 복도처럼 빠른 걸음
const WALK_MAX_S = 1.4;     // 멀리 있어도 이 안에 닿는다
const STAIRS_SPEED_REM = 4.5;
const LOOK_MS = 900;  // 가게 앞에서 진열대를 보는 시간
const SHUTTER_MS = 1000;  // 셔터가 말려 올라가는 시간 (CSS 의 .shop-front.open 과 같게)
const THANKS_MS = 2000;   // 사고 나면 매점 아주머니의 '고마워요!' 말풍선
const THANKS_TEXT = "고마워요!";
// 진열대 칸: [탭, 이름(아이콘의 aria-label·title)]. 입는 것은 탭 = 상품 종류, 책상 칸은 책상 상품 종류를 모두 함께
const SHELF_TABS = [["outfit", "옷"], ["hat", "모자"], ["effect", "이펙트"], ["trail", "자국"], ["desk", "책상"],
  [PET_SLOT, "애완동물"], [ROOM_TAB, "교실"]];
const DESK_TAB = "desk";
const TRAIL_SLOT = "trail";
// 책상 상품 종류 → 책상 칸 이름 (서버 look_catalog.desk_keys 를 뒤집은 것, init 에서 채운다)
let deskKeyOf = {};
const shop = { data: null, tab: SHELF_TABS[0][0], picked: null, page: 0 };
// 진열대 한 쪽 (10차 F100): 넓은 화면 가로 7 × 세로 4, 좁은 화면(768px 이하) 4 × 4
const WIDE_PAGE = 28;
const NARROW_PAGE = 16;
const narrowShelf = window.matchMedia("(max-width: 768px)");
const pageSize = () => (narrowShelf.matches ? NARROW_PAGE : WIDE_PAGE);
// 시즌마다 카드 꼬리표 (10차 F102). 모르는 시즌은 반짝이
const SEASON_ICONS = { christmas: "🎄", newyear: "🧧" };
const UNKNOWN_SEASON_ICON = "✨";
const seasonIcon = (season) => SEASON_ICONS[season] || UNKNOWN_SEASON_ICON;
const wait = (ms) => new Promise((resolve) => {
  setTimeout(resolve, ms);
});

const walker = { character: null, node: null, x: 0, y: 0, busy: false, pose: "" };
let myPets = [];  // 나를 따라다니는 동물 (F54)
let people = null;  // 함께 있기 (startShopPeople 의 반환값)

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
    setPose("standing");  // 뒤돌아 진열대를 본다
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

// --- 진열대 ----------------------------------------------------------------------------------------
const isDesk = (slot) => slot in deskKeyOf;
const priceOf = (item) => item.sale_price ?? item.price;

// 진열 순서 (5차 F60): 시즌 상품을 맨 앞에, 그다음 일반 상품. 같은 무리 안은 데이터 순서 그대로(안정 정렬)
function shelfOrder(items) {
  return splitSeason(items).flat();
}

function cardArt(item) {
  if (isRoomItem(item) || isPet(item)) return roomArt(item);
  if (item.slot === TRAIL_SLOT) return trailPreview(item.id, walker.character);
  return isDesk(item.slot) ? deskArt(item.slot, item.id) : wearArt(item.slot, item.id, walker.character);
}

function priceTag(item) {
  if (!item.sale_percent) return el("span", { class: "shelf-price", text: `${item.price}코인` });
  return el("span", { class: "shelf-price" }, el("s", { text: String(item.price) }), ` ${item.sale_price}코인`);
}

// 할인 상품은 빨간 테두리, 시즌 상품은 초록 테두리와 금색 안쪽 선 (둘 다면 빨간 바깥·초록 안쪽).
// 이미 가진 것은 회색으로 흐리게 하고 할인·시즌 테두리는 그리지 않는다 (9차 F96)
function cardClass(item) {
  if (item.owned) return "shelf-card owned";
  return ["shelf-card", item.sale_percent ? "on-sale" : "", item.season ? "seasonal" : ""].filter(Boolean).join(" ");
}

function ownedTag() {
  return el("span", { class: "owned-tag" },
    el("img", { src: "/static/img/check.svg", alt: "", width: "8", height: "8" }), "가짐");
}

function shelfCard(item) {
  return el("button", { class: cardClass(item), type: "button", dataset: { itemId: item.id },
    onclick: () => openBuy(item) },
  item.sale_percent && !item.owned ? el("span", { class: "sale-tag", text: `-${item.sale_percent}%` }) : null,
  el("span", { class: "shelf-art" }, cardArt(item)),
  el("span", { class: "shelf-name" }, item.season ? el("span", { "aria-label": "시즌 상품", text: `${seasonIcon(item.season)} ` }) : null,
    item.label),
  item.owned ? ownedTag() : priceTag(item),
  isRoomItem(item) ? whereTag(item, shop.data) : null);
}

function renderTabs() {
  $("shelf-tabs").replaceChildren(...SHELF_TABS.map(([key, label]) => el("button", {
    class: "mode-tab shelf-tab", type: "button", role: "tab", id: `shelf-tab-${key}`, "aria-controls": "shelf-grid",
    "aria-label": label, title: label,
    "aria-selected": String(key === shop.tab), tabindex: key === shop.tab ? "0" : "-1",
    onclick: () => showShelfTab(key), onkeydown: onShelfKey,
  }, tabIcon(key))));
  $("shelf-grid").setAttribute("aria-labelledby", `shelf-tab-${shop.tab}`);
}

// 지금 탭의 상품 (교실 탭은 시즌 → 가구 → 바닥 → 벽 → 장식, 다른 탭은 시즌 먼저)
function tabItems() {
  if (shop.tab === ROOM_TAB) return roomOrder(shop.data.items.filter(isRoomItem));
  const onTab = (item) => (shop.tab === DESK_TAB ? isDesk(item.slot) : item.slot === shop.tab);
  return shelfOrder(shop.data.items.filter(onTab));
}

// 빈칸 자리: 상품이 적은 쪽도 28(16)칸 높이를 지켜 화살표·아래 내용이 움직이지 않게
const emptySlot = () => el("span", { class: "shelf-slot empty", "aria-hidden": "true" });

function renderShelf() {
  const size = pageSize();
  const { items, page, pages } = shelfPage(tabItems(), shop.page, size);
  shop.page = page;
  const fillers = Array.from({ length: size - items.length }, emptySlot);
  $("shelf-grid").replaceChildren(...items.map(shelfCard), ...fillers);
  const single = pages === 1;
  for (const id of ["shelf-prev", "shelf-next", "shelf-page"]) $(id).hidden = single;
  $("shelf-prev").disabled = page === 0;
  $("shelf-next").disabled = page === pages - 1;
  $("shelf-page").textContent = `${page + 1} / ${pages}`;
}

function turnShelf(step) {
  shop.page += step;
  renderShelf();
}

function showShelfTab(key) {
  shop.tab = key;
  shop.page = 0;
  renderTabs();
  renderShelf();
}

// 화면 너비가 바뀌어 쪽 크기가 달라지면 지금 쪽의 첫 상품이 든 쪽을 보인다
function onShelfResize(event) {
  const [from, to] = event.matches ? [WIDE_PAGE, NARROW_PAGE] : [NARROW_PAGE, WIDE_PAGE];
  shop.page = Math.floor((shop.page * from) / to);
  if (shop.data) renderShelf();
}

function onShelfKey(event) {
  const next = nextTabKey(SHELF_TABS.map(([key]) => key), shop.tab, event.key);
  if (!next) return;
  showShelfTab(next);
  $(`shelf-tab-${next}`).focus();
}

// 시즌 리스·장식 (F39·F45). 할인 개수 쪽지는 5차 F58 에서 뺐다(할인은 카드의 빨간 테두리·꼬리표)
function renderSigns() {
  const { season } = shop.data;
  $("shop-wreath").hidden = season?.id !== "christmas";  // 리스는 크리스마스 장식 (10차: 1월 신년맞이에는 없음)
  seasonDecor("shop", $("shop-hall"), season);
}

// 판매 창구 (F52·5차 F58): 뒤 선반 상품 줄, 창 안쪽의 매점 아주머니(고개 까딱·가끔 손 흔들기는 CSS 두 장),
// 창 아래 매대. 매점 설비(5차 F59: 전자레인지 장·자판기·휴지통)도 함께
function renderStand() {
  $("shop-inside").replaceChildren(...snackShelves());
  $("shop-counter").replaceChildren(drawCounter());
  $("shop-keeper").replaceChildren(drawCharacter(NPC_LOOKS.shopkeeper, "front"),
    drawCharacter(NPC_LOOKS.shopkeeper, "cheer"));
  const props = shopProps();
  Object.entries(props).forEach(([key, art]) => $(`prop-${key}`).replaceChildren(art));
}

let thanksTimer = null;
function sayThanks() {
  clearTimeout(thanksTimer);
  $("keeper-bubble").textContent = THANKS_TEXT;
  $("keeper-bubble").hidden = false;
  thanksTimer = setTimeout(() => {
    $("keeper-bubble").hidden = true;
  }, THANKS_MS);
}

// --- 사기 ------------------------------------------------------------------------------------------
// 확인 창 미리보기: 입는 것은 내 캐릭터가 입은 모습(카드와 같은 그림, 크게), 책상 것은 내 책상에 놓은 모습
function previewOf(item) {
  if (isRoomItem(item) || isPet(item)) return roomArt(item);
  const me = walker.character;
  if (item.slot === TRAIL_SLOT) return trailPreview(item.id, me);
  if (isDesk(item.slot)) return deskPreview(me, { ...me.desk, [deskKeyOf[item.slot]]: item.id });
  return wearArt(item.slot, item.id, me);
}

function tryHref(item) {
  if (isPet(item)) return "/me?tab=pets";
  return `/me?tab=${isDesk(item.slot) ? "desk" : "wardrobe"}`;
}

// 사기 창에는 가진 코인만 보인다(6차 F68: 사면 남는 코인은 쓰지 않음). 모자라면 단추 글로 알린다
function fillBuy(item) {
  const short = shop.data.coins < priceOf(item);
  const blocked = fillRoomBuy(item, shop.data, (variant) => $("buy-preview").replaceChildren(roomArt(item, variant)));
  $("buy-title").textContent = item.label;
  $("buy-price").textContent = item.owned ? "이미 가지고 있어요." : `${priceOf(item)}코인`;
  $("buy-left").textContent = blocked || `내 코인 ${shop.data.coins}`;
  $("buy-left").hidden = item.owned;
  $("buy-ok").hidden = item.owned;
  $("buy-ok").textContent = short ? "코인이 모자라요" : "사기";
  $("buy-ok").disabled = short || Boolean(blocked);
  $("buy-try").hidden = !item.owned;
  $("buy-try").href = tryHref(item);
  $("buy-error").textContent = "";
}

function openBuy(item) {
  shop.picked = item;
  forgetRoomChoice();
  $("buy-preview").replaceChildren(previewOf(item));
  fillBuy(item);
  $("buy-dialog").showModal();
  (item.owned ? $("buy-try") : $("buy-ok")).focus();
}

// 두 번 눌러도 한 번만 산다 (서버도 이미 가진 것은 409 로 막는다)
async function buy() {
  const item = shop.picked;
  $("buy-ok").disabled = true;
  try {
    const body = buyBody(item);
    const result = await api("/api/shop/buy", { method: "POST", body });
    shop.data.coins = result.coins;
    item.owned = !isRoomItem(item);  // 교실 상품은 다른 내 교실에도 또 살 수 있다
    setTopbarCoins(result.coins);
    if (isRoomItem(item)) markRoomBought(item, shop.data, result);
    if (isPet(item)) {
      myPets = [...myPets, { item_id: item.id, variant: body.variant ?? null }];
      people?.setPets(myPets);
    }
    fillBuy(item);
    $("buy-price").textContent = isRoomItem(item) ? afterRoomBuy(result)
      : `${result.paid}코인에 샀어요!`;
    $(isRoomItem(item) ? "buy-visit" : "buy-try").focus();
    renderShelf();
    sayThanks();
    toast(`${item.label}을(를) 샀어요.`);
  } catch (error) {
    // 다른 탭에서 먼저 샀거나 코인을 썼으면 진열대와 확인 창을 지금 값으로 다시 채운다
    $("buy-ok").disabled = false;
    if (error instanceof ApiError) await refreshAfterFailedBuy();
    showError($("buy-error"), error);
  }
}

async function refreshAfterFailedBuy() {
  try {
    await reloadShelf();
    fillBuy(shop.picked);
  } catch {
    // 다시 불러오기도 실패하면(세션 끊김 등) 옛 값 그대로 두고 사기 실패 안내만 보인다
  }
}

async function reloadShelf() {
  shop.data = await api("/api/shop");
  const fresh = shop.data.items.find((item) => item.id === shop.picked?.id);
  if (fresh) shop.picked = fresh;
  renderShelf();
}

// 셔터가 말려 올라가고 진열대가 열린다. 움직임 줄이기면 바로 열린 채로
async function openShop() {
  $("shop-front").classList.add("open");
  if (!reducedMotion.matches) await wait(SHUTTER_MS);
  $("shop-shelf").hidden = false;
}

async function init() {
  const [{ character, look_catalog: catalog, pets }, shelf] = await Promise.all([api("/api/me"), api("/api/shop")]);
  walker.character = character;
  myPets = pets;
  deskKeyOf = Object.fromEntries(Object.entries(catalog.desk_keys).map(([key, slot]) => [slot, key]));
  shop.data = shelf;
  const wanted = new URLSearchParams(window.location.search).get("tab");  // 교실 꾸미기 창의 '매점에서 더 보기'
  if (SHELF_TABS.some(([key]) => key === wanted)) shop.tab = wanted;
  setTopbarCoins(shelf.coins, false);
  renderStand();
  renderSigns();
  renderTabs();
  renderShelf();
  walker.node = el("div", { class: "hall-me", "aria-hidden": "true" }, el("span", { class: "hall-me-tag", text: "나" }));
  $("shop-hall").append(walker.node);
  const opening = openShop();
  if (reducedMotion.matches) {
    put(shopSpot());
    setPose("front");
  } else {
    await arrive();
  }
  await opening;
  people = startShopPeople(walker, { stairsTop, stairsFoot, floorY }, myPets);  // 함께 있기·테이블 (F56)
}

// 뒤로 가기로 돌아오면(페이지 캐시) 계단을 오르던 모습이 남아 있으므로 새로 그린다
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});

// 도착하는 동안만: 함께 있기(shop-people.js)가 시작되면 내 자리는 그쪽이 맡는다
let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    if (!walker.node || walker.busy || people) return;
    put(shopSpot());
    setPose("front");
  }, 150);
});

initTopbar();
wireDialogCloses();
$("to-hall").addEventListener("click", goUp);
$("buy-ok").addEventListener("click", buy);
$("shelf-prev").addEventListener("click", () => turnShelf(-1));
$("shelf-next").addEventListener("click", () => turnShelf(1));
narrowShelf.addEventListener("change", onShelfResize);
init().catch((error) => toast(error.message));
