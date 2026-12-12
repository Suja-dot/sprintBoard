// 상품 그림 (F35·F37·F38): 꾸미기 옷장·책상 칸과 매점 진열대 카드가 같은 그림을 쓴다.
// 입는 것은 내 캐릭터가 입은 모습, 걸음 자국은 자국 셋, 책상 것은 그 물건(책상 색은 상판 조각).
// 매점 가게 그림(4차 F52·F53·5차 F58·F59): 뒤 선반 상품 줄·매대·설비, 진열대 탭 아이콘, 걸음 자국 카드의 걷는 미리보기.

import { el } from "./api.js";
import {
  drawCharacter, drawDeskItem, drawMonitor, drawTrailSprite, group, mapRects, NONE, pixelSvg,
} from "./character.js";
import { EFFECTS } from "./look-art.js";
import { remPx, stepTo } from "./walk.js";

const TRAIL_SAMPLE = 3;

const noArt = () => el("span", { class: "art-none", text: "—" });

export function trailSample(kind, count = TRAIL_SAMPLE) {
  if (kind === NONE) return noArt();
  return el("span", { class: "trail-sample", "aria-hidden": "true" },
    ...Array.from({ length: count }, () => el("span", { class: `trail-mark trail-${kind}` }, drawTrailSprite(kind))));
}

// 입는 것: 모자는 얼굴, 일할 때만 보이는 이펙트(음표)는 앉아서 일하는 모습, 나머지는 서 있는 앞모습
export function wearArt(slot, value, character) {
  if (slot === "trail") return trailSample(value);
  const pose = slot === "hat" ? "face" : (EFFECTS[value]?.workingOnly ? "sitting" : "front");
  return drawCharacter({ ...character, look: { ...character.look, [slot]: value } }, pose);
}

export function deskArt(slot, value) {
  if (slot === "desk_color") return el("span", { class: `desk-swatch desk-top desk-color-${value}`, "aria-hidden": "true" });
  if (slot === "monitor") return drawMonitor(true, value);
  return drawDeskItem(value) || noArt();
}

// --- 매점 앞 테이블과 의자 (4차 F56, shop-people.js) ------------------------------------------------
// 옆에서 본 작은 탁자(위에 컵라면·우유갑)와 등받이 의자. 칸 크기는 복도 캐릭터와 같아(CSS --shop-cell)
// 앉은 사람의 무릎·손 높이에 의자 앉는 판·탁자 윗면이 맞는다. 의자는 등받이가 왼쪽(오른쪽을 보고 앉는다).
const TABLE_COLORS = { O: "#3b2f3a", T: "#d9a066", t: "#b07a48", R: "#ff6f91", W: "#ffffff", B: "#7cc4ff" };
const TABLE_ROWS = [
  "...OOOO..OOO..",
  "...ORRO..OBO..",
  "...OWWO..OBO..",
  "OOOOOOOOOOOOOO",
  "OTTTTTTTTTTTTO",
  "OOOOOOOOOOOOOO",
  "......OtO.....",
  "......OtO.....",
  "......OtO.....",
  "....OOOOOOO...",
];
const CHAIR_ROWS = [
  "OO.....",
  "OtO....",
  "OtO....",
  "OtO....",
  "OtO....",
  "OtO....",
  "OtO....",
  "OOOOOOO",
  "OTTTTTO",
  "OOOOOOO",
  ".O...O.",
];

function furniture(rows, className) {
  const svg = pixelSvg(rows, className);
  svg.append(...mapRects(rows, TABLE_COLORS));
  return svg;
}

export function drawShopTable() {
  return furniture(TABLE_ROWS, "shop-table-art");
}

export function drawShopChair() {
  return furniture(CHAIR_ROWS, "shop-chair-art");
}

// --- 걸음 자국 미리보기 (4차 F53) ------------------------------------------------------------------
// 매점 카드·확인 창: 그 자국을 신은 작은 내 캐릭터가 칸 안을 왼쪽에서 오른쪽으로 걸으며 실제 자국(walk.js)을
// 찍기를 되풀이한다. 칸이 화면에 보일 때만 걷는다. 움직임 줄이기면 자국 다섯 개 옆에 멈춰 선 그림
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const STILL_MARKS = 5;
const PREVIEW_SPEED_REM = 2.4;
const PREVIEW_PAUSE_MS = 500;
const PREVIEW_EDGE_REM = 1.5;   // 칸 밖에서 들어와 칸 밖으로 나간다
const PREVIEW_FLOOR = 0.86;     // 발밑 높이 (칸 높이에 대한 비율)
const PREVIEW_MARKS = 24;       // 한 번 건너는 동안 남는 자국 수 상한
const previews = new WeakMap();  // 칸 → { walker, visible, running }
const watched = new Set();  // 지켜보는 칸: 진열대를 다시 그려 떼어진 칸은 한 번도 안 보였어도 놓아 준다
const watcher = "IntersectionObserver" in window ? new IntersectionObserver(onPreviewSeen) : null;
const pause = (ms) => new Promise((resolve) => {
  setTimeout(resolve, ms);
});

function onPreviewSeen(entries) {
  for (const entry of entries) {
    const state = previews.get(entry.target);
    if (!state) continue;
    if (!entry.target.isConnected) {
      watcher.unobserve(entry.target);
      watched.delete(entry.target);
      continue;
    }
    state.visible = entry.isIntersecting;
    if (state.visible) walkAcross(entry.target, state);
    else state.walker.getAnimations().forEach((animation) => animation.cancel());
  }
}

function forgetDetached() {
  for (const stage of watched) {
    if (stage.isConnected) continue;
    watcher.unobserve(stage);
    watched.delete(stage);
  }
}

async function walkAcross(stage, state) {
  if (state.running) return;
  state.running = true;
  try {
    while (state.visible && stage.isConnected) {
      const y = stage.clientHeight * PREVIEW_FLOOR;
      const edge = remPx() * PREVIEW_EDGE_REM;
      const width = stage.clientWidth + edge * 2;
      // 5차 F64: 복도 자국(0.6초)으로는 발밑에 가려 거의 안 보여서, 칸을 건너는 동안 자국 줄을 남긴다
      const trail = { lifeMs: (width / (PREVIEW_SPEED_REM * remPx())) * 1000 + PREVIEW_PAUSE_MS, max: PREVIEW_MARKS };
      if (!(await stepTo(state.walker, { x: -edge, y }, { x: stage.clientWidth + edge, y }, PREVIEW_SPEED_REM,
        trail))) break;
      await pause(PREVIEW_PAUSE_MS);
    }
  } finally {
    state.running = false;
  }
}

export function trailPreview(kind, character) {
  if (kind === NONE) return noArt();
  const look = { ...character, look: { ...character.look, trail: kind } };
  if (reducedMotion.matches || !watcher) {
    return el("span", { class: "trail-still", "aria-hidden": "true" }, trailSample(kind, STILL_MARKS),
      drawCharacter(look, "standing-side"));
  }
  const walker = el("span", { class: "trail-walker" }, drawCharacter(look, "walking-side"));
  const stage = el("span", { class: "trail-stage", "aria-hidden": "true" }, walker);
  // 5차 F64: 바로 부르면 같은 진열대를 그리는 중이라 아직 붙지 않은 앞 카드들까지 놓아 버려 마지막 카드만 걸었다.
  // 지금 그리는 일이 끝난 뒤(새 카드는 붙고 옛 카드는 떼어진 때)에 정리한다
  queueMicrotask(forgetDetached);
  previews.set(stage, { walker, visible: false, running: false });
  watched.add(stage);
  watcher.observe(stage);
  return stage;
}

// --- 매점 가게 (4차 F52·5차 F58): 뒤 선반 상품 줄·매대 -------------------------------------------------------
const SHOP_COLORS = {
  O: "#3b2f3a", W: "#ffffff", y: "#ffd66b", k: "#e0453a", R: "#e0453a", u: "#d6eefc", Y: "#ffd84a",
  G: "#4fbf7a", K: "#2b3a2f", p: "#ff8fab", h: "#e0a46a", H: "#8e5a33", e: "#ff8fab", f: "#ffffff",
};

// 진열장 상품 (8×10 칸, 아래가 선반에 닿는다). C 봉지 색, a 병 속 색, L 상표 색, b 우유갑 색
const SNACK_ROWS = {
  chips: [".OOOOOO.", ".OCCCCO.", "OCCCCCCO", "OCWWWWCO", "OCWyyWCO", "OCWWWWCO", "OCCCCCCO", "OCCCCCCO",
    ".OCCCCO.", ".OOOOOO."],
  drink: ["...OO...", "..OkkO..", "...OO...", "..OaaO..", ".OaaaaO.", ".OLLLLO.", ".OLWWLO.", ".OLLLLO.",
    ".OaaaaO.", ".OOOOOO."],
  ramen: ["........", "........", "OOOOOOOO", "OyyyyyyO", ".OWWWWO.", ".ORRRRO.", ".OWRRWO.", ".OWWWWO.",
    "..OWWO..", "..OOOO.."],
  milk: ["...O....", "..OWO...", ".OWWWO..", "OOOOOOO.", "OWWWWWO.", "ObbbbbO.", "ObWWWbO.", "ObbbbbO.",
    "OWWWWWO.", "OOOOOOO."],
  candy: ["........", ".OOOOOO.", ".OppppO.", "..OOOO..", ".OuuuuO.", "OuRuYuuO", "OuuGuRuO", "OuYuuGuO",
    "OuuuuuuO", ".OOOOOO."],
  kimbap: ["........", "........", "...OO...", "..OWWO..", "..OWWO..", ".OWWWWO.", ".OWWWWO.", "OKKKKKKO",
    "OKKKKKKO", "OOOOOOOO"],
};
// 뒤 벽 선반 두 줄 (5차 F58): [그림, 바꿀 색]. 가운데는 아주머니에 가려 양쪽 끝이 잘 보인다
const SNACK_SHELVES = [
  [["chips", { C: "#ff6f6f" }], ["drink", { a: "#ff9f43", L: "#ffffff" }], ["chips", { C: "#6fb8ff" }],
    ["drink", { a: "#7fd1b9", L: "#ffe27a" }], ["chips", { C: "#ffd84a" }],
    ["drink", { a: "#c7b0f5", L: "#ff8fab" }], ["chips", { C: "#c7b0f5" }], ["drink", { a: "#ff6f6f", L: "#ffffff" }]],
  [["ramen", {}], ["milk", { b: "#6fb8ff" }], ["kimbap", {}], ["candy", {}], ["ramen", {}],
    ["milk", { b: "#ff9fb2" }], ["kimbap", {}], ["candy", {}]],
];

function snack(kind, swap) {
  const rows = SNACK_ROWS[kind];
  const svg = pixelSvg(rows, `shop-goods goods-${kind}`);
  svg.append(...mapRects(rows, { ...SHOP_COLORS, ...swap }));
  return svg;
}

export function snackShelves() {
  return SNACK_SHELVES.map((shelf) => el("span", { class: "snack-row" },
    ...shelf.map(([kind, swap]) => snack(kind, swap))));
}

// 매대 (5차 F58, 44×10 칸 = 창 너비 전체·창 높이의 40%): 창 아랫부분을 가로지르는 나무 매대. 앞으로 기운 진열 칸 셋(과자 봉지·사탕 병과 초코바·음료 병),
// 칸마다 가격표. 아주머니는 이 매대 뒤(창 안쪽)에 서서 가슴 위만 보인다
const COUNTER_ROWS = [
  "......OOOO........RRRR..cc.....OO....OO.....",
  "..OOOOssssOOOO...uRuYuu.kk.cc..aa.OO.vv.OO..",
  "..rrrrsWWsYYYY...uuGuRu.cc.kk..WW.mm.WW.aa..",
  ".OOOOOOOOOOOOO..OOOOOOOOOOOOO.OOOOOOOOOOOOO.",
  ".ObbbbWRWbbbbO..ObbbbWRWbbbbO.ObbbbWRWbbbbO.",
  ".ObbbbWWWbbbbO..ObbbbWWWbbbbO.ObbbbWWWbbbbO.",
  ".OBBBBBBBBBBBO..OBBBBBBBBBBBO.OBBBBBBBBBBBO.",
  "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
  "hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh",
  "HHHHHOHHHHHHHHHHOHHHHHHHHHHOHHHHHHHHHHOHHHHH",
];
const COUNTER_COLORS = { r: "#ff6f6f", s: "#6fb8ff", c: "#7a4a2a", a: "#ff9f43", m: "#7fd1b9", v: "#c7b0f5",
  b: "#ffe3b8", B: "#e8b57a" };

export function drawCounter() {
  const svg = pixelSvg(COUNTER_ROWS, "shop-counter-art");
  svg.append(...mapRects(COUNTER_ROWS, { ...SHOP_COLORS, ...COUNTER_COLORS }));
  return svg;
}

// --- 매점 설비 (5차 F59): 자판기·분리수거 통·전자레인지 장. 장식이라 누를 수 없다 ----------------------
// 깜박이는 불(자판기 단추·전자레인지 숫자)은 두 그룹을 CSS frame-a·frame-b 로 번갈아 보인다
const VENDING_ROWS = [
  "OOOOOOOOOOOOOOOO",
  "ODDWWWWWWWWDDDDO",
  "ODDDDDDDDDDDDDDO",
  "ORRRRRRRRRRRRRRO",
  "OOOOOOOOOOOOOOOO",
  "OOWauWmuWvOODDOO",
  "OOaaummuvvOOggOO",
  "OOaaummuvvOOggOO",
  "OODDDDDDDDOODDOO",
  "OOuuuuuuuuOODDOO",
  "OOWsuWYuWaOOggOO",
  "OOssuYYuaaOOggOO",
  "OOssuYYuaaOODDOO",
  "OODDDDDDDDOODDOO",
  "OOuuuuuuuuOOggOO",
  "OOWmuWvuWYOOggOO",
  "OOmmuvvuYYOODDOO",
  "OOmmuvvuYYOODDOO",
  "OODDDDDDDDOOOOOO",
  "OOuuuuuuuuOODDOO",
  "OOOOOOOOOOOOOOOO",
  "ORRRRRRRRRRRRRRO",
  "ORRRRRRRRRRRRRRO",
  "ORROOOOOOOOOORRO",
  "ORRODDDDDDDDORRO",
  "ORROKKKKKKKKORRO",
  "ORROOOOOOOOOORRO",
  "ORRRRRRRRRRRRRRO",
  "ORRRRRRRRRRRRRRO",
  "OOOOOOOOOOOOOOOO",
];
const VENDING_LIGHT_A = [
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "............LL..",
  "............LL..",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "............LL..",
  "............LL..",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
];
const VENDING_LIGHT_B = [
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "............LL..",
  "............LL..",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
  "................",
];
const VENDING_COLORS = { D: "#a8323a", g: "#7a5a5a", L: "#ffe27a", a: "#ff9f43", m: "#7fd1b9", v: "#c7b0f5",
  s: "#6fb8ff" };
const BIN_ROWS = [
  "OOOOOOOOO.OOOOOOOOO.OOOOOOOOO",
  "OeeeeeeeO.OYYYYYYYO.OsssssssO",
  "OOOOOOOOO.OOOOOOOOO.OOOOOOOOO",
  ".OwwwwwO...OwwwwwO...OwwwwwO.",
  ".OwwwwwO...OwwwwwO...OwwwwwO.",
  ".OwwwwwO...OwwOwwO...OwwwwwO.",
  ".OweeewO...OwuuuwO...OwssswO.",
  ".OweOewO...OwuuuwO...OwsWswO.",
  ".OweeewO...OwWWWwO...OwssswO.",
  ".OwwwwwO...OwuuuwO...OwssswO.",
  ".OwwwwwO...OwuuuwO...OwwwwwO.",
  ".OwwwwwO...OwwwwwO...OwwwwwO.",
  ".OwwwwwO...OwwwwwO...OwwwwwO.",
  ".OOOOOOO...OOOOOOO...OOOOOOO.",
];
const BIN_COLORS = { e: "#a9a4b0", w: "#f4f1f6", s: "#6fb8ff" };
const MICROWAVE_ROWS = [
  ".OOOOOOOOOOOOOOOO.",
  ".OOOOOOOOOOOwwwwO.",
  ".OOWWWKKKKKOwgggO.",
  ".OOKKKKKKKKOwgggO.",
  ".OOKKKKKKKKOwwwwO.",
  ".OOKKKKKKKKOwOwOO.",
  ".OOKKKKKKKKOwwwwO.",
  ".OOOOOOOOOOOwOwOO.",
  ".OOOOOOOOOOOOOOOO.",
  "OOOOOOOOOOOOOOOOOO",
  "OHHHHHHHHHHHHHHHHO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhOhOhOhhhhhO",
  "OhhhhhhOhOhOhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OhhhhhhhhOhhhhhhhO",
  "OOOOOOOOOOOOOOOOOO",
];
const MICROWAVE_DIGIT_A = [
  "..................",
  "..................",
  ".............L.L..",
  ".............L.L..",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
];
const MICROWAVE_DIGIT_B = [
  "..................",
  "..................",
  "..............L...",
  "..............L...",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
  "..................",
];
const MICROWAVE_COLORS = { w: "#e9e4ee", g: "#3f5a46", L: "#9dff8a" };

function propArt(rows, className, colors, frames = []) {
  const svg = pixelSvg(rows, `shop-prop-art ${className}`);
  const palette = { ...SHOP_COLORS, ...colors };
  svg.append(...mapRects(rows, palette));
  frames.forEach((frame, index) => svg.append(group(`prop-light prop-light-${index ? "b" : "a"}`,
    mapRects(frame, palette))));
  return svg;
}

// 설비 셋: { microwave, vending, bins } 그림. 자리 순서는 계단 — 전자레인지 장 — 가게 — 자판기 — 휴지통
export function shopProps() {
  return {
    microwave: propArt(MICROWAVE_ROWS, "prop-microwave", MICROWAVE_COLORS, [MICROWAVE_DIGIT_A, MICROWAVE_DIGIT_B]),
    vending: propArt(VENDING_ROWS, "prop-vending", VENDING_COLORS, [VENDING_LIGHT_A, VENDING_LIGHT_B]),
    bins: propArt(BIN_ROWS, "prop-bins", BIN_COLORS),
  };
}

// --- 진열대 탭 아이콘 (4차 F53, 16×16) ---------------------------------------------------------------
// 옷·모자·이펙트·자국·책상·애완동물·교실. A 채우는 색, B 둘째 색, W 흰색
const BLANK_ROW = "................";
const TAB_ICON_ROWS = {
  outfit: [BLANK_ROW, "....OOO..OOO....", "...OAAAOOAAAO...", "..OAAAAAAAAAAO..", ".OAAAAAAAAAAAAO.",
    "OAAAAAAAAAAAAAAO", "OAAOAAAAAAAAOAAO", ".OO.OAAAAAAO.OO.", "....OAAAAAAO....", "....OAAAAAAO....",
    "....OAAAAAAO....", "....OAAAAAAO....", "....OAAAAAAO....", "....OOOOOOOO....", BLANK_ROW, BLANK_ROW],
  hat: [BLANK_ROW, BLANK_ROW, BLANK_ROW, BLANK_ROW, "......OOOO......", "....OOAAAAOO....", "...OAAAAAAAAO...",
    "..OAAAAWWAAAAO..", "..OAAAAAAAAAAO..", "..OAAAAAAAAAAO..", "..OOOOOOOOOOOOOO", "..........OAAAAO",
    "..........OOOOOO", BLANK_ROW, BLANK_ROW, BLANK_ROW],
  effect: [BLANK_ROW, ".......O........", "......OAO.......", "......OAO.......", ".....OAAAO......",
    "..OOOAAAAAOOO...", "...OAAAAAAAO....", ".....OAAAO......", "......OAO.......", "......OAO.......",
    ".......O....O...", "...........OAO..", "..O.........O...", ".OAO............", "..O.............", BLANK_ROW],
  trail: [BLANK_ROW, "..........OOO...", ".........OAAAO..", ".........OAAAO..", ".........OAAAO..",
    "..........OOO...", "..........OAO...", "...OOO....OOO...", "..OAAAO.........", "..OAAAO.........",
    "..OAAAO.........", "...OOO..........", "...OAO..........", "...OOO..........", BLANK_ROW, BLANK_ROW],
  desk: [BLANK_ROW, "..OOOOOOOOOOOO..", "..OAAAAAAAAAAO..", "..OAWAAAAAAAAO..", "..OAAAAAAAAAAO..",
    "..OAAAAAAAAAAO..", "..OOOOOOOOOOOO..", "......OOOO......", ".....OOOOOO.....", "OOOOOOOOOOOOOOOO",
    "OBBBBBBBBBBBBBBO", "OOOOOOOOOOOOOOOO", ".OB..........BO.", ".OB..........BO.", ".OO..........OO.", BLANK_ROW],
  pet: [BLANK_ROW, "...OO....OO.....", "..OAAO..OAAO....", "..OAAO..OAAO....", "OO.OO....OO..OO.",
    "OAAO........OAAO", "OAAO..OOOO..OAAO", ".OO..OAAAAO..OO.", "....OAAAAAAO....", "...OAAAAAAAAO...",
    "...OAAAAAAAAO...", "...OAAAAAAAAO...", "....OAAOOAAO....", ".....OO..OO.....", BLANK_ROW, BLANK_ROW],
  room: [".......OO.......", "......OAAO......", ".....OAAAAO.....", "....OAAAAAAO....", "...OAAAAAAAAO...",
    "..OAAAAAAAAAAO..", ".OAAAAAAAAAAAAO.", "OOOOOOOOOOOOOOOO", ".OBBBBBBBBBBBBO.", ".OBWWBBBBBBWWBO.",
    ".OBWWBBOOBBWWBO.", ".OBBBBOAAOBBBBO.", ".OBBBBOAAOBBBBO.", ".OBBBBOAAOBBBBO.", ".OOOOOOOOOOOOOO.", BLANK_ROW],
};
const TAB_ICON_COLORS = {
  outfit: { A: "#8fc7ff" },
  hat: { A: "#ff8fab", W: "#ffffff" },
  effect: { A: "#ffe27a" },
  trail: { A: "#c7b0f5" },
  desk: { A: "#8fc7ff", W: "#ffffff", B: "#c98b55" },
  pet: { A: "#f7b267" },
  room: { A: "#ff8fab", B: "#ffe9c7", W: "#8fc7ff" },
};

export function tabIcon(key) {
  const rows = TAB_ICON_ROWS[key];
  const svg = pixelSvg(rows, "tab-icon");
  svg.append(...mapRects(rows, { O: SHOP_COLORS.O, ...TAB_ICON_COLORS[key] }));
  return svg;
}
