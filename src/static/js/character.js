// 8비트 도트 캐릭터 (F21). 16×22 칸 픽셀 지도를 겹쳐 칠하고, 같은 색이 이어진 칸은 rect 하나로 합쳐 SVG 로 그린다.
// 자세: "sitting"(앞모습, 키보드를 침 — 첫 화면·내 캐릭터 미리보기) · "standing"(뒷모습, 보드를 봄)
//       · "front"(앞모습으로 서 있음) · "face"(얼굴만). 색은 서버가 #rrggbb 로 검사한 값.
// 자세 "working": 교실 컴퓨터 책상 너머에 앉아 이쪽을 본다(앞모습). 모니터 뒷면(drawMonitor)이 얼굴 아래를 가리고,
//   하는 일(타자·머리 싸매기·화이팅·생각·졸기)에 따라 팔·눈 층을 바꿔 보인다(책상의 .mood-* 클래스).
// 자세 "walking-side": 옆모습(오른쪽을 봄)으로 걷는다(팔·다리 2프레임). 왼쪽으로 갈 때는 CSS 로 뒤집는다.
// 자세 "walking"·"walking-back": 앞·뒷모습으로 걷는다(다리 2프레임). 위아래로 걸을 때.
//
// 자세 "carrying"(F22): 앞모습으로 두 팔을 들어 머리 위에 포스트잇을 들고 걷는다(다리 2프레임).
// 자세 "carrying-side": 옆모습으로 포스트잇을 앞으로 들고 걷는다.
// 자세 "writing": 뒷모습으로 메모판 앞에 서서 오른팔을 들어 펜으로 끄적인다(팔 2프레임, 머리 앞에 그린다).
// 자세 "standing-side": 옆모습으로 서 있다. 둘이 마주 보고 이야기할 때.
// 자세 "cheer": 앞모습으로 두 팔을 번쩍 들고 만세 (할 일을 끝낸 순간, 웃는 눈·벌린 입, 팔 2프레임).
//   책상에서 일하던 사람은 "working" 의 cheer 기분(.mood-cheer)으로 모니터 너머에서 만세한다.
// "sitting" 은 책상 위 키보드까지만 그린다(18줄).
// drawEmptySeat(): 사람 없는 컴퓨터 자리(의자 등받이). "working" 과 같은 자리·크기로 그린다.
// 지도 글자: . 빈칸  O 테두리  F 얼굴 바탕(사람=피부, 동물=털)  S 피부  H 머리·털  C 옷  E 눈  B 볼
//           M 주둥이(피부색)  P 다리  K 키보드  R 리본·하트  A 모자  D 헤드셋  W 흰색  Y 포스트잇  T 눈물

const SVG_NS = "http://www.w3.org/2000/svg";
const GRID_W = 16;
const GRID_H = 22;
const FACE_ROWS = 12;
const TABLE_ROWS = 18;
const PHOTO_CELLS = 16;
const FIXED_COLORS = {
  O: "#3b2f3a", E: "#2b2230", B: "#ff9fb2", P: "#5b4a5e", L: "#dfe6ee", K: "#a9b4c2",
  R: "#ff6f91", A: "#e5627f", D: "#6b7280", W: "#ffffff", Y: "#fff0a0",
  G: "#7f93bd", N: "#53648c", T: "#7cc4ff",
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

// --- 옆모습 (오른쪽을 봄) ---------------------------------------------------------------------
// 코가 오른쪽으로 한 칸 나오고 눈·볼은 한쪽만. 사람 머리카락은 뒤통수를 덮고 앞머리가 이마에 내려온다
const HEAD_SIDE = layer(3, [
  "....OOOOOOOO....",
  "...OFFFFFFFFO...",
  "..OFFFFFFFFFFO..",
  "..OFFFFFFFFFFO..",
  "..OFFFFFFFFEFO..",
  "..OFFFFFFFBFFFO.",
  "..OFFFFFFFFFFO..",
  "...OFFFFFFFFO...",
  "....OOOOOOOO....",
]);
const MUZZLE_SIDE = layer(8, [
  "..........MMMEO.",
  "..........MMMO..",
]);
const HAIR_SIDE_SHORT = layer(3, [
  "....OOOOOOOO....",
  "...OHHHHHHHHO...",
  "..OHHHHHHHHHHO..",
  "..OHHHHHHHHH....",
  "..OHHHHH........",
  "..OHHHH.........",
  "..OHHH..........",
  "...OH...........",
]);
const HAIR_SIDE = {
  short: [HAIR_SIDE_SHORT],
  bob: [layer(3, [
    "....OOOOOOOO....",
    "...OHHHHHHHHO...",
    "..OHHHHHHHHHHO..",
    "..OHHHHHHHHH....",
    "..OHHHHHHO......",
    "..OHHHHHHO......",
    "..OHHHHHHO......",
    "..OHHHHHHO......",
    "..OOOOOOOO......",
  ])],
  curly: [layer(2, [
    "...OO.OO.OO.....",
    "..OHHOHHOHHOO...",
    ".OHHHHHHHHHHHO..",
    ".OHHHHHHHHHHHHO.",
    ".OHHHHHHHHHH....",
    ".OHHHHHHH.......",
    ".OHHHHHH........",
    ".OHHHHHO........",
    "..OOOOO.........",
  ])],
  bun: [HAIR_SIDE_SHORT, layer(1, ["....OOOO........", "...OHHHHO......."])],
  none: [],
};
const EARS_SIDE = {
  cat: { behind: layer(0, ["......OO........", "......OHO.......", "......OHBO......", "......OHHO......"]) },
  bear: { behind: layer(0, [".....OOO........", "....OHHHO.......", "....OHBHO.......", "....OHHHO......."]) },
  rabbit: { behind: layer(0, ["....OO.OO.......", "...OHHOHHO......", "...OHBOHBO......", "...OHBOHBO......"]) },
  dog: { front: layer(5, ["...OOO..........", "..OHHHO.........", ".OHHHHO.........", ".OHHHO..........",
    ".OHHO...........", "..OO............"]) },
};
const ACCESSORY_SIDE = {
  glasses: layer(6, ["..........OOO...", "........OOWEO...", "..........OOO..."]),
  ribbon: layer(2, [".....RR.RR......", "......RRR.......", ".....RR.RR......"]),
  hat: layer(1, [".....OO.........", "....OOOOOOOO....", "...OAAAAAAAAO...", "..OAAAAAAAAAAAAO",
    "..OOOOOOOOOOOOO."]),
  headset: layer(3, ["......DD........", "......DD........", "......DD........", ".....DDDD.......",
    ".....DDDD.......", ".....DDDD.......", "........DDDD...."]),
};
// 옆모습 몸통은 앞모습 어깨 너비에 맞춘다(머리에 비해 너무 가늘지 않게)
const BODY_SIDE = layer(12, [
  "....OCCCCCCO....",
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "....OOOOOOOO....",
]);
// 걷는 두 프레임: 팔을 앞으로 흔들며 다리를 벌렸다가, 팔을 뒤로 흔들며 다리를 모은다. 신발 코는 앞(오른쪽)으로
const SIDE_ARM_A = layer(13, [
  "......OCCO......",
  ".......OCCO.....",
  ".........OCCO...",
  "..........OSSO..",
  "...........OO...",
]);
const SIDE_ARM_B = layer(13, [
  "......OCCO......",
  ".....OCCO.......",
  "....OCCO........",
  "...OSSO.........",
  "....OO..........",
]);
// 서 있는 옆모습: 팔을 내리고 다리를 모은다 (둘이 마주 보고 이야기할 때)
const SIDE_ARM_DOWN = layer(13, [
  "......OCCO......",
  "......OCCO......",
  "......OCCO......",
  "......OSSO......",
  ".......OO.......",
]);
const LEGS_SIDE_A = layer(19, ["....OPPPPPPO....", "...OPPO..OPPO...", "...OOOOO.OOOOO.."]);
const LEGS_SIDE_B = layer(19, ["....OPPPPPPO....", ".....OPPPPO.....", ".....OOOOOOO...."]);
// 옆모습으로 일 들고 가기: 팔을 앞으로 뻗어 포스트잇을 든다
const NOTE_HELD = layer(11, [
  "...........OOOOO",
  "...........OYYYO",
  "......OOOOOOYYYO",
  "......OCCCCSYYYO",
  "......OOOOOOOOOO",
]);

// --- 컴퓨터 책상에 앉은 모습 (앞모습) --------------------------------------------------------------
// 책상 너머에 앉아 이쪽을 본다. 9째 줄부터 아래는 책상 위 모니터 뒷면(drawMonitor)이 가리고, 19째 줄부터는 책상이 가린다.
// 그래서 보이는 것은 머리(눈까지)와 모니터 양옆으로 나온 팔. 하는 일(기분)마다 팔·얼굴 층을 바꿔 보인다:
//   type  팔꿈치가 오르내리며 타자    hold  두 손으로 머리를 싸맨다(눈을 질끈)    fight 주먹을 번쩍 화이팅
//   think 머리를 긁적이며 생각        doze  눈을 감고 꾸벅꾸벅 존다
//   cheer 할 일을 끝내 두 팔을 번쩍 들고 만세 (웃는 눈). 무작위로 고르지 않고 일을 끝낸 순간에만
const BODY_SEATED = layer(12, [
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
  "..OCCCCCCCCCCO..",
]);
const ELBOW_LEFT = layer(14, ["OCO.............", "OCO.............", "OOO............."]);
const WORK_ARMS = {
  type: [
    layer(14, ["OCO..........OCO", "OCO..........OCO", "OOO..........OOO"]),
    layer(13, ["OCO..........OCO", "OCO..........OCO", "OOO..........OOO"]),
  ],
  hold: [
    layer(4, [".OSO........OSO.", ".OSO........OSO.", "OCO..........OCO", "OCO..........OCO", "OCO..........OCO",
      "OCO..........OCO", "OCO..........OCO"]),
    layer(5, [".OSO........OSO.", ".OSO........OSO.", "OCO..........OCO", "OCO..........OCO", "OCO..........OCO",
      "OCO..........OCO"]),
  ],
  fight: [
    layer(0, ["............OOOO", "............OSSO", "............OSSO", "............OOOO",
      ".............OCO", ".............OCO", ".............OCO", ".............OCO", ".............OCO",
      ".............OCO", ".............OCO", ".............OCO"]),
    layer(2, ["............OOOO", "............OSSO", "............OSSO", "............OOOO",
      ".............OCO", ".............OCO", ".............OCO", ".............OCO", ".............OCO",
      ".............OCO"]),
  ],
  think: [layer(5, ["............OSO.", "............OSO.", ".............OCO", ".............OCO",
    ".............OCO", ".............OCO", ".............OCO"])],
  doze: [layer(14, ["OCO..........OCO", "OCO..........OCO", "OOO..........OOO"])],
  cheer: [
    layer(0, [".OSO........OSO.", ".OSO........OSO.", ...Array(12).fill("OCO..........OCO")]),
    layer(1, [".OSO........OSO.", ".OSO........OSO.", ...Array(11).fill("OCO..........OCO")]),
  ],
};
// 얼굴 위에 덧그리는 눈: 질끈 감은 눈(\ /)과 졸며 감은 눈(- -). 머리와 함께 움직이게 머리 층에 넣는다
const FACE_SQUEEZE = layer(6, ["....E......E...."]);
const FACE_SLEEP = layer(7, ["....EE....EE...."]);
// 머리 싸맬 때 질끈 감은 눈 밑으로 눈물이 맺혔다 번진다 (두 프레임. 그 아래는 모니터가 가린다)
const TEARS_A = layer(8, [".....T....T....."]);
const TEARS_B = layer(8, ["....TT....TT...."]);
// 웃는 눈(^ ^): 원래 눈 칸은 얼굴색으로 덮는다. 사람은 입도 벌려 웃는다(동물은 주둥이가 있어 눈만)
const FACE_HAPPY = layer(6, [".....E....E.....", "....EFE..EFE...."]);
const MOUTH_OPEN = layer(9, ["......ORRO......", ".......OO......."]);
// 빈 자리: 책상 너머 의자 등받이가 모니터 위와 양옆으로 보인다
const CHAIR_FRONT = layer(4, [
  "..OOOOOOOOOOOO..",
  ".ONNNNNNNNNNNNO.",
  ".ONGGGGGGGGGGNO.",
  ".ONGGGGGGGGGGNO.",
  ".ONGGGGGGGGGGNO.",
  ".ONGGGGGGGGGGNO.",
  ".ONGGGGGGGGGGNO.",
  ".ONGGGGGGGGGGNO.",
  ".ONNNNNNNNNNNNO.",
  "..OOOOOOOOOOOO..",
]);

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
// 책상에 앉은 몸통과 그 앞 키보드(옆에서 본 얇은 판). 키보드 아래로 책상 상판이 이어진다
const BODY_DESK = layer(12, BODY_SITTING.rows.slice(0, 4));
const KEYBOARD = layer(16, [
  "..OOOOOOOOOOOO..",
  "..OKWKWKWKWKWO..",
]);
// 타자 치는 두 프레임: 손이 키보드 위에서 번갈아 오르내린다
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
// 메모 쓰기: 오른손은 옆구리에서 빼고, 들어 올린 팔·손·펜(D)을 두 자리로 번갈아
const BODY_WRITING = layer(12, BODY_STANDING.rows.map((row, index) => (index === 4 ? "..OSCCCCCCCCCO.." : row)));
const WRITE_ARM_A = layer(4, [
  "..............D.",
  ".............OSO",
  ".............OSO",
  ".............OCO",
  ".............OCO",
  ".............OCO",
  ".............OCO",
  ".............OCO",
  ".............OCO",
]);
const WRITE_ARM_B = layer(5, [
  ".............D..",
  "............OSO.",
  "............OSO.",
  ".............OCO",
  ".............OCO",
  ".............OCO",
  ".............OCO",
  ".............OCO",
]);
// 만세: 두 팔을 머리 위로 번쩍 (손이 위아래로 한 칸씩 들썩), 다리는 모으고 선다
const CHEER_HANDS_A = layer(1, [".OSO........OSO.", ".OSO........OSO.", ...ARMS_UP.rows]);
const CHEER_HANDS_B = layer(2, [".OSO........OSO.", ".OSO........OSO.", ...ARMS_UP.rows.slice(1)]);
const LEGS_STAND = layer(19, BODY_STANDING.rows.slice(7));

// 걷기: 팔을 내린 몸통(다리 없이)과 걷는 다리 두 프레임
const BODY_WALK = layer(12, BODY_STANDING.rows.slice(0, 7));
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

function sideHeadGrid(character) {
  const grid = blankGrid();
  const human = character.species === "human";
  const ears = EARS_SIDE[character.species] || {};
  paint(grid, ears.behind);
  paint(grid, HEAD_SIDE);
  if (!human) paint(grid, MUZZLE_SIDE);
  (HAIR_SIDE[human ? character.hair_style : "none"] || []).forEach((piece) => paint(grid, piece));
  paint(grid, ears.front);
  paint(grid, ACCESSORY_SIDE[character.accessory]);
  return grid;
}

// view: "front"(앞모습) · "back"(뒷모습) · "side"(옆모습)
function headGrid(character, view) {
  if (view === "side") return sideHeadGrid(character);
  const back = view === "back";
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

// 올린 사진 얼굴은 앞모습에만 쓴다
function headParts(character, view) {
  const grid = headGrid(character, view);
  if (view !== "front" || !character.has_photo || !character.photo_url) return gridRects(grid, palette(character));
  return [...gridRects(grid, palette(character)), ...photoFace(character)];
}

// 여러 층을 한 격자에 겹쳐 칠한 뒤 이름 붙은 그룹 하나로
function layerGroup(character, pieces, className) {
  const grid = blankGrid();
  pieces.forEach((piece) => paint(grid, piece));
  return group(className, gridRects(grid, palette(character)));
}

function bodyParts(character, pose) {
  if (pose === "walking-side") {
    return [layerGroup(character, [BODY_SIDE], "char-body"),
      layerGroup(character, [SIDE_ARM_A, LEGS_SIDE_A], "char-frame-a"),
      layerGroup(character, [SIDE_ARM_B, LEGS_SIDE_B], "char-frame-b")];
  }
  if (pose === "carrying-side") {
    return [layerGroup(character, [BODY_SIDE, NOTE_HELD], "char-body"),
      layerGroup(character, [LEGS_SIDE_A], "char-frame-a"), layerGroup(character, [LEGS_SIDE_B], "char-frame-b")];
  }
  if (pose === "standing-side") return [layerGroup(character, [BODY_SIDE, SIDE_ARM_DOWN, LEGS_SIDE_B], "char-body")];
  if (pose === "working") return [layerGroup(character, [BODY_SEATED], "char-body")];
  if (pose === "walking" || pose === "walking-back") {
    return [layerGroup(character, [BODY_WALK], "char-body"),
      layerGroup(character, [LEGS_A], "char-frame-a"), layerGroup(character, [LEGS_B], "char-frame-b")];
  }
  if (pose === "carrying") {
    return [layerGroup(character, [ARMS_UP, BODY_CARRY], "char-body"),
      layerGroup(character, [LEGS_A], "char-frame-a"), layerGroup(character, [LEGS_B], "char-frame-b")];
  }
  if (pose === "writing") return [layerGroup(character, [BODY_WRITING], "char-body")];
  if (pose === "cheer") return [layerGroup(character, [BODY_CARRY, LEGS_STAND], "char-body")];
  if (pose === "sitting") {
    return [layerGroup(character, [BODY_DESK, KEYBOARD], "char-body"),
      layerGroup(character, [HANDS_A], "char-frame-a"), layerGroup(character, [HANDS_B], "char-frame-b")];
  }
  return [layerGroup(character, [BODY_STANDING], "char-body")];
}

// 책상에서 하는 일마다의 팔 층. CSS 가 책상의 기분(.mood-*)에 맞는 층만 보인다. 두 장이면 번갈아 움직인다
function workArms(character) {
  return Object.entries(WORK_ARMS).flatMap(([mood, frames]) => frames.map((piece, index) => {
    const pieces = ["fight", "think"].includes(mood) ? [piece, ELBOW_LEFT] : [piece];
    const frame = frames.length > 1 ? ` char-frame-${index ? "b" : "a"}` : "";
    return layerGroup(character, pieces, `arms arms-${mood}${frame}`);
  }));
}

// 머리 앞에 그릴 것: 메모 쓰는 팔은 뒷머리를 가리며 올라가고, 책상에서는 팔이 머리를 싸매거나 주먹을 든다.
// 만세하는 두 팔도 귀 앞으로 올라간다
function frontParts(character, pose) {
  if (pose === "working") return workArms(character);
  if (pose === "cheer") {
    return [layerGroup(character, [CHEER_HANDS_A], "char-frame-a"), layerGroup(character, [CHEER_HANDS_B], "char-frame-b")];
  }
  if (pose !== "writing") return [];
  return [layerGroup(character, [WRITE_ARM_A], "char-frame-a"), layerGroup(character, [WRITE_ARM_B], "char-frame-b")];
}

// 책상에서 바뀌는 눈(질끈·졸음·웃음)과 눈물, 만세할 때 웃는 얼굴. 올린 사진 얼굴에는 눈을 덧그리지 않는다(눈물만)
function faceParts(character, pose) {
  const photo = Boolean(character.has_photo && character.photo_url);
  if (pose === "cheer") {
    if (photo) return [];
    return [layerGroup(character, character.species === "human" ? [FACE_HAPPY, MOUTH_OPEN] : [FACE_HAPPY], "face-cheer")];
  }
  if (pose !== "working") return [];
  const tears = [layerGroup(character, [TEARS_A], "face face-tears char-frame-a"),
    layerGroup(character, [TEARS_B], "face face-tears char-frame-b")];
  if (photo) return tears;
  return [layerGroup(character, [FACE_SQUEEZE], "face face-hold"), layerGroup(character, [FACE_SLEEP], "face face-doze"),
    layerGroup(character, [FACE_HAPPY], "face face-cheer"), ...tears];
}

const BACK_POSES = new Set(["standing", "writing", "walking-back"]);
const SIDE_POSES = new Set(["walking-side", "carrying-side", "standing-side"]);

function viewOf(pose) {
  if (SIDE_POSES.has(pose)) return "side";
  return BACK_POSES.has(pose) ? "back" : "front";
}

export function drawCharacter(character, pose = "sitting", label = "") {
  const height = { face: FACE_ROWS, sitting: TABLE_ROWS }[pose] || GRID_H;
  const svg = svgNode("svg", { viewBox: `0 0 ${GRID_W} ${height}`, class: `char char-${pose}`, role: "img" });
  if (label) svg.setAttribute("aria-label", label);
  else svg.setAttribute("aria-hidden", "true");
  const head = group("char-head", [...headParts(character, viewOf(pose)), ...faceParts(character, pose)]);
  if (pose === "face") svg.append(head);
  else svg.append(group("char-all", [...bodyParts(character, pose), head, ...frontParts(character, pose)]));
  if (pose === "carrying") svg.append(layerGroup(character, [NOTE_ABOVE], "char-note"));
  return svg;
}

// 빈 컴퓨터 자리: 아무도 앉지 않은 의자 등받이 ("working" 과 같은 칸에. 모니터 위로 윗부분만 보인다)
export function drawEmptySeat() {
  const svg = svgNode("svg", { viewBox: `0 0 ${GRID_W} ${GRID_H}`, class: "char char-seat", "aria-hidden": "true" });
  const grid = blankGrid();
  paint(grid, CHAIR_FRONT);
  svg.append(...gridRects(grid, FIXED_COLORS));
  return svg;
}

// 책상 위 컴퓨터 모니터의 뒷면(12×11 칸). 화면은 앉은 사람 쪽을 보므로 이쪽에서는 회색 뒷판과 받침대만 보인다.
// 켜져 있으면 뒷판 귀퉁이의 전원 불(초록)이 깜박인다
const MONITOR_W = 12;
const MONITOR_H = 11;
const MONITOR_COLORS = { O: "#3b2f3a", L: "#d9dee4", M: "#aab3bd", D: "#7d8792", g: "#4fbf7a" };
const MONITOR_BACK = [
  "OOOOOOOOOOOO",
  "OLLLLLLLLLLO",
  "OMMMMMMMMMMO",
  "OMMMMDDMMMMO",
  "OMMMDDDDMMMO",
  "OMMMMDDMMMMO",
  "OMMMMMMMMMMO",
  "OOOOOOOOOOOO",
  "....ODDO....",
  "....ODDO....",
  "..OOOOOOOO..",
];

function mapRects(rows, colors, swap = {}) {
  const rects = [];
  rows.forEach((row, y) => {
    let x = 0;
    while (x < row.length) {
      const cell = swap[row[x]] || row[x];
      let end = x + 1;
      while (end < row.length && (swap[row[end]] || row[end]) === cell) end += 1;
      if (cell !== "." && colors[cell]) {
        rects.push(svgNode("rect", { x, y, width: end - x, height: 1, fill: colors[cell] }));
      }
      x = end;
    }
  });
  return rects;
}

export function drawMonitor(on) {
  const svg = svgNode("svg", { viewBox: `0 0 ${MONITOR_W} ${MONITOR_H}`, class: `char monitor ${on ? "monitor-on" : "monitor-off"}`,
    "aria-hidden": "true" });
  svg.append(...mapRects(MONITOR_BACK, MONITOR_COLORS));
  if (on) svg.append(group("power-led", [svgNode("rect", { x: 9, y: 6, width: 1, height: 1, fill: MONITOR_COLORS.g })]));
  return svg;
}

// --- 진행 표정 (F30): 진행 막대 앞의 16×16 도트 얼굴 ----------------------------------------------
// 둥근 노란 얼굴 위에 표정마다 눈·입·땀 같은 층을 덧그린다. 두 프레임(a·b)을 CSS 가 번갈아 보인다
const FACE_SIZE = 16;
const PROGRESS_FACE_COLORS = { O: "#3b2f3a", Y: "#ffd66b", E: "#3b2f3a", W: "#ffffff", B: "#ff9bb0",
  S: "#8fc7ff", D: "#b99ad6", R: "#d8577a", T: "#e8a400" };
const FACE_BASE = [
  ".....OOOOOO.....", "...OOYYYYYYOO...", "..OYYYYYYYYYYO..", ".OYYYYYYYYYYYYO.", ".OYYYYYYYYYYYYO.",
  "OYYYYYYYYYYYYYYO", "OYYYYYYYYYYYYYYO", "OYYYYYYYYYYYYYYO", "OYYYYYYYYYYYYYYO", "OYYYYYYYYYYYYYYO",
  "OYYYYYYYYYYYYYYO", ".OYYYYYYYYYYYYO.", ".OYYYYYYYYYYYYO.", "..OYYYYYYYYYYO..", "...OOYYYYYYOO...",
  ".....OOOOOO.....",
];
// 표정마다 { 모든 프레임: [y, 줄], a: [...], b: [...] }. 줄의 '.' 은 그대로 둔다
const PROGRESS_FACES = {
  calm: {  // 일이 없을 때: 점 눈과 반듯한 입, 가끔 눈을 깜박
    all: [[10, "......EEEE......"]],
    a: [[6, ".....E....E....."], [7, ".....E....E....."]],
    b: [[7, "....EE....EE...."]],
  },
  anxious: {  // 해야할일이 가장 많을 때: 찡그린 눈썹, 삐뚤한 입, 흘러내리는 땀
    all: [[3, "....E......E...."], [4, ".....E....E....."], [6, ".....E....E....."], [7, ".....E....E....."],
      [10, ".....E.E.E......"], [11, "......E.E.E....."]],
    a: [[3, ".............S.."], [4, ".............S.."]],
    b: [[5, ".............S.."], [6, ".............S.."]],
  },
  tired: {  // 진행중이 가장 많을 때: 반쯤 감은 눈과 다크서클, 작게 벌린 입
    all: [[8, "....DDD..DDD...."], [11, ".......EE......."]],
    a: [[6, "....OOO..OOO...."], [7, "....EEE..EEE...."]],
    b: [[7, "....OOO..OOO...."]],
  },
  happy: {  // 완료가 가장 많을 때: 반짝이는 눈, 웃는 입, 볼 홍조
    all: [[5, "....EE....EE...."], [6, "....EE....EE...."], [9, "...BB......BB..."],
      [10, ".....E....E....."], [11, "......EEEE......"]],
    a: [[5, "....WE....WE...."]],
    b: [[6, "....EW....EW...."]],
  },
  party: {  // 다 끝났을 때: 웃는 눈, 활짝 벌린 입, 둘레에 별
    all: [[5, ".....E....E....."], [6, "....E.E..E.E...."], [9, "...BB......BB..."],
      [10, ".....EEEEEE....."], [11, ".....ERRRRE....."], [12, "......EEEE......"]],
    a: [[0, ".T............T."], [1, "TTT..........TTT"], [2, ".T............T."]],
    b: [[13, "T..............T"], [14, "................"], [15, "T..............T"]],
  },
};

function paintRows(base, layers) {
  const grid = base.map((row) => row.split(""));
  for (const [y, row] of layers) {
    [...row].forEach((cell, x) => {
      if (cell !== ".") grid[y][x] = cell;
    });
  }
  return grid.map((cells) => cells.join(""));
}

export function drawProgressFace(mood) {
  const face = PROGRESS_FACES[mood] || PROGRESS_FACES.calm;
  const svg = svgNode("svg", { viewBox: `0 0 ${FACE_SIZE} ${FACE_SIZE}`, class: `progress-face-art mood-${mood}`,
    "aria-hidden": "true", "shape-rendering": "crispEdges" });
  const frame = (key) => group(`pface-frame pface-frame-${key}`,
    mapRects(paintRows(FACE_BASE, [...face.all, ...face[key]]), PROGRESS_FACE_COLORS));
  svg.append(frame("a"), frame("b"));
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

// 이름은 평소 숨긴 말풍선(F23): 마우스 올리기·키보드 초점·터치 누르기로 보인다. 교실(office.js)과 복도(hall-people.js)가 함께 쓴다.
// 화면 읽기 도구는 캐릭터 SVG 의 라벨(이름·하는 일)을 읽으므로 말풍선은 읽지 않게 숨긴다(이중 읽기 방지)
export function nameBubble(member, ...extra) {
  const tag = document.createElement("span");
  tag.className = "name-tag";
  tag.append(miniAvatar(member.character, member.name), member.name);
  const bubble = document.createElement("div");
  bubble.className = "name-bubble";
  bubble.setAttribute("aria-hidden", "true");
  bubble.append(tag, ...extra);
  return bubble;
}
