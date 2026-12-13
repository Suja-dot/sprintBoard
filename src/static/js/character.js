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
// 모습(F34·F37, 2026-12-10)은 character.look 에서 읽는다: 바탕(사람·동물)·머리 모양·눈·안경·무늬·색·옷·모자·이펙트.
// 새 머리 모양·동물·모자·옷·이펙트·책상 물건 그림은 look-art.js 에 있다.

import {
  ART_COLORS, BLINKS, DESK_ITEM_HEIGHT, DESK_ITEMS, EFFECTS, EYES_FRONT, EYES_SIDE, GLASSES_FRONT, GLASSES_SIDE,
  HAIR_EXTRA, HATS_EXTRA, HOT_DRINKS, MONITOR_COLORS, MONITORS, PATTERN_MASKS, SPAN_ITEMS, SPECIES_EXTRA,
  STEAM, TRAILS, FX_COLORS, layer,
} from "./look-art.js";
import { NPC_HATS, NPC_OUTFITS } from "./npc.js";
import { OUTFITS as OUTFIT_ART } from "./outfit-art.js";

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
  I: "#a83a3a",  // 8차(F80) 빨간 모자 그늘
  J: "#b07d12",  // 노란 우비 진한 겨자(늘 노랑, 2026-12-13 사용자 결정)
};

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
const HEAD_BACK_FUR = layer(3, HEAD_BACK.rows.map((row) => row.replace(/H/g, "F")));  // 판다처럼 뒤통수가 흰 털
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

// 무료 모자·소품 (예전 소품). 상점 모자는 look-art.js 의 HATS_EXTRA
const ACCESSORY = {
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
Object.entries(HAIR_SIDE).forEach(([name, pieces]) => {
  HAIR[name].side = pieces;
});
const HAIRS = { ...HAIR, ...HAIR_EXTRA };
const HATS = { ...ACCESSORY, ...HATS_EXTRA, ...NPC_HATS };  // NPC 두건은 npc.js
const OUTFITS = { ...OUTFIT_ART, ...NPC_OUTFITS };
const hairPieces = (name, part) => HAIRS[name]?.[part] || [];

const EARS_SIDE = {
  cat: { behind: layer(0, ["......OO........", "......OHO.......", "......OHBO......", "......OHHO......"]) },
  bear: { behind: layer(0, [".....OOO........", "....OHHHO.......", "....OHBHO.......", "....OHHHO......."]) },
  rabbit: { behind: layer(0, ["....OO.OO.......", "...OHHOHHO......", "...OHBOHBO......", "...OHBOHBO......"]) },
  dog: { front: layer(5, ["...OOO..........", "..OHHHO.........", ".OHHHHO.........", ".OHHHO..........",
    ".OHHO...........", "..OO............"]) },
};
const ACCESSORY_SIDE = {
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
const ARM_RIGHT = Array(4).fill(".............OCO");
const SIP_ROWS = ["..........OOOO..", "..........OccO..", "..........OWWOSO", "..........OWWOSO",
  "..........OOOOCO", ...ARM_RIGHT];
const BITE_ROWS = ["..........OOOO..", ".........OddddO.", ".........OdOOdSO", ".........OuuuuSO",
  "..........OOOOCO", ...ARM_RIGHT];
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
  // 마시기·먹기 (F38): 오른손으로 컵·먹을 것을 입가로 들었다가 조금 내린다 (책상에 그것이 있을 때만)
  drink: [layer(6, SIP_ROWS), layer(7, SIP_ROWS.slice(0, -1))],
  eat: [layer(6, BITE_ROWS), layer(7, BITE_ROWS.slice(0, -1))],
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
// 3단계(F42·F44) 쉬는 자세: 소파·빈백에 앉기(무릎이 앞으로, 발은 바닥), 컵 들고 마시기, 책 펴 읽기, 불 쬐기
const BODY_LOUNGING = layer(12, [
  "...OCCCCCCCCO...",
  "...OCCCCCCCCO...",
  "..OSCCCCCCCCSO..",
  "..OOCCCCCCCCOO..",
  "...OPPPPPPPPO...",
  "...OPPPPPPPPO...",
  "....OPPOOPPO....",
  "....OPPOOPPO....",
  "....OPPOOPPO....",
  "...OOOO..OOOO...",
]);
const CUP_RAISED = layer(10, ["..........OOOO..", "..........OccO..", "..........OWWOSO", "..........OWWOSO",
  "..........OOOOCO", ".............OCO", ".............OCO"]);
const BOOK_OPEN = layer(14, ["..OOOOOOOOOOOO..", ".OSWWWWOOWWWWSO.", ".OSWWWWOOWWWWSO.", "..OOOOOOOOOOOO.."]);
const WARM_HANDS_A = layer(13, [".OSO........OSO.", ".OCO........OCO."]);
const WARM_HANDS_B = layer(12, [".OSO........OSO.", ".OCO........OCO."]);
const LEGS_B = layer(19, ["....OPPOOPPO....", "....OOOOOPPO....", ".........OOOO..."]);
// 4차(F56) 매점: 의자에 옆으로 앉기(무릎이 앞으로, 정강이는 아래로), 탁자에 팔 올리기, 앉아서·서서 먹기
const BODY_SIDE_SEATED = layer(12, BODY_SIDE.rows.slice(0, 6));
const LEGS_SIDE_SEATED = layer(18, ["...OPPPPPPPPPPO.", "...OOOOOOOOOPPO.", "...........OPPO.", "...........OOOOO"]);
const SIDE_ARM_REST = layer(13, ["......OCCO......", "......OCCO......", ".......OCCCCO...", "........OOOSSO.."]);
const SIDE_BITE_UP = layer(9, ["...........OOO..", "..........OuuuO.", "..........OSSO..", ".........OCO....",
  "........OCO.....", ".......OCO......"]);
const SIDE_BITE_DOWN = layer(13, ["......OCCO......", ".......OCCO.....", "........OSSO....", "........OuuuO...",
  "........OOOOO..."]);
// 서서 먹기: 오른손을 뺀 몸(메모 쓰기와 같은 몸)에 책상 먹기 팔을 두 자리로
const SHOP_FRAMES = {
  "eating-side": [[SIDE_BITE_UP], [SIDE_BITE_DOWN]],
  eating: [[layer(6, BITE_ROWS)], [layer(7, BITE_ROWS.slice(0, -1))]],
};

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

export const HUMAN = "human";
export const NONE = "none";  // 고르지 않음 (안경·무늬·모자·이펙트·걸음 자국·책상 물건)
const NO_LOOK = { base: HUMAN, hair: "short", eyes: "round", glasses: NONE, pattern: NONE,
  colors: { skin: "#ffe0c7", hair: "#5b3a29", outfit: "#ffb3c6" }, outfit: "tshirt", hat: NONE, effect: NONE,
  trail: NONE };
const PATTERN_SHADE = -0.25;
const OUTFIT_LIGHT = 0.35;
const OUTFIT_DARK = -0.25;
const OUTFIT_LIGHTEST = 0.6;  // 8차(F79): 옷 밝은 면 X
const OUTFIT_DEEPEST = -0.5;  // 8차(F79): 옷 진한 선 Z
const HEX_RADIX = 16;
const CHANNEL_MAX = 255;

export function lookOf(character) {
  return character?.look || NO_LOOK;
}

// #rrggbb 를 amount 만큼 흰색(+)·검은색(-) 쪽으로 섞는다 (무늬·옷의 밝은/어두운 칸)
function shade(hex, amount) {
  const target = amount > 0 ? CHANNEL_MAX : 0;
  const channels = [1, 3, 5].map((start) => Number.parseInt(hex.slice(start, start + 2), HEX_RADIX));
  return `#${channels.map((value) => Math.round(value + (target - value) * Math.abs(amount))
    .toString(HEX_RADIX).padStart(2, "0")).join("")}`;
}

function palette(look) {
  const { skin, hair, outfit } = look.colors;
  const animal = look.base !== HUMAN;
  const species = SPECIES_EXTRA[look.base] || {};
  return {
    ...FIXED_COLORS, ...ART_COLORS, ...FX_COLORS, S: look.pattern === "socks" ? ART_COLORS.w : skin, H: hair, C: outfit, M: skin,
    F: species.whiteFace ? ART_COLORS.w : (animal ? hair : skin),
    Q: shade(hair, PATTERN_SHADE), U: shade(outfit, OUTFIT_LIGHT), V: shade(outfit, OUTFIT_DARK),
    X: shade(outfit, OUTFIT_LIGHTEST), Z: shade(outfit, OUTFIT_DEEPEST),
  };
}

// 무늬: 털(F·H) 칸만 Q 로 다시 칠한다
function paintMask(grid, piece) {
  if (!piece) return;
  piece.rows.forEach((row, offset) => {
    for (let x = 0; x < GRID_W; x += 1) {
      const cell = grid[piece.y + offset][x];
      if (row[x] !== "." && (cell === "F" || cell === "H")) grid[piece.y + offset][x] = row[x];
    }
  });
}

// 옷(8차 F78): 몸의 옷 칸(C)과 다리 칸(P)을 옷마다의 규칙으로 다시 칠한다. legs: "keep" 이면 다리는 그대로
const TORSO_CELLS = new Set(["C"]);
const DRESSED_CELLS = new Set(["C", "P"]);

function dressGrid(grid, look, view) {
  const outfit = OUTFITS[look.outfit];
  if (!outfit) return;
  const cells = outfit.legs === "keep" ? TORSO_CELLS : DRESSED_CELLS;
  grid.forEach((row, y) => row.forEach((cell, x) => {
    if (!cells.has(cell)) return;
    const next = outfit.rule(x, y, view, cell);
    if (next) row[x] = next;
  }));
}

// 잠옷 후드처럼 머리 위에 덧그리는 옷 (머리 다음, 모자 앞)
const overHeadOf = (look, view) => OUTFITS[look.outfit]?.overHead?.[view];

const paintAll = (grid, pieces) => pieces.forEach((piece) => paint(grid, piece));

function earsOf(look, view) {
  if (view === "side") return EARS_SIDE[look.base] || SPECIES_EXTRA[look.base]?.earsSide || {};
  return EARS[look.base] || SPECIES_EXTRA[look.base]?.ears || {};
}

// 얼굴 위: 동물 얼굴 덧그림 → 무늬 → 눈 → 주둥이 → 안경
function paintFace(grid, look, view) {
  const side = view === "side";
  const species = SPECIES_EXTRA[look.base] || {};
  const animal = look.base !== HUMAN;
  paint(grid, side ? species.faceSide : species.face);
  paintMask(grid, PATTERN_MASKS[look.pattern]?.[view]);
  paintAll(grid, (side ? EYES_SIDE : EYES_FRONT)[look.eyes] || []);
  if (animal) paint(grid, side ? (species.muzzleSide || MUZZLE_SIDE) : (species.muzzle || MUZZLE));
  paint(grid, (side ? GLASSES_SIDE : GLASSES_FRONT)[look.glasses]);
}

function sideHeadGrid(look) {
  const grid = blankGrid();
  const ears = earsOf(look, "side");
  paint(grid, ears.behind);
  paint(grid, HEAD_SIDE);
  paintFace(grid, look, "side");
  paintAll(grid, hairPieces(look.hair, "side"));
  paint(grid, ears.front);
  paint(grid, overHeadOf(look, "side"));
  paint(grid, ACCESSORY_SIDE[look.hat] || HATS[look.hat]?.side);
  return grid;
}

function backHeadGrid(look) {
  const grid = blankGrid();
  paintAll(grid, hairPieces(look.hair, "back"));
  paint(grid, earsOf(look, "back").behind);
  paint(grid, SPECIES_EXTRA[look.base]?.whiteBack ? HEAD_BACK_FUR : HEAD_BACK);
  paintMask(grid, PATTERN_MASKS[look.pattern]?.back);
  paintAll(grid, hairPieces(look.hair, "backTop"));
  paint(grid, earsOf(look, "back").front);
  paint(grid, overHeadOf(look, "back"));
  const hat = HATS[look.hat];
  paint(grid, hat?.back || hat?.front);
  return grid;
}

// view: "front"(앞모습) · "back"(뒷모습) · "side"(옆모습)
function headGrid(look, view) {
  if (view === "side") return sideHeadGrid(look);
  if (view === "back") return backHeadGrid(look);
  const grid = blankGrid();
  const ears = earsOf(look, view);
  paintAll(grid, hairPieces(look.hair, "behind"));
  paint(grid, ears.behind);
  paint(grid, HEAD_FRONT);
  paintFace(grid, look, view);
  paintAll(grid, hairPieces(look.hair, "front"));
  paint(grid, ears.front);
  paint(grid, overHeadOf(look, "front"));
  paint(grid, HATS[look.hat]?.front);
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

function photoFace(character, colors) {
  const look = lookOf(character);
  const image = svgNode("image", { x: 3, y: 4, width: 10, height: 7, preserveAspectRatio: "xMidYMid slice",
    class: "char-photo" });
  pixelatedPhoto(character.photo_url).then((src) => image.setAttribute("href", src));
  const outline = blankGrid();
  paint(outline, HEAD_OUTLINE);
  paint(outline, earsOf(look, "front").front);  // 강아지 처진 귀는 사진 위에 다시
  paint(outline, overHeadOf(look, "front"));
  paint(outline, HATS[look.hat]?.front);
  return [image, ...gridRects(outline, colors)];
}

// 올린 사진 얼굴은 앞모습에만 쓴다
function headParts(art) {
  const grid = headGrid(art.look, art.view);
  const { character } = art;
  if (art.view !== "front" || !character.has_photo || !character.photo_url) return gridRects(grid, art.colors);
  return [...gridRects(grid, art.colors), ...photoFace(character, art.colors)];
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

export function group(className, children) {
  const node = svgNode("g", { class: className });
  node.append(...children);
  return node;
}

// 여러 층을 한 격자에 겹쳐 칠하고 옷 칸을 입은 옷으로 바꾼 뒤 이름 붙은 그룹 하나로.
// art: { character, look, colors, view } — 한 번 그릴 때 한 번만 만든다
function layerGroup(art, pieces, className) {
  const grid = blankGrid();
  paintAll(grid, pieces);
  dressGrid(grid, art.look, art.view);
  return group(className, gridRects(grid, art.colors));
}

// 번갈아 보일 두 프레임 (CSS 가 frame-a·frame-b 를 엇갈려 보인다)
function frameLayers(art, frameA, frameB) {
  return [layerGroup(art, frameA, "char-frame-a"), layerGroup(art, frameB, "char-frame-b")];
}

const BODY_POSES = {
  "walking-side": [[BODY_SIDE], [SIDE_ARM_A, LEGS_SIDE_A], [SIDE_ARM_B, LEGS_SIDE_B]],
  "carrying-side": [[BODY_SIDE, NOTE_HELD], [LEGS_SIDE_A], [LEGS_SIDE_B]],
  "standing-side": [[BODY_SIDE, SIDE_ARM_DOWN, LEGS_SIDE_B]],
  working: [[BODY_SEATED]],
  walking: [[BODY_WALK], [LEGS_A], [LEGS_B]],
  "walking-back": [[BODY_WALK], [LEGS_A], [LEGS_B]],
  carrying: [[ARMS_UP, BODY_CARRY], [LEGS_A], [LEGS_B]],
  writing: [[BODY_WRITING]],
  cheer: [[BODY_CARRY, LEGS_STAND]],
  sitting: [[BODY_DESK, KEYBOARD], [HANDS_A], [HANDS_B]],
  lounging: [[BODY_LOUNGING]],
  sipping: [[BODY_STANDING, CUP_RAISED]],
  reading: [[BODY_STANDING, BOOK_OPEN]],
  warming: [[BODY_STANDING], [WARM_HANDS_A], [WARM_HANDS_B]],
  "sitting-side": [[BODY_SIDE_SEATED, LEGS_SIDE_SEATED, SIDE_ARM_REST]],
  "eating-side": [[BODY_SIDE_SEATED, LEGS_SIDE_SEATED]],
  eating: [[BODY_WRITING]],
};

// 앉은 자세는 옷 덧그림을 이 줄 앞까지만(다리 쪽 자락·꼬리가 의자·키보드에 걸리지 않게)
const OVER_ROWS = { sitting: 16, working: 18, lounging: 18, "sitting-side": 18, "eating-side": 18 };

// 옷의 몸 밖 덧그림(8차 F78): 몸·걷는 다리 다음, 머리 앞
function overParts(art, pose) {
  const piece = OUTFITS[art.look.outfit]?.over?.[art.view];
  if (!piece) return [];
  const end = OVER_ROWS[pose] ?? GRID_H;
  const grid = blankGrid();
  paint(grid, layer(piece.y, piece.rows.slice(0, Math.max(0, end - piece.y))));
  return [group("char-over", gridRects(grid, art.colors))];
}

// 자세마다 [몸, 프레임 a, 프레임 b]. 프레임이 없으면 몸 한 장. 옷 덧그림은 그 위에
function bodyParts(art, pose) {
  const [body, frameA, frameB] = BODY_POSES[pose] || [[BODY_STANDING]];
  const parts = [layerGroup(art, body, "char-body")];
  const frames = frameA ? frameLayers(art, frameA, frameB) : [];
  return [...parts, ...frames, ...overParts(art, pose)];
}

// 책상에서 하는 일마다의 팔 층. CSS 가 책상의 기분(.mood-*)에 맞는 층만 보인다. 두 장이면 번갈아 움직인다
const ONE_ARM_MOODS = new Set(["fight", "think", "drink", "eat"]);  // 왼팔은 책상에 걸친 채로

function workArms(art) {
  return Object.entries(WORK_ARMS).flatMap(([mood, frames]) => frames.map((piece, index) => {
    const pieces = ONE_ARM_MOODS.has(mood) ? [piece, ELBOW_LEFT] : [piece];
    const frame = frames.length > 1 ? ` char-frame-${index ? "b" : "a"}` : "";
    return layerGroup(art, pieces, `arms arms-${mood}${frame}`);
  }));
}

// 머리 앞에 그릴 것: 메모 쓰는 팔은 뒷머리를 가리며 올라가고, 책상에서는 팔이 머리를 싸매거나 주먹을 든다.
// 만세하는 두 팔도 귀 앞으로 올라간다
function frontParts(art, pose) {
  if (pose === "working") return workArms(art);
  if (pose === "cheer") return frameLayers(art, [CHEER_HANDS_A], [CHEER_HANDS_B]);
  if (SHOP_FRAMES[pose]) return frameLayers(art, ...SHOP_FRAMES[pose]);
  if (pose !== "writing") return [];
  return frameLayers(art, [WRITE_ARM_A], [WRITE_ARM_B]);
}

// 책상에서 바뀌는 눈(질끈·졸음·웃음)과 눈물, 만세할 때 웃는 얼굴. 올린 사진 얼굴에는 눈을 덧그리지 않는다(눈물만)
function faceParts(art, pose) {
  const { character } = art;
  const photo = Boolean(character.has_photo && character.photo_url);
  if (pose === "cheer") {
    if (photo) return [];
    return [layerGroup(art, art.look.base === HUMAN ? [FACE_HAPPY, MOUTH_OPEN] : [FACE_HAPPY], "face-cheer")];
  }
  if (pose !== "working") return [];
  const tears = [layerGroup(art, [TEARS_A], "face face-tears char-frame-a"),
    layerGroup(art, [TEARS_B], "face face-tears char-frame-b")];
  if (photo) return tears;
  return [layerGroup(art, [FACE_SQUEEZE], "face face-hold"), layerGroup(art, [FACE_SLEEP], "face face-doze"),
    layerGroup(art, [FACE_HAPPY], "face face-cheer"), ...tears];
}

// 주변 이펙트(F37 · 7차 F74): 서 있거나 앉아 있을 때 몸 둘레에서. 걷는 동안은 걸음 자국이 대신한다
const MOVING_POSES = new Set(["walking", "walking-side", "walking-back", "carrying", "carrying-side"]);
const FX_DELAYS = 4;  // 입자 시차 단계(fx-delay-0~3): 주기의 1/4 씩
// 책상에 앉은 자세(sitting)는 이 줄부터 키보드라(가로 몸 칸 1~14), 몸 위에 붙는 이펙트(반짝 전구)를 여기까지만 그린다
const SEATED_TORSO_END = 16;
const BODY_COLUMNS = [1, 14];

// 프레임 하나 또는 둘(spriteB: 날갯짓·전구 번갈아 켜기 등)을 CSS 가 번갈아 보이는 그룹으로
function frameRects(rows, rowsB, colors) {
  if (!rowsB) return mapRects(rows, colors);
  return [group("fx-frame-a", mapRects(rows, colors)), group("fx-frame-b", mapRects(rowsB, colors))];
}

// 입자 하나: 바깥 g 가 자리(transform 속성), 안쪽 g 가 CSS 움직임(transform 애니메이션)이라 서로 덮지 않는다
function particle(effect, index, colors) {
  const count = effect.at.length;
  const [x, y] = effect.at[index];
  const rows = effect.sprites ? effect.sprites[index % effect.sprites.length] : effect.sprite;
  const delay = Math.floor((index * FX_DELAYS) / count);
  const moving = group(`fx-particle fx-${effect.motion} fx-delay-${delay}`, frameRects(rows, effect.spriteB, colors));
  const place = svgNode("g", { transform: `translate(${x} ${y})` });
  place.append(moving);
  return place;
}

// 앉은 자세에서 몸 위(키보드와 같은 가로)에 걸치는 그림은 키보드 위까지만. 8차 오라는 몸 너비 한 장이라
// 함께 키보드 위까지 잘린다(그 아래는 키보드·책상이 가려 보이지 않는 자리)
function seatedRows(rows, [x, y], pose) {
  const overBody = x <= BODY_COLUMNS[1] && x + rows[0].length - 1 >= BODY_COLUMNS[0];
  return pose === "sitting" && overBody ? rows.slice(0, Math.max(0, SEATED_TORSO_END - y)) : rows;
}

// 몸에 붙는 이펙트(worn): 예전처럼 a·b 두 프레임 자리에 깜박
function wornParts(effect, colors, { busy, pose }) {
  const sprites = { a: effect.sprite, b: effect.spriteB || effect.sprite };
  return ["a", "b"].map((key) => group(`char-effect fx-frame-${key}${busy}`, effect[key].map(([x, y]) => {
    const rows = seatedRows(sprites[key], [x, y], pose);
    const sprite = group("fx-sprite", mapRects(rows, colors));
    sprite.setAttribute("transform", `translate(${x} ${y})`);
    return sprite;
  })));
}

function effectParts(art, pose) {
  const effect = EFFECTS[art.look.effect];
  if (!effect || pose === "face" || MOVING_POSES.has(pose)) return [];
  // 불꽃처럼 바쁠 때만 보이는 이펙트는 표시만 해 두고 CSS(.on-fire)가 고른다
  const busy = effect.busyOnly ? " fx-busy-only" : "";
  const { colors } = art;  // palette 에 FX_COLORS 가 들어 있다(8차 F80)
  if (effect.motion === "worn") return wornParts(effect, colors, { busy, pose });
  return [group(`char-effect${busy}`, effect.at.map((_, index) => particle(effect, index, colors)))];
}

const BACK_POSES = new Set(["standing", "writing", "walking-back", "warming", "tilt"]);
const SIDE_POSES = new Set(["walking-side", "carrying-side", "standing-side", "sitting-side", "eating-side"]);

function viewOf(pose) {
  if (SIDE_POSES.has(pose)) return "side";
  return BACK_POSES.has(pose) ? "back" : "front";
}

export function drawCharacter(character, pose = "sitting", label = "") {
  const look = lookOf(character);
  const art = { character, look, colors: palette(look), view: viewOf(pose) };
  const height = { face: FACE_ROWS, sitting: TABLE_ROWS }[pose] || GRID_H;
  const svg = svgNode("svg", { viewBox: `0 0 ${GRID_W} ${height}`, class: `char char-${pose}`, role: "img" });
  if (label) svg.setAttribute("aria-label", label);
  else svg.setAttribute("aria-hidden", "true");
  if (look.trail !== "none") svg.dataset.trail = look.trail;  // walk.js 가 걸을 때 읽는다
  const head = group("char-head", [...headParts(art), ...faceParts(art, pose)]);
  if (pose === "face") svg.append(head);
  else svg.append(group("char-all", [...bodyParts(art, pose), head, ...frontParts(art, pose)]));
  if (pose === "carrying") svg.append(layerGroup(art, [NOTE_ABOVE], "char-note"));
  const effects = effectParts(art, pose);
  if (effects.length) {
    svg.setAttribute("overflow", "visible");  // 머리 위·몸 옆으로 나가는 이펙트가 잘리지 않게
    svg.append(...effects);
  }
  return svg;
}

// 걸음 자국 픽셀 그림 (5차 F63 · 7차 F72): walk.js 가 찍는 자국과 매점·옷장 견본이 함께 쓴다. 잔상처럼 그림이 없으면 null.
// 둘째 프레임(b)이 있으면 두 그룹을 CSS 가 번갈아 보인다
export function drawTrailSprite(kind) {
  const trail = TRAILS[kind];
  if (!trail) return null;
  const svg = pixelSvg(trail.a, "trail-art");
  svg.classList.remove("char");  // 캐릭터 그림 규칙(.char 크기 등)을 타지 않게
  const colors = { ...FIXED_COLORS, ...ART_COLORS, ...FX_COLORS };
  if (!trail.b) {
    svg.append(...mapRects(trail.a, colors));
    return svg;
  }
  svg.append(group("trail-frame-a", mapRects(trail.a, colors)), group("trail-frame-b", mapRects(trail.b, colors)));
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

export function mapRects(rows, colors, swap = {}) {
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

// 픽셀 지도 한 장을 SVG 로. --cells 는 CSS 가 칸 크기(--cell)를 곱해 너비를 정하는 데 쓴다
// (CSP 가 style 속성 글자를 막으므로 CSSOM 으로 넣는다)
export function pixelSvg(rows, className, top = 0) {
  const width = rows[0].length;
  const svg = svgNode("svg", { viewBox: `0 ${-top} ${width} ${rows.length + top}`, class: `char ${className}`,
    "aria-hidden": "true" });
  svg.style.setProperty("--cells", String(width));
  return svg;
}

// 책상 위 컴퓨터(F38: 노트북 무료·모니터 1대·2대)의 뒷면. 화면은 앉은 사람 쪽을 보므로 이쪽에서는 뒷판과 받침대만 보인다.
// 켜져 있으면 뒷판 귀퉁이의 전원 불(초록)이 깜박인다
export function drawMonitor(on, kind = "laptop") {
  const monitor = MONITORS[kind] || MONITORS.laptop;
  const svg = pixelSvg(monitor.rows, `monitor monitor-${kind} ${on ? "monitor-on" : "monitor-off"}`);
  svg.append(...mapRects(monitor.rows, MONITOR_COLORS));
  const [x, y] = monitor.led;
  if (on) svg.append(group("power-led", [svgNode("rect", { x, y, width: 1, height: 1, fill: MONITOR_COLORS.g })]));
  return svg;
}

// 책상 위 물건(F38: 피규어·마실 것·먹을 것·장식). 따뜻한 마실 것은 위로 김이 두 프레임 모락모락
const ITEM_COLORS = { ...FIXED_COLORS, ...ART_COLORS };
const STEAM_ROWS = STEAM[0].length;

// 가로 무늬를 span 칸까지 되풀이한다(빈 줄은 그대로)
function tileRows(rows, span) {
  return rows.map((row) => (row ? row.repeat(Math.ceil(span / row.length)).slice(0, span) : row));
}

// span: 모니터 너비로 늘어나는 물건(SPAN_ITEMS, 6차 F70 꼬마전구)을 그 칸 수만큼 그린다. 없으면 그림 그대로
export function drawDeskItem(itemId, { span = 0 } = {}) {
  const art = DESK_ITEMS[itemId];
  if (!art) return null;
  const stretch = span && SPAN_ITEMS.has(itemId) ? (rows) => tileRows(rows, span) : (rows) => rows;
  const rows = stretch(art);
  const hot = HOT_DRINKS.has(itemId);
  const svg = pixelSvg(rows, `desk-item desk-item-${itemId}`, hot ? STEAM_ROWS : 0);
  // 책상 위 크기(6차 F66): 그림 한 칸 = 캐릭터 칸 × (실제 높이 ÷ 줄 수). 진열대·고르기 칸은 CSS 가 따로 정한다
  const height = DESK_ITEM_HEIGHT[itemId];
  if (height) svg.style.setProperty("--item-scale", (height / rows.length).toFixed(3));
  svg.append(...mapRects(rows, ITEM_COLORS));
  if (hot) {
    STEAM.forEach((steam, index) => {
      const puff = group(`steam steam-${index ? "b" : "a"}`, mapRects(steam, ITEM_COLORS));
      puff.setAttribute("transform", `translate(1 ${-STEAM_ROWS})`);
      svg.append(puff);
    });
  }
  // 꼬마전구(5차 F62): 전구 색 두 프레임을 CSS 가 번갈아 보인다 (움직임 줄이기면 첫 프레임만)
  (BLINKS[itemId] || []).forEach((frame, index) => {
    svg.append(group(`blink blink-${index ? "b" : "a"}`, mapRects(stretch(frame), ITEM_COLORS)));
  });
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
