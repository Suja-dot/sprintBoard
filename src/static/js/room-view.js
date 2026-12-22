// 교실 치장 그리기 (2026-12-10 3단계, F40~F44): 가구 한 점·동물 한 마리·손에 드는 것을 픽셀 SVG 로.
// 쉼터(lounge.js)·동물(pets.js)·교실 꾸미기 창(decor.js)·매점 미리보기(shop.js)가 같은 그림을 쓴다.
// 교실 물건 묶음·한 줄(decorSection·decorRow)과 넣어 두기·꺼내 놓기(runRoomToggle)는 꾸미기 창과 내 캐릭터 '교실' 탭(6차 F71)이 함께 쓴다.
// 그림 지도와 색은 room-art.js, 그리는 도우미는 character.js 의 것(CSSOM 으로만 크기를 넣는다)을 쓴다.

import { api, el, formatTime, showError, toast } from "./api.js";
import { group, mapRects, pixelSvg } from "./character.js";
import { COATS, FURNITURE, HAMSTER_MINI, PET_COLORS, PETS, PROPS, ROOM_COLORS } from "./room-art.js";

const GLOW = "Z";  // 순록 코: 따로 그려 CSS 가 반짝이게
const GLOW_OFF = { [GLOW]: "n" };
const FRAME_NAMES = ["a", "b"];

function placed(rows, colors, className, [x, y]) {
  const node = group(className, mapRects(rows, colors));
  node.setAttribute("transform", `translate(${x} ${y})`);
  return node;
}

// 두 프레임(a·b)을 같은 자리에 겹친다. CSS 가 번갈아 보인다
function framePair(frames, colors, prefix, at) {
  return frames.map((rows, index) => placed(rows, colors, `${prefix}-${FRAME_NAMES[index]}`, at));
}

export function coatColors(kind, variant) {
  const coats = COATS[kind] || {};
  return { ...PET_COLORS, ...(coats[variant] || Object.values(coats)[0] || {}) };
}

// 케이지 안 햄스터(작은 그림): 쳇바퀴 속 달리기 두 프레임, 바닥의 앉기·볼 부풀리기·자기. 케이지의 ham-* 클래스가 고른다
function cageHamster(cage) {
  const colors = coatColors("hamster");
  const run = framePair(HAMSTER_MINI.run, colors, "ham-run room-frame", cage.runAt);
  const still = ["sit", "puff", "sleep"].map((pose) => placed(HAMSTER_MINI[pose][0], colors, `ham-${pose}`, cage.floorAt));
  return [...run, ...still];
}

// 방향에 따른 가구 모양 (8차 F92): 앞이면 그 그림, 옆이면 side 그림. 왼쪽 보기는 같은 그림을 CSS 로 뒤집으므로
// 앉는 자리·올라가는 자리 점의 x 만 거울로 바꿔 둔다(그림 너비 − 1 − x). turned: true 면 점이 [x, y]
// (앞모습 그림도 옆모습을 side 로 품고 있으므로 돌린 모양인지는 turned 로 가린다)
export function furnitureShape(id, facing = "front") {
  const art = FURNITURE[id];
  if (!art?.side || facing === "front") return art;
  const width = art.side.rows[0].length;
  const flip = ([x, y]) => (facing === "left" ? [width - 1 - x, y] : [x, y]);
  return { ...art.side, turned: true, seats: (art.side.seats || []).map(flip),
    perches: (art.side.perches || []).map(flip) };
}

// 가구·어항 한 점. hamster: 햄스터가 놓였으면 케이지 안에 그린다. facing: 옆모습이면 side 그림(움직임 없음)
export function drawFurniture(id, { hamster = false, facing = "front" } = {}) {
  if (!FURNITURE[id]) return null;
  const art = furnitureShape(id, facing);
  const useOnly = art.anim?.use ? " room-use" : "";  // 누가 쓸 때만 움직이는 가구 (room.css)
  const svg = pixelSvg(art.rows, `room-art room-${id}${useOnly}`, art.anim?.top || 0);
  svg.append(...mapRects(art.rows, ROOM_COLORS));
  if (art.anim) svg.append(...framePair(art.anim.frames, ROOM_COLORS, "room-frame", art.anim.at));
  if (art.fish) {
    svg.append(...art.fish.map((fish, index) => placed(fish.rows, ROOM_COLORS, `room-frame-${FRAME_NAMES[index]}`,
      fish.at)));
  }
  if (art.wheel) {
    svg.append(...framePair(art.wheel.frames, ROOM_COLORS, "wheel-frame", art.wheel.at));
    if (hamster) svg.append(...cageHamster(art));
  }
  return svg;
}

export function petPoses(kind) {
  return PETS[kind] || {};
}

// 동물 한 마리 (오른쪽을 본다). 자세에 두 프레임이 있으면 CSS 가 번갈아 보인다(.two-frames)
export function drawPet(kind, variant, pose) {
  const poses = petPoses(kind);
  const frames = poses[pose] || poses.sit || poses.stand || Object.values(poses)[0];
  const colors = coatColors(kind, variant);
  const svg = pixelSvg(frames[0], `pet-art pet-${kind} pose-${pose}${frames.length > 1 ? " two-frames" : ""}`);
  frames.forEach((rows, index) => {
    svg.append(group(`pet-frame-${FRAME_NAMES[index]}`, mapRects(rows, colors, GLOW_OFF)));
    if (rows.some((row) => row.includes(GLOW))) {
      const glow = rows.map((row) => row.replace(/[^Z]/g, "."));
      svg.append(group(`pet-glow pet-frame-${FRAME_NAMES[index]}`, mapRects(glow, colors)));
    }
  });
  return svg;
}

export function drawProp(kind) {
  const rows = PROPS[kind];
  const svg = pixelSvg(rows, `room-prop prop-${kind}`);
  svg.append(...mapRects(rows, { ...ROOM_COLORS, ...PET_COLORS }));
  return svg;
}

// 애완동물 상품 id → 동물 종 (금붕어는 어항이라 가구처럼 그린다). 4차(F54)부터 동물은 사람 것이다
export const PET_OF_ITEM = { cat: "cat", dog: "dog", hamster: "hamster", pet_reindeer: "reindeer", rabbit: "rabbit",
  parrot: "parrot", lamb: "lamb", turtle: "turtle", hedgehog: "hedgehog" };
const SURFACE_SLOTS = new Set(["floor", "wall", "rug"]);

// 바닥재·벽지·러그의 CSS 클래스 (room.css): 상품 id 의 _ 를 - 로 (floor_wood → floor-wood)
export function decorClass(itemId) {
  return itemId.replaceAll("_", "-");
}

// 매점·꾸미기 창의 작은 그림: 동물은 앉은(순록은 선) 모습, 가구는 그 가구, 바닥과 벽은 무늬 견본
export function drawRoomItem(itemId, slot, variant = null) {
  const kind = PET_OF_ITEM[itemId];
  if (kind) return drawPet(kind, variant, petPoses(kind).sit ? "sit" : "stand");
  if (SURFACE_SLOTS.has(slot)) {
    const swatch = document.createElement("span");
    swatch.className = `room-swatch swatch-${slot} ${decorClass(itemId)}`;
    swatch.setAttribute("aria-hidden", "true");
    return swatch;
  }
  return drawFurniture(itemId);
}

// 매점 교실 칸·교실 꾸미기 창의 소제목 (F40 → 8차 F91): 가구·바닥(바닥재·러그)·벽(벽지)·장식(크리스마스 가구).
// 애완동물은 4차(F54)부터 따로
export const ROOM_SECTIONS = [["furniture", "가구"], ["floor", "바닥"], ["wall", "벽"], ["deco", "장식"]];

export function roomSection(item) {
  if (item.slot === "wall") return "wall";
  if (SURFACE_SLOTS.has(item.slot)) return "floor";
  return item.season ? "deco" : "furniture";
}

// 털색 견본 단추의 색 칸 (CSSOM 으로 --coat)
function coatChip(itemId, variant) {
  const chip = document.createElement("span");
  chip.className = "coat-chip";
  chip.setAttribute("aria-hidden", "true");
  const color = COATS[PET_OF_ITEM[itemId]]?.[variant]?.F;
  if (color) chip.style.setProperty("--coat", color);
  return chip;
}

// 털색 하나를 고르는 단추 (매점 사기 창·꾸미기 창)
export function coatButton(itemId, choice, { pressed, disabled = false, onclick }) {
  return el("button", {
    class: "coat-btn", type: "button", title: choice.label, "aria-pressed": String(pressed), disabled, onclick,
  }, coatChip(itemId, choice.id), el("span", { class: "sr-only", text: choice.label }));
}

// --- 교실 물건 한 줄 (꾸미기 창·내 캐릭터 '교실' 탭) ---------------------------------------------
// 넣어 두기·꺼내 놓기: 오류 칸을 비우고 바꾼 뒤 알리고 reload() 로 다시 받는다. 실패는 오류 칸에
export async function runRoomToggle(projectId, item, { errorBox, reload }) {
  errorBox.textContent = "";
  try {
    await api(`/api/projects/${projectId}/room/${encodeURIComponent(item.item_id)}`, {
      method: "PATCH", body: { placed: !item.placed },
    });
    toast(`${item.label}을(를) ${item.placed ? "넣어 뒀어요" : "꺼내 놓았어요"}.`);
    await reload();
  } catch (error) {
    showError(errorBox, error);
  }
}

// 물건 묶음 하나: 머리(소제목, 교실 이름과 링크 등) 아래에 물건 줄들
export function decorSection(label, head, items, onToggle) {
  return el("section", { class: "decor-section", "aria-label": label }, head,
    el("ul", { class: "decor-items" }, ...items.map((item) => decorRow(item, onToggle))));
}

// 그림·이름·산 사람·날짜·놓임/넣어 둠, 바꿀 수 있으면 단추(onToggle(item))
export function decorRow(item, onToggle) {
  const button = item.can_manage
    ? el("button", { class: "btn btn-small", type: "button", onclick: () => onToggle(item) },
      item.placed ? "넣어 두기" : "꺼내 놓기")
    : null;
  return el("li", { class: `decor-item${item.placed ? "" : " stored"}` },
    el("span", { class: "decor-art" }, drawRoomItem(item.item_id, item.slot, item.variant)),
    el("span", { class: "decor-text" },
      el("strong", { text: item.label }),
      el("span", { class: "hint", text: `${item.bought_by.name} · ${formatTime(item.bought_at)}` }),
      el("span", { class: `decor-state${item.placed ? " on" : ""}`, text: item.placed ? "놓임" : "넣어 둠" })),
    el("span", { class: "decor-actions" }, button));
}
