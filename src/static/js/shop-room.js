// 매점 교실 칸 (2026-12-10 3단계, F40): 교실 상품(애완동물·가구·바닥과 벽·장식)은 내가 참여한 교실 하나를 골라
// 내 코인으로 산다 — 그 교실 공용이 된다. 카드에는 내 교실 중 몇 곳에 있는지, 확인 창에는 교실 고르기(이미 있는
// 교실은 꺼짐)와 털색 견본, 사면 '교실에 가 보기'.

import { byId, el } from "./api.js";
import { coatButton, drawRoomItem, ROOM_SECTIONS, roomSection } from "./room-view.js";

const $ = byId;
export const ROOM_TAB = "room";
// 서버 shop.ROOM_SLOTS 와 같다 (Block 시험이 맞춰 본다)
export const ROOM_SLOTS = new Set(["pet", "furniture", "floor", "wall", "rug"]);
const chosen = { itemId: null, variant: null };

export const isRoomItem = (item) => ROOM_SLOTS.has(item.slot);

export function roomArt(item, variant = item.variants[0]?.id ?? null) {
  return drawRoomItem(item.id, item.slot, variant);
}

export function whereTag(item, data) {
  const count = (data.in_rooms[item.id] || []).length;
  return count ? el("span", { class: "shelf-where", text: `${count}곳에 있음` }) : null;
}

// 교실 칸: 소제목마다 카드
export function roomShelf(items, card) {
  return ROOM_SECTIONS.flatMap(([key, title]) => {
    const mine = items.filter((item) => roomSection(item) === key);
    return mine.length ? [el("h3", { class: "shelf-section", text: title }), ...mine.map(card)] : [];
  });
}

function renderCoats(item, onVariant) {
  $("buy-coats").hidden = !item.variants.length;
  $("buy-coats").replaceChildren(...item.variants.map((choice) => coatButton(item.id, choice, {
    pressed: choice.id === chosen.variant,
    onclick: () => {
      chosen.variant = choice.id;
      renderCoats(item, onVariant);
      onVariant(choice.id);
    },
  })));
}

// 확인 창의 교실 고르기·털색 (교실 상품일 때만). 살 수 없으면 그 까닭을, 살 수 있으면 null
export function fillRoomBuy(item, data, onVariant) {
  const forRoom = isRoomItem(item);
  $("buy-room").hidden = !forRoom;
  $("buy-visit").hidden = true;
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
  if (chosen.itemId !== item.id) {  // 산 뒤 다시 채울 때는 고른 털색을 그대로 둔다
    chosen.itemId = item.id;
    chosen.variant = item.variants[0]?.id ?? null;
  }
  renderCoats(item, onVariant);
  if (!data.rooms.length) return "교실에 먼저 참여해요.";
  return free ? null : "내 교실마다 이미 있어요.";
}

export function roomBuyBody(item) {
  return { item_id: item.id, project_id: Number($("buy-room-select").value), variant: chosen.variant };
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
