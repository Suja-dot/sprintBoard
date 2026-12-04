// 8비트 도트 캐릭터 (F21). 16×22 칸 픽셀 지도를 겹쳐 칠하고, 같은 색이 이어진 칸은 rect 하나로 합쳐 SVG 로 그린다.
// 자세: "sitting"(앞모습, 노트북 앞) · "standing"(뒷모습, 보드를 봄) · "face"(얼굴만). 색은 서버가 #rrggbb 로 검사한 값.
//
// 자세 "carrying"(F22): 앞모습으로 두 팔을 들어 머리 위에 포스트잇을 들고 걷는다(다리 2프레임).
// 지도 글자: . 빈칸  O 테두리  F 얼굴 바탕(사람=피부, 동물=털)  S 피부  H 머리·털  C 옷  E 눈  B 볼
//           M 주둥이(피부색)  P 다리  L 노트북 뚜껑  K 노트북 바닥  R 리본·하트  A 모자  D 헤드셋  W 흰색  Y 포스트잇

const SVG_NS = "http://www.w3.org/2000/svg";
const GRID_W = 16;
const GRID_H = 22;
const FACE_ROWS = 12;
const PHOTO_CELLS = 16;
const FIXED_COLORS = {
  O: "#3b2f3a", E: "#2b2230", B: "#ff9fb2", P: "#5b4a5e", L: "#dfe6ee", K: "#a9b4c2",
  R: "#ff6f91", A: "#e5627f", D: "#6b7280", W: "#ffffff", Y: "#fff0a0",
};

const layer = (y, rows) => ({ y, rows });

const HEAD_FRONT = layer(3, [
  "....OOOOOOOO....",
  "...OFFFFFFFFO...",
  "..OFFFFFFFFFFO..",
  "..OFFFFFFFFFFO..",
  "..OFFEFFFFEFFO..",
  "..OFBFFFFFFBFO..",
  "..OFFFFOOFFFFO..",
  "...OFFFFFFFFO...",
  "....OOOOOOOO....",
]);
const MUZZLE = layer(8, [
  "......MMMM......",
  "......MEEM......",
  ".......MM.......",
]);
const HEAD_BACK = layer(3, [
  "....OOOOOOOO....",
  "...OHHHHHHHHO...",
  "..OHHHHHHHHHHO..",
  "..OHHHHHHHHHHO..",
  "..OHHHHHHHHHHO..",
  "..OHHHHHHHHHHO..",
  "..OHHHHHHHHHHO..",
  "...OHHHHHHHHO...",
  "....OOOOOOOO....",
]);
const HEAD_OUTLINE = layer(3, HEAD_FRONT.rows.map((row) => row.replace(/[^O]/g, ".")));

const HAIR_SHORT = layer(3, [
  "....OOOOOOOO....",
  "...OHHHHHHHHO...",
  "..OHHHHHHHHHHO..",
  "..OHH......HHO..",
  "..OH........HO..",
]);
const HAIR = {
  short: { front: [HAIR_SHORT], back: [] },
  bob: {
    front: [HAIR_SHORT, layer(8, ["..OH........HO..", "..OH........HO..", "..OH........HO..", "..OO........OO.."])],
    back: [layer(9, ["..OHHHHHHHHHHO..", "..OHHHHHHHHHHO..", "..OOOOOOOOOOOO.."])],
  },
  curly: {
    front: [layer(2, [
      "..OO.OO..OO.OO..",
      ".OHHOHHOOHHOHHO.",
      ".OHHHHHHHHHHHHO.",
      ".OHHHHHHHHHHHHO.",
      ".OHH........HHO.",
      ".OH..........HO.",
    ])],
    back: [layer(2, ["..OO.OO..OO.OO..", ".OHHOHHOOHHOHHO.", ".OHHHHHHHHHHHHO."])],
  },
  bun: {
    front: [HAIR_SHORT, layer(1, ["......OOOO......", ".....OHHHHO....."])],
    back: [layer(1, ["......OOOO......", ".....OHHHHO....."])],
  },
  none: { front: [], back: [] },
};

// 귀: 뒤(머리 전에) 그리는 것과 앞(머리 뒤에) 그리는 것(강아지 처진 귀)
const EARS = {
  cat: { behind: layer(1, [
    "..OO........OO..",
    "..OHO......OHO..",
    "..OHBO....OBHO..",
    "..OHHO....OHHO..",
  ]) },
  bear: { behind: layer(2, [
    ".OOO........OOO.",
    "OHHHO......OHHHO",
    "OHBHO......OHBHO",
    ".OOO........OOO.",
  ]) },
  rabbit: { behind: layer(0, [
    "....OO....OO....",
    "...OHHO..OHHO...",
    "...OHBO..OBHO...",
    "...OHBO..OBHO...",
  ]) },
  dog: { front: layer(4, [
    ".OO..........OO.",
    "OHHO........OHHO",
    "OHHO........OHHO",
    "OHHO........OHHO",
    ".OO..........OO.",
  ]) },
};

const ACCESSORY = {
  glasses: { front: layer(6, ["....OOO..OOO....", "...OWEWOOWEWO...", "....OOO..OOO...."]) },
  ribbon: {
    front: layer(3, ["..........RR.RR.", "...........RRR..", "..........RR.RR."]),
    back: layer(4, [".....RR..RR.....", "......RRRR......", ".....RR..RR....."]),
  },
  hat: {
    front: layer(1, [".......OO.......", "....OOOOOOOO....", "...OAAAAAAAAO...", "..OAAAAAAAAAAO.."]),
  },
  headset: {
    front: layer(3, [
      "....DDDDDDDD....", "...D........D...", "..D..........D..",
      "..DD........DD..", "..DD........DD..", "..DD........DD..", "...D............",
      "....DDD.........",
    ]),
    back: layer(3, [
      "....DDDDDDDD....", "...D........D...", "..D..........D..",
      "..DD........DD..", "..DD........DD..", "..DD........DD..",
    ]),
  },
};
ACCESSORY.hat.back = ACCESSORY.hat.front;

const BODY_STANDING = layer(12, [
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "..OSCCCCCCCCSO..",
  "...OCCCCCCCCO...",
  "...OOOOOOOOOO...",
  "....OPPOOPPO....",
  "....OPPOOPPO....",
  "...OOOO..OOOO...",
]);
const BODY_SITTING = layer(12, [
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "..OOOOOOOOOOOO..",
  "..OLLLLLLLLLLO..",
  "..OLLLLRRLLLLO..",
  "..OLLLLLLLLLLO..",
  ".OKKKKKKKKKKKKO.",
  ".OOOOOOOOOOOOOO.",
]);
// 타자 치는 두 프레임: 손이 노트북 위에서 번갈아 오르내린다
const HANDS_A = layer(15, [".OSO........OSO."]);
const HANDS_B = layer(15, ["..OSO......OSO.."]);
// 일 들고 가기(F22): 머리 위 포스트잇과 든 손, 머리 양옆으로 올린 팔, 손을 뺀 몸, 걷는 다리 두 프레임
const NOTE_ABOVE = layer(0, [
  ".OOOOOOOOOOOOOO.",
  ".OYYYYYYYYYYYYO.",
  "OSOOOOOOOOOOOOSO",
]);
const ARMS_UP = layer(3, Array(9).fill("OCO..........OCO"));
const BODY_CARRY = layer(12, [
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "...OCCCCCCCCO...",
  "...OOOOOOOOOO...",
]);
const LEGS_A = layer(19, ["....OPPOOPPO....", "....OPPOOOOO....", "...OOOO........."]);
const LEGS_B = layer(19, ["....OPPOOPPO....", "....OOOOOPPO....", ".........OOOO..."]);

const photoCache = new Map();

function blankGrid() {
  return Array.from({ length: GRID_H }, () => Array(GRID_W).fill("."));
}

function paint(grid, piece) {
  if (!piece) return;
  piece.rows.forEach((row, offset) => {
    for (let x = 0; x < GRID_W; x += 1) {
      if (row[x] !== ".") grid[piece.y + offset][x] = row[x];
    }
  });
}

function palette(character) {
  const { skin, hair, outfit } = character.colors;
  const animal = character.species !== "human";
  return { ...FIXED_COLORS, S: skin, H: hair, C: outfit, M: skin, F: animal ? hair : skin };
}

// 같은 줄에서 같은 색이 이어진 칸을 rect 하나로 합친다(요소 수를 줄여 가볍게)
function gridRects(grid, colors) {
  const rects = [];
  for (let y = 0; y < GRID_H; y += 1) {
    let x = 0;
    while (x < GRID_W) {
      const cell = grid[y][x];
      let end = x + 1;
      while (end < GRID_W && grid[y][end] === cell) end += 1;
      if (cell !== "." && colors[cell]) {
        rects.push(svgNode("rect", { x, y, width: end - x, height: 1, fill: colors[cell] }));
      }
      x = end;
    }
  }
  return rects;
}

function svgNode(tag, attrs = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  return node;
}

function group(className, children) {
  const node = svgNode("g", { class: className });
  node.append(...children);
  return node;
}

function headGrid(character, back) {
  const grid = blankGrid();
  const ears = EARS[character.species] || {};
  const hair = HAIR[character.species === "human" ? character.hair_style : "none"] || HAIR.none;
  const extra = ACCESSORY[character.accessory] || {};
  if (back) hair.back.forEach((piece) => paint(grid, piece));
  paint(grid, ears.behind);
  paint(grid, back ? HEAD_BACK : HEAD_FRONT);
  if (!back && character.species !== "human") paint(grid, MUZZLE);
  if (!back) hair.front.forEach((piece) => paint(grid, piece));
  paint(grid, ears.front);
  paint(grid, back ? extra.back : extra.front);
  return grid;
}

// 올린 사진을 PHOTO_CELLS 칸으로 줄여 도트처럼 만든다 (같은 주소면 한 번만)
function pixelatedPhoto(url) {
  if (!photoCache.has(url)) {
    photoCache.set(url, new Promise((resolve) => {
      const image = new Image();
      image.onload = () => {
        const canvas = document.createElement("canvas");
        canvas.width = PHOTO_CELLS;
        canvas.height = PHOTO_CELLS;
        canvas.getContext("2d").drawImage(image, 0, 0, PHOTO_CELLS, PHOTO_CELLS);
        resolve(canvas.toDataURL("image/png"));
      };
      image.onerror = () => resolve(url);
      image.src = url;
    }));
  }
  return photoCache.get(url);
}

function photoFace(character) {
  const image = svgNode("image", { x: 3, y: 4, width: 10, height: 7, preserveAspectRatio: "xMidYMid slice",
    class: "char-photo" });
  pixelatedPhoto(character.photo_url).then((src) => image.setAttribute("href", src));
  const outline = blankGrid();
  paint(outline, HEAD_OUTLINE);
  paint(outline, (EARS[character.species] || {}).front);  // 강아지 처진 귀는 사진 위에 다시
  paint(outline, (ACCESSORY[character.accessory] || {}).front);
  return [image, ...gridRects(outline, palette(character))];
}

function headParts(character, back) {
  const grid = headGrid(character, back);
  if (back || !character.has_photo || !character.photo_url) return gridRects(grid, palette(character));
  return [...gridRects(grid, palette(character)), ...photoFace(character)];
}

// 여러 층을 한 격자에 겹쳐 칠한 뒤 이름 붙은 그룹 하나로
function layerGroup(character, pieces, className) {
  const grid = blankGrid();
  pieces.forEach((piece) => paint(grid, piece));
  return group(className, gridRects(grid, palette(character)));
}

function bodyParts(character, pose) {
  if (pose === "carrying") {
    return [layerGroup(character, [ARMS_UP, BODY_CARRY], "char-body"),
      layerGroup(character, [LEGS_A], "char-frame-a"), layerGroup(character, [LEGS_B], "char-frame-b")];
  }
  const parts = [layerGroup(character, [pose === "standing" ? BODY_STANDING : BODY_SITTING], "char-body")];
  if (pose === "sitting") {
    parts.push(layerGroup(character, [HANDS_A], "char-frame-a"), layerGroup(character, [HANDS_B], "char-frame-b"));
  }
  return parts;
}

export function drawCharacter(character, pose = "sitting", label = "") {
  const height = pose === "face" ? FACE_ROWS : GRID_H;
  const svg = svgNode("svg", { viewBox: `0 0 ${GRID_W} ${height}`, class: `char char-${pose}`, role: "img" });
  if (label) svg.setAttribute("aria-label", label);
  else svg.setAttribute("aria-hidden", "true");
  const head = group("char-head", headParts(character, pose === "standing"));
  if (pose === "face") svg.append(head);
  else svg.append(group("char-all", [...bodyParts(character, pose), head]));
  if (pose === "carrying") svg.append(layerGroup(character, [NOTE_ABOVE], "char-note"));
  return svg;
}

export function miniAvatar(character, name) {
  if (character?.has_photo && character.photo_url) {
    const img = document.createElement("img");
    img.alt = "";
    img.className = "avatar-mini";
    pixelatedPhoto(character.photo_url).then((src) => {
      img.src = src;
    });
    return img;
  }
  const svg = drawCharacter(character, "face");
  svg.classList.add("avatar-mini");
  if (name) svg.setAttribute("aria-hidden", "true");
  return svg;
}
