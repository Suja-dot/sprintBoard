// 매점 교실 칸 (2026-12-10 3단계, F40): 교실 상품(가구·바닥과 벽·장식)은 내가 참여한 교실 하나를 골라
// 내 코인으로 산다 — 그 교실 공용이 된다. 카드에는 내 교실 중 몇 곳에 있는지, 확인 창에는 교실 고르기(이미 있는
// 교실은 꺼짐), 사면 '교실에 가 보기'.
// 애완동물(4차 F54)은 내 것이라 교실을 고르지 않고 털색 견본만 (같은 확인 창의 털색 줄을 함께 쓴다).

import { byId, el } from "./api.js";
import { coatButton, drawRoomItem, ROOM_SECTIONS, roomSection } from "./room-view.js";

const $ = byId;
export const ROOM_TAB = "room";
// 서버 shop.ROOM_SLOTS 와 같다 (Block 시험이 맞춰 본다)
export const ROOM_SLOTS = new Set(["furniture", "floor", "wall", "rug"]);  // 동물은 4차(F54)부터 내 것
export const PET_SLOT = "pet";
const chosen = { itemId: null, variant: null };

export const isRoomItem = (item) => ROOM_SLOTS.has(item.slot);
export const isPet = (item) => item.slot === PET_SLOT;

export function roomArt(item, variant = item.variants[0]?.id ?? null) {
  return drawRoomItem(item.id, item.slot, variant);
}

// 없을 때도 빈 줄 자리를 남겨 교실 카드 높이를 맞춘다 (10차 F100: 쪽을 넘겨도 진열대 높이 그대로)
export function whereTag(item, data) {
  const count = (data.in_rooms[item.id] || []).length;
  return el("span", { class: "shelf-where", text: count ? `${count}곳에 있음` : "" });
}

// 시즌 상품과 일반 상품으로 나눈다 (5차 F60, 같은 무리 안은 데이터 순서 그대로)
export function splitSeason(items) {
  return [items.filter((item) => item.season), items.filter((item) => !item.season)];
}

// 교실 칸 순서 (10차 F100): 쪽 나누기와 소제목 줄이 맞지 않아 소제목 없이 시즌 → 가구 → 바닥 → 벽 → 장식 순서로
export function roomOrder(items) {
  const [seasonal, regular] = splitSeason(items);
  return [...seasonal, ...ROOM_SECTIONS.flatMap(([key]) => regular.filter((item) => roomSection(item) === key))];
}

// 진열대 한 쪽 (10차 F100): page 는 0..pages-1 로 자른다(상품이 줄어 쪽이 없어지면 마지막 쪽). 빈 목록도 한 쪽
export function shelfPage(items, page, size) {
  const pages = Math.max(1, Math.ceil(items.length / size));
  const current = Math.min(Math.max(0, page), pages - 1);
  return { items: items.slice(current * size, (current + 1) * size), page: current, pages };
}

function renderCoats(item, onVariant) {
  $("buy-coats").hidden = !item.variants.length || Boolean(item.owned);  // 가진 동물의 털색은 꾸미기에서 바꾼다
  $("buy-coats").replaceChildren(...item.variants.map((choice) => coatButton(item.id, choice, {
    pressed: choice.id === chosen.variant,
    onclick: () => {
      chosen.variant = choice.id;
      renderCoats(item, onVariant);
      onVariant(choice.id);
    },
  })));
}

// 털색이 있는 상품(동물)의 털색 줄. 산 뒤 다시 채울 때는 고른 털색을 그대로 둔다
function fillCoats(item, onVariant) {
  if (chosen.itemId !== item.id) {
    chosen.itemId = item.id;
    chosen.variant = item.variants[0]?.id ?? null;
  }
  renderCoats(item, onVariant);
}

// 확인 창의 교실 고르기(교실 상품일 때만)·털색. 살 수 없으면 그 까닭을, 살 수 있으면 null
export function fillRoomBuy(item, data, onVariant) {
  const forRoom = isRoomItem(item);
  $("buy-room").hidden = !forRoom;
  $("buy-visit").hidden = true;
  fillCoats(item, onVariant);
  if (!forRoom) return null;
  const taken = new Set(data.in_rooms[item.id] || []);
  $("buy-room-select").replaceChildren(...data.rooms.map((room) => el("option", {
    value: room.id, disabled: taken.has(room.id), text: taken.has(room.id) ? `${room.name} (이미 있어요)` : room.name,
  })));
  const free = data.rooms.find((room) => !taken.has(room.id));
  // 모두 이미 있으면 비어 보이지 않게 첫 교실을 (이미 있어요) 로 보여 준다
  const shown = free ?? data.rooms[0];
  if (shown) $("buy-room-select").value = String(shown.id);
  $("buy-room-select").disabled = !free;
  if (!data.rooms.length) return "교실에 먼저 참여해요.";
  return free ? null : "내 교실마다 이미 있어요.";
}

// 사기 요청 몸: 교실 상품은 고른 교실, 동물은 고른 털색, 나머지는 상품만
export function buyBody(item) {
  if (isRoomItem(item)) return { item_id: item.id, project_id: Number($("buy-room-select").value) };
  return isPet(item) ? { item_id: item.id, variant: chosen.variant } : { item_id: item.id };
}

// 확인 창을 새로 열 때: 털색은 첫 것부터
export function forgetRoomChoice() {
  chosen.itemId = null;
}

// 산 교실을 '이미 있어요' 로 (확인 창을 다시 채우기 전에)
export function markRoomBought(item, data, result) {
  data.in_rooms[item.id] = [...(data.in_rooms[item.id] || []), result.project_id];
}

// 산 뒤 '교실에 가 보기'. 가구·동물이 가득하면 넣어 둔 채로 들어왔다고 알린다
export function afterRoomBuy(result) {
  $("buy-visit").href = `/p/${result.project_id}`;
  $("buy-visit").hidden = false;
  return result.placed ? `${result.paid}코인에 샀어요! 교실에 놓았어요.`
    : `${result.paid}코인에 샀어요! 자리가 가득해 넣어 둔 채로 들어왔어요 (교실 꾸미기에서 꺼내요).`;
}
