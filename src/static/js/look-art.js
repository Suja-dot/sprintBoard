// 2단계 꾸미기 그림 (F34·F37, 2026-12-10). character.js 의 16×22 칸 픽셀 지도와 같은 방식이다.
// 지도 글자는 character.js 와 같고, 여기서 더 쓰는 글자:
//   Q 무늬(털색을 어둡게)  U 옷 밝은색  V 옷 어두운색  (이 셋은 사람마다 색에서 계산)
//   소문자는 정해진 색: k 비니 q 비니 띠 b 청색 g 금색 r 산타 빨강 w 털 흰색 n 뿔 갈색 y 부리 주황
//   z 공룡 초록 x 공룡 배 i 눈송이 하늘 d 분홍 안쪽 c 커피 u 반죽 p 버블 s 선인장 초록
// 4차(F55) 둘째 묶음도 같은 글자만 쓴다 (L·K·D 회색, T 하늘, Y 연노랑은 character.js 의 고정 색)

export const layer = (y, rows) => ({ y, rows });

export const ART_COLORS = {
  k: "#6cc3b5", q: "#3f8f84", b: "#4f7cd9", g: "#ffcf3f", r: "#e04b4b", w: "#fbf7f0", n: "#8a5a34",
  y: "#ff9e3d", z: "#78c46e", x: "#c6eeb4", i: "#9fd8ff", d: "#ffa3bf", c: "#7b4a2c", u: "#e8b06a",
  p: "#3b2f3a", s: "#5cae5a",
};

// --- 머리 모양 (사람) -------------------------------------------------------------------------
// front: 앞모습에서 얼굴 위에 · behind: 앞모습에서 얼굴 뒤에(머리 뒤로 삐져나온 꼬리)
// back: 뒷모습에서 뒤통수 아래에 · backTop: 뒷모습에서 뒤통수 위에 · side: 옆모습
const SHORT_TOP = ["....OOOOOOOO....", "...OHHHHHHHHO...", "..OHHHHHHHHHHO.."];
const SIDE_TOP = ["....OOOOOOOO....", "...OHHHHHHHHO...", "..OHHHHHHHHHHO.."];

export const HAIR_EXTRA = {
  long: {
    front: [layer(3, [...SHORT_TOP, "..OHH......HHO..", "..OH........HO..", "..OH........HO..",
      "..OH........HO..", "..OH........HO..", ".OHH........HHO.", ".OHH........HHO.", ".OHH........HHO.",
      ".OOO........OOO."])],
    back: [layer(11, ["..OHHHHHHHHHHO..", "..OHHHHHHHHHHO..", "..OHHHHHHHHHHO..", "..OHHHHHHHHHHO..",
      "...OOOOOOOOOO..."])],
    side: [layer(3, [...SIDE_TOP, "..OHHHHHHHHH....", "..OHHHHHHO......", "..OHHHHHHO......",
      "..OHHHHHHO......", "..OHHHHHHO......", "..OHHHHHHO......", "..OHHHHHO.......", "..OHHHHO........",
      "..OOOOO........."])],
  },
  ponytail: {
    front: [layer(3, [...SHORT_TOP, "..OHH......HHO..", "..OH........HO.."])],
    behind: [layer(4, ["............OOO.", "...........OHHHO", "............OHHO", "............OHHO",
      ".............OHO", ".............OO."])],
    backTop: [layer(8, [".....OOOOOO.....", "......ORRO......", "......OHHO......", "......OHHO......",
      "......OHHO......", ".......OO......."])],
    side: [layer(3, [...SIDE_TOP, "..OHHHHHHHHH....", "..OHHHHH........", "..OHHHH.........", "..OHHH..........",
      "...OH..........."]), layer(5, ["ORRO............", "OHHO............", ".OHO............", ".OHO............",
      "..OO............"])],
  },
  pigtails: {
    front: [layer(3, [...SHORT_TOP, "..OHH......HHO..", "..OH........HO.."])],
    behind: [layer(6, [".OR..........RO.", "OHHO........OHHO", "OHHO........OHHO", "OHHO........OHHO",
      ".OO..........OO."])],
    backTop: [layer(6, [".OR..........RO.", "OHHO........OHHO", "OHHO........OHHO", "OHHO........OHHO",
      ".OO..........OO."])],
    side: [layer(3, [...SIDE_TOP, "..OHHHHHHHHH....", "..OHHHHH........", "..OHHHH.........", "..OHHH..........",
      "...OH..........."]), layer(6, ["ORO.............", "OHHO............", "OHHO............", "OHHO............",
      ".OO............."])],
  },
  spiky: {
    front: [layer(1, ["...O..O..O..O...", "..OHOOHOOHOOHO..", "...OHHHHHHHHO...", "..OHHHHHHHHHHO..",
      "..OHHHHHHHHHHO..", "..OH.H....H.HO..", "..OH........HO.."])],
    backTop: [layer(1, ["...O..O..O..O...", "..OHOOHOOHOOHO.."])],
    side: [layer(1, ["....O..O..O.....", "...OHOOHOOHO....", "...OHHHHHHHHO...", "..OHHHHHHHHHHO..",
      "..OHHHHHHHHH....", "..OHHHHH........", "..OHHHH.........", "..OHHH..........", "...OH..........."])],
  },
  buzz: {
    front: [layer(3, SHORT_TOP)],
    side: [layer(3, [...SIDE_TOP.slice(0, 2), "..OHHHHHHHHHO...", "..OHHHH........."])],
  },
  bowl: {
    front: [layer(3, ["....OOOOOOOO....", "...OHHHHHHHHO...", "..OHHHHHHHHHHO..", "..OHOOOOOOOOHO..",
      "..OH........HO..", "..OH........HO..", "..OO........OO.."])],
    side: [layer(3, [...SIDE_TOP, "..OHHHHHHHHHOO..", "..OHHHHHHO......", "..OHHHHHHO......",
      "..OOOOOOOO......"])],
  },
};

// --- 동물 4종 (F34) ---------------------------------------------------------------------------
// ears: 앞모습 귀 {behind, front} · earsSide: 옆모습 귀 · muzzle/muzzleSide: 주둥이(없으면 기본)
// face/faceSide: 얼굴에 덧그림(판다 눈 무늬·펭귄 머리 덮개) · whiteFace: 얼굴 바탕(F)을 흰 털로
export const SPECIES_EXTRA = {
  hamster: {
    ears: { behind: layer(2, ["..OO........OO..", ".OHBO......OBHO.", "..OO........OO.."]) },
    earsSide: { behind: layer(1, [".....OO.........", "....OHBO........", ".....OO........."]) },
  },
  penguin: {
    whiteFace: true,
    ears: {},
    earsSide: {},
    face: layer(3, ["....OOOOOOOO....", "...OHHHHHHHHO...", "..OHHHHHHHHHHO..", "..OHHFFFFFFHHO..",
      "..OHFFFFFFFFHO..", "..OHFFFFFFFFHO..", "..OHFFFFFFFFHO..", "...OHFFFFFFHO..."]),
    faceSide: layer(3, ["....OOOOOOOO....", "...OHHHHHHHHO...", "..OHHHHHHHHHHO..", "..OHHHHHH.......",
      "..OHHHHH........", "..OHHHHH........", "..OHHHHHH.......", "...OHHHHHH......"]),
    muzzle: layer(9, [".......yy.......", "......OyyO......"]),
    muzzleSide: layer(8, ["...........yyyO.", "............OO.."]),
  },
  fox: {
    ears: { behind: layer(0, [".OO..........OO.", ".OHO........OHO.", ".OHHO......OHHO.", ".OHBHO....OHBHO.",
      ".OHHHO....OHHHO."]) },
    earsSide: { behind: layer(0, ["......OO........", "......OHO.......", "......OHHO......", "......OHBHO.....",
      "......OHHHO....."]) },
    muzzle: layer(8, ["...W.WWWWWW.W...", "....WWWEEWWW....", ".....WWWWWW....."]),
    muzzleSide: layer(8, ["..........WWWEO.", "..........WWWO.."]),
  },
  panda: {
    whiteFace: true,
    whiteBack: true,  // 뒤통수도 흰 털(귀만 검게)
    ears: { behind: layer(2, [".OOO........OOO.", "OHHHO......OHHHO", "OHHHO......OHHHO", ".OOO........OOO."]) },
    earsSide: { behind: layer(0, [".....OOO........", "....OHHHO.......", "....OHHHO.......", ".....OOO........"]) },
    face: layer(6, ["....HH....HH....", "...HHH....HHH...", "....H......H...."]),
    faceSide: layer(6, ["..........HH....", ".........HHH....", "..........H....."]),
  },
};

// --- 눈 (앞모습 7째 줄이 기본 눈) ----------------------------------------------------------------
// 기본 눈 칸(5·10)을 지울 때는 얼굴 바탕(F)으로 덮는다
export const EYES_FRONT = {
  round: [layer(7, [".....E....E....."])],
  smile: [layer(6, [".....E....E....."]), layer(7, ["....EFE..EFE...."])],
  sleepy: [layer(7, ["....EE....EE...."])],
  // 2×2 큰 눈. 옆머리(3·4칸, 11·12칸)에 가리지 않게 안쪽으로 한 칸씩
  sparkle: [layer(6, [".....WE..EW....."]), layer(7, [".....EE..EE....."])],
};
export const EYES_SIDE = {
  round: [layer(7, ["...........E...."])],
  smile: [layer(6, ["...........E...."]), layer(7, ["..........EFE..."])],
  sleepy: [layer(7, ["..........EE...."])],
  sparkle: [layer(6, ["..........WE...."]), layer(7, ["..........EE...."])],
};

// --- 안경 -------------------------------------------------------------------------------------
export const GLASSES_FRONT = {
  round: layer(6, ["....OOO..OOO....", "...OWEWOOWEWO...", "....OOO..OOO...."]),
  square: layer(6, ["...OOOO..OOOO...", "...OWEWOOWEWO...", "...OOOO..OOOO..."]),
  horn: layer(6, ["..OOOOOOOOOOOO..", "...OWEWOOWEWO...", "....OOO..OOO...."]),
  half: layer(7, ["...OWEWOOWEWO...", "....OOO..OOO...."]),
};
export const GLASSES_SIDE = {
  round: layer(6, ["..........OOO...", "........OOWEO...", "..........OOO..."]),
  square: layer(6, ["..........OOOO..", "........OOWEO...", "..........OOOO.."]),
  horn: layer(6, ["........OOOOOO..", "........OOWEO...", "..........OOO..."]),
  half: layer(7, ["........OOWEO...", "..........OOO..."]),
};

// --- 모자·소품 (상점, F37) ---------------------------------------------------------------------
// {front, back, side}. back 이 없으면 front 를 쓴다
export const HATS_EXTRA = {
  beanie: {
    front: layer(1, [".......ww.......", "......OwwO......", "....OOkkkkOO....", "...OkkkkkkkkO...",
      "..OkkkkkkkkkkO..", "..OqqqqqqqqqqO.."]),
    side: layer(1, ["....ww..........", "...OwwO.........", "...OOkkkkOO.....", "..OkkkkkkkkO....",
      "..OkkkkkkkkkO...", "..OqqqqqqqqqqO.."]),
  },
  cap: {
    front: layer(2, ["....OOOOOOOO....", "...ObbbbbbbbO...", "..ObbbbWWbbbbO..", "..ObbbbbbbbbbO..",
      ".OOOOOOOOOOOOOO."]),
    back: layer(2, ["....OOOOOOOO....", "...ObbbbbbbbO...", "..ObbbbbbbbbbO..", "..ObbbbbbbbbbO..",
      "..OOOOObbOOOOO.."]),
    side: layer(2, ["....OOOOOOOO....", "...ObbbbbbbbO...", "..ObbbbbbbbbbO..", "..OOOOOOOOOOOOOO",
      "..........OOOOO."]),
  },
  cat_ears: {
    front: layer(1, ["..OO........OO..", "..OdO......OdO..", "..OAAAAAAAAAAO.."]),
    side: layer(1, ["......OO........", "......OdO.......", "....OAAAAAAO...."]),
  },
  crown: {
    front: layer(0, ["...O...OO...O...", "..OgO.OggO.OgO..", "..OggOggggOggO..", "..OgggggggggggO.",
      "..OgRggggggRggO.", "..OOOOOOOOOOOOO."]),
    side: layer(0, ["....O...O.......", "...OgO.OgO......", "...OgggggggO....", "...OgggggggO....",
      "...OgRgggggO....", "...OOOOOOOOO...."]),
  },
  santa_hat: {
    front: layer(0, ["..........Oww...", ".........OrrO...", "......OOOrrO....", "....OOrrrrrO....",
      "...OrrrrrrrrO...", "..OwwwwwwwwwwO..", "..OwwwwwwwwwwO.."]),
    side: layer(0, ["Oww.............", ".OrrO...........", "..OrrOOOO.......", "...OrrrrrOO.....",
      "...OrrrrrrrrO...", "..OwwwwwwwwwwO..", "..OwwwwwwwwwwO.."]),
  },
  sprout_pin: {
    front: layer(0, ["......OO.OO.....", ".....OssOssO....", "......OOsOO.....", "........s......."]),
    side: layer(0, ["....OO.OO.......", "...OssOssO......", "....OOsOO.......", "......s........."]),
  },
  straw_hat: {
    front: layer(1, [".....OOOOOO.....", "....OuuuuuuO....", "....OrrrrrrO....", "OOOOuuuuuuuuOOOO",
      "OuuuuuuuuuuuuuuO", ".OOOOOOOOOOOOOO."]),
    side: layer(1, ["....OOOOOO......", "...OuuuuuuO.....", "...OrrrrrrO.....", "OOOuuuuuuuuOOOO.",
      "OuuuuuuuuuuuuuuO", ".OOOOOOOOOOOOOO."]),
  },
  // 선글라스: 뒷모습에서는 다리 끝만
  sunglasses: {
    front: layer(6, ["..OOOOOOOOOOOO..", "..OpWpOOOOpWpO..", "...OOO....OOO..."]),
    back: layer(7, ["..O..........O.."]),
    side: layer(6, ["........OOOOOO..", "........OOpWpO..", "..........OOO..."]),
  },
  earmuffs: {
    front: layer(2, ["....OOOOOOOO....", "...OrrrrrrrrO...", "..Or........rO..", "..Or........rO..",
      "OwwwO......OwwwO", "OwwwO......OwwwO", "OwwwO......OwwwO", ".OOO........OOO."]),
    side: layer(2, ["....OOOOOOOO....", "...OrrrrrrrrO...", ".......Or.......", ".......Or.......",
      ".....OwwwO......", ".....OwwwO......", ".....OwwwO......", "......OOO......."]),
  },
  reindeer: {
    front: layer(0, ["O.O..........O.O", "OnO.O......O.OnO", ".OnOnO....OnOnO.", "..OnnO....OnnO..",
      "...OnO....OnO...", "...OOOOOOOOOO..."]),
    side: layer(0, ["....O.O.........", "....OnOO........", ".....OnnO.......", "......OnO.......",
      "....OOOOOOO....."]),
  },
  // 5차(F63) 셋째 묶음: 베레모·안전모·셰프 모자·고글·개구리 모자·토끼 귀·꽃 화관·해적·우산·마법사·방울 털모자
  beret: {
    front: layer(1, ["........OO......", "...OOOOOrrOOO...", "..OrrrrrrrrrrO..", ".OrrrrrrrrrrrrO.",
      "..OOOOOOOOOOOO.."]),
    side: layer(1, ["......OO........", "..OOOOrrOOO.....", ".OrrrrrrrrrO....", "OrrrrrrrrrrrrO..",
      ".OOOOOOOOOOOO..."]),
  },
  hard_hat: {
    front: layer(1, ["......OOOO......", "....OOgggWOO....", "...OggggggWgO...", "..OggggggggggO..",
      ".OOOOOOOOOOOOOO."]),
    side: layer(1, ["....OOOO........", "..OOgggWOO......", ".OgggggggWgO....", ".OggggggggggO...",
      ".OOOOOOOOOOOOOO."]),
  },
  chef_hat: {
    front: layer(0, ["....OO.OO.OO....", "...OWWOWWOWWO...", "...OWWWWWWWWO...", "...OWWWWWWWWO...",
      "..OLLLLLLLLLLO.."]),
    side: layer(0, ["...OO.OO.OO.....", "..OWWOWWOWWO....", "..OWWWWWWWWO....", "..OWWWWWWWWO....",
      "..OLLLLLLLLLLO.."]),
  },
  // 고글: 이마 위에 걸친다. 뒷모습은 끈만
  goggles: {
    front: layer(3, ["..OOOOOOOOOOOO..", "..OTiTO..OTiTO..", "..OTTTOOOOTTTO..", "...OOO....OOO..."]),
    back: layer(4, ["..OOOOOOOOOOOO.."]),
    side: layer(3, ["........OOOOO...", "........OTiTO...", "..OOOOOOOTTTO...", ".........OOO...."]),
  },
  frog_hat: {
    front: layer(0, ["...OOO....OOO...", "..OWpWO..OWpWO..", "..OzzzOOOOzzzO..", ".OzzzzzzzzzzzzO.",
      ".OxxxxxxxxxxxxO.", "..OOOOOOOOOOOO.."]),
    side: layer(0, ["......OOO.......", ".....OWpWO......", "....OOzzzOO.....", "..OzzzzzzzzzO...",
      "..OxxxxxxxxxxO..", "..OOOOOOOOOOOO.."]),
  },
  bunny_ears: {
    front: layer(0, ["...OO......OO...", "..OWdO....OWdO..", "..OWdO....OWdO..", "..OWdO....OWdO..",
      "..OAAAAAAAAAAO.."]),
    side: layer(0, [".....OO.........", "....OWdO........", "....OWdO........", "....OWdO........",
      "...OAAAAAAO....."]),
  },
  flower_crown: {
    front: layer(2, ["..RR.YY.dd.RR...", "..OzzzzzzzzzzO.."]),
    side: layer(2, [".....RR.YY.dd...", "....OzzzzzzzzO.."]),
  },
  pirate_hat: {
    front: layer(1, ["....OOOOOOOO....", "...OppppppppO...", "..OppppWWppppO..", "..OppppWWppppO..",
      ".OppppppppppppO.", "OOggggggggggggOO"]),
    side: layer(1, ["...OOOOOOO......", "..OpppppppO.....", "..OppWWpppO.....", ".OpppppppppO....",
      "OppppppppppppO..", "OggggggggggggggO"]),
  },
  umbrella_hat: {
    front: layer(0, [".......OO.......", "....OORRYYOO....", "..ORRRYYkkkbbO..", ".ORRRRYYkkkbbbO.",
      ".OO.OO.OO.OO.OO.", "...O........O..."]),
    side: layer(0, ["......OO........", "...OORRYYOO.....", ".ORRRYYkkkbbO...", "ORRRRYYkkkbbbO..",
      "OO.OO.OO.OO.OO..", "....O....O......"]),
  },
  wizard_hat: {
    front: layer(0, ["........OO......", ".......ObbO.....", "......ObbgbO....", ".....ObbbbbbO...",
      "....ObbgbbbbbO..", "OggggggggggggggO"]),
    side: layer(0, [".......OO.......", "......ObbO......", ".....ObbgbO.....", "....ObbbbbbO....",
      "...ObbgbbbbbO...", "OggggggggggggggO"]),
  },
  pompom_beanie: {
    front: layer(0, [".......ww.......", "......OwwO......", "....OOrrrrOO....", "...OrwrwrwrwO...",
      "..OrrrrrrrrrrO..", "..OwwwwwwwwwwO.."]),
    side: layer(0, ["....ww..........", "...OwwO.........", "...OOrrrrOO.....", "..OrwrwrwrwO....",
      "..OrrrrrrrrrO...", "..OwwwwwwwwwwO.."]),
  },
};

// --- 무늬 (동물, F34) ---------------------------------------------------------------------------
// 머리 격자에서 털(F·H) 칸만 Q 로 다시 칠한다. 양말은 손·발(S)을 흰색으로 (palette 에서)
export const PATTERN_MASKS = {
  spots: {
    front: layer(4, ["....QQ..........", "...QQ.......QQ..", "............QQ..", "................",
      "................", "..Q.............", "..QQ............"]),
    back: layer(4, ["....QQ......Q...", "...QQ......QQQ..", "........QQ......", "...Q....QQ......",
      "..QQ..........Q.", ".............QQ."]),
    side: layer(4, ["....QQ..........", "...QQQ..........", "....Q...........", "..Q.............",
      "..QQ............"]),
  },
  stripes: {
    front: layer(4, ["......Q.Q.......", ".....Q.Q.Q......", "..Q..........Q..", "..QQ........QQ.."]),
    back: layer(4, ["...QQQQQQQQQQ...", "................", "..QQQQQQQQQQQQ..", "................",
      "..QQQQQQQQQQQQ..", "................", "...QQQQQQQQQQ..."]),
    side: layer(4, ["...Q.Q.Q........", "................", "..Q.Q.Q.........", "................",
      "..Q.Q.Q........."]),
  },
};

// --- 옷 (상점, F37): 자세마다 따로 그리지 않고 몸의 옷 칸(C)을 다시 칠한다 ------------------------
// (x, y, view) → 바꿀 글자 또는 null(그대로). 몸통은 12째 줄부터, 가운데는 7·8칸
const middle = (x) => x === 7 || x === 8;
export const OUTFIT_RULES = {
  hoodie: (x, y) => {
    if (y === 12) return "V";
    if ((x === 6 || x === 9) && (y === 13 || y === 14)) return "W";
    if (y === 16 && x >= 5 && x <= 10) return "V";
    return null;
  },
  stripe_knit: (x, y) => (y % 2 === 0 ? "U" : null),
  overalls: (x, y) => (y >= 15 || x === 5 || x === 10 ? "b" : null),
  shirt_tie: (x, y) => (middle(x) && y >= 13 ? "C" : "W"),
  blazer: (x, y) => {
    if (middle(x) && y === 12) return "W";
    if (middle(x) && (y === 13 || y === 14)) return "R";
    if ((x === 6 || x === 9) && (y === 12 || y === 13)) return "V";
    return null;
  },
  dino_pajama: (x, y, view) => {
    if (view === "back" && middle(x) && y % 2 === 0) return "x";  // 등에 가시
    if (view !== "back" && x >= 6 && x <= 9 && y >= 13) return "x";  // 배
    return "z";
  },
  santa_suit: (x, y) => {
    if (y === 12) return "w";
    if (y === 15 && x >= 3 && x <= 12) return middle(x) ? "g" : "O";  // 허리띠 (팔은 빼고)
    return "r";
  },
  // 4차(F55): 하늘색 체크, 단추 달린 노란 우비, 하얀 우주복(가슴 조종판), 눈꽃 줄 스웨터
  check_shirt: (x, y) => {
    const vertical = x % 3 === 0;
    const horizontal = y % 3 === 0;
    if (vertical && horizontal) return "b";
    return vertical || horizontal ? "i" : "w";
  },
  raincoat: (x, y) => {
    if (y === 16) return "y";
    if (middle(x) && y >= 13 && y % 2 === 1) return "O";
    return "g";
  },
  spacesuit: (x, y) => {
    if (y === 12 || y === 16) return "L";
    if (x >= 6 && x <= 9 && (y === 13 || y === 14)) return x === 7 && y === 13 ? "R" : "b";
    return "w";
  },
  snow_sweater: (x, y) => {
    if (y === 12 || y === 16) return "w";
    if (y === 14) return x % 2 === 0 ? "w" : "z";
    return "r";
  },
  // 5차(F63) 셋째 묶음: 입던 옷(C) 위에 두르는 것(앞치마·실험 가운)은 그 칸만 바꾼다
  apron: (x, y) => {
    if (y === 12 && (x === 6 || x === 9)) return "w";
    if (x >= 5 && x <= 10 && y >= 13) return y === 15 && middle(x) ? "d" : "w";
    return null;
  },
  tracksuit: (x, y) => {
    if (x === 5 || x === 10) return "W";
    if (y === 12 && middle(x)) return "W";
    return "N";
  },
  aloha_shirt: (x, y) => {
    if ((x + y * 3) % 4 === 0) return "R";
    if ((x * 3 + y) % 7 === 1) return "Y";
    return "k";
  },
  soccer_kit: (x, y) => {
    if (y === 12 || y === 16) return "W";
    if (x >= 6 && x <= 9 && (y === 13 || y === 14)) return middle(x) ? "W" : "r";
    return "r";
  },
  lab_coat: (x, y) => {
    if (middle(x) && y <= 13) return null;  // 가운 깃 사이로 입던 옷
    if (y === 16) return "L";
    return x === 6 && y === 15 ? "L" : "W";
  },
  chef_coat: (x, y) => {
    if (y === 12) return "L";
    if ((x === 6 || x === 9) && (y === 13 || y === 15)) return "K";
    return "W";
  },
  hanbok: (x, y) => {
    if (y <= 13) return x === 8 && y === 13 ? "r" : "Y";  // 노랑 저고리와 고름
    return "r";  // 빨강 치마
  },
  tuxedo: (x, y) => {
    if (middle(x) && y === 12) return "O";  // 나비넥타이
    if ((middle(x) && (y === 13 || y === 14)) || ((x === 6 || x === 9) && y === 12)) return "W";
    return "p";
  },
  bear_suit: (x, y, view) => (view !== "back" && x >= 6 && x <= 9 && y >= 13 && y <= 15 ? "u" : "n"),
  reindeer_pajama: (x, y, view) => {
    if (middle(x) && y === 12) return "r";  // 빨간 코 단추
    if (view !== "back" && x >= 6 && x <= 9 && y >= 13) return "w";
    return "c";
  },
};

// --- 주변 이펙트 (상점, F37): 캐릭터 둘레에 두 프레임으로 ---------------------------------------
// sprite: 작은 픽셀 지도, a·b: 프레임마다 놓을 [x, y] (캐릭터 칸 기준, 머리 위는 음수)
export const EFFECTS = {
  sparkle: { sprite: [".g.", "ggg", ".g."], a: [[0, 3], [13, 8], [1, 15]], b: [[13, 2], [0, 10], [13, 15]] },
  hearts: { sprite: [".R.R.", "RRRRR", ".RRR.", "..R.."], a: [[11, 0]], b: [[12, -3]] },
  music: { sprite: ["..OO", "..O.", "..O.", "OOO.", "OO.."], a: [[12, 0]], b: [[0, -2]], workingOnly: true },
  snowflakes: { sprite: ["i.i", ".i.", "i.i"], a: [[1, 1], [13, 5], [2, 12]], b: [[12, 0], [0, 7], [13, 13]] },
  // 4차(F55): 머리 위 먹구름(비·번개), 둥실 비눗방울, 불꽃 — 불꽃은 진행중 일이 3개 넘을 때만 보인다(busyOnly:
  // 교실 사람 노드의 .on-fire, 매점·꾸미기 미리보기에서는 늘 보인다)
  storm_cloud: { sprite: [".KKKK..", "KDDDDKK", "DDDDDDD", ".i.i.g."], a: [[4, -4]], b: [[5, -5]] },
  bubbles: { sprite: [".ii.", "iW.i", "i..i", ".ii."], a: [[0, 4], [12, 10], [2, 15]], b: [[1, 2], [13, 7], [0, 12]] },
  // 불꽃은 머리 양옆에 (책상에서 일할 때 몸은 모니터에 가린다)
  fire: { sprite: ["..r.", ".rr.", "ryrr", "rygr", ".gg."], a: [[0, 4], [12, 3]], b: [[0, 3], [12, 5]],
    busyOnly: true },
  // 5차(F63): 셋째 묶음. spriteB 가 있으면 둘째 프레임은 그 모양(날갯짓·전구 번갈아 켜기)
  zzz: { sprite: ["NNN", "..N", ".N.", "NNN"], a: [[11, 1]], b: [[13, -2]] },
  exclaim: { sprite: ["rr", "rr", "rr", "..", "rr"], a: [[12, -1]], b: [[12, -2]] },
  wifi: { sprite: [".bbbbb.", "b.....b", "..bbb..", ".b...b.", "...b..."],
    spriteB: [".......", ".......", "..bbb..", ".b...b.", "...b..."], a: [[10, -4]], b: [[10, -4]] },
  sparks: { sprite: ["..g", ".g.", "ggg", ".g.", "g.."], a: [[0, 2], [13, 9]], b: [[13, 1], [0, 11]] },
  leaves: { sprite: ["..y", ".yy", "yn."], a: [[1, 2], [13, 9], [2, 15]], b: [[0, 5], [12, 12], [3, 18]] },
  butterflies: { sprite: ["d.d", ".O.", "d.d"], spriteB: [".d.", ".O.", ".d."], a: [[0, 4], [13, 1]],
    b: [[1, 3], [12, 2]] },
  fireflies: { sprite: ["YY", "YY"], spriteB: ["gg", "gg"], a: [[1, 4], [14, 2], [0, 12], [14, 15]],
    b: [[2, 6], [13, 4], [1, 10], [13, 17]] },
  cherry_blossom: { sprite: [".d.", "dWd", ".d."], a: [[0, 2], [13, 7], [1, 14]], b: [[1, 5], [12, 10], [0, 17]] },
  mini_rainbow: { sprite: ["..rrrr..", ".ryyyyr.", "ryzzzzyr", "yz....zy", "z......z"], a: [[4, -5]], b: [[4, -6]] },
  orbit_stars: { sprite: [".g.", "gYg", ".g."], a: [[1, 1], [12, 5]], b: [[12, 0], [1, 6]] },
  halo: { sprite: [".gggg.", "gY..Yg", ".gggg."], a: [[5, -1]], b: [[5, -2]] },
  coin_rain: { sprite: [".gg.", "gYYg", "gYYg", ".gg."], spriteB: [".g..", ".Y..", ".Y..", ".g.."],
    a: [[0, 0], [12, 6], [1, 13]], b: [[1, 3], [13, 10], [0, 16]] },
  aura: { sprite: ["i", "T", "i", "T", "i", "T", "i", "T", "i", "T"],
    spriteB: ["T", "i", "T", "i", "T", "i", "T", "i", "T", "i"], a: [[0, 8], [15, 8]], b: [[0, 8], [15, 8]] },
  fairy_lights: { sprite: ["OOOOOOOOOOOOOOOO", ".r...b...r...b..", ".r...b...r...b.."],
    spriteB: ["OOOOOOOOOOOOOOOO", "...g...k...g...k", "...g...k...g...k"], a: [[0, 11]], b: [[0, 11]] },
};

// --- 걸음 자국 픽셀 그림 (5차 F63) --------------------------------------------------------------------
// 걷는 발밑에 찍히는 작은 그림. a: 모양, b: (있으면) 둘째 프레임 — 같은 크기. 예전 자국 7개는 CSS 도형(character.css)
export const TRAILS = {
  paw_prints: { a: ["c.c.c", ".....", ".ccc.", "ccccc", ".ccc."] },
  smoke: { a: ["..LL.", ".LLLL", "LLLLL", ".KLL."], b: [".LL..", "LLLL.", "LLLLL", ".LLK."] },
  heart_steps: { a: [".R.R.", "RRRRR", ".RRR.", "..R.."] },
  puddles: { a: ["......", ".iiii.", "iTTTTi", ".iiii."], b: ["i....i", ".iiii.", "iTTTTi", ".iiii."] },
  note_steps: { a: ["..NN", "..N.", "..N.", "NNN.", "NN.."] },
  bubble_trail: { a: [".ii.", "iW.i", "i..i", ".ii."] },
  stardust: { a: ["..g..", ".gYg.", "..g.."], b: ["g...g", "..Y..", "g...g"] },
  sprouts: { a: ["zz.zz", ".zzz.", "..s..", "..s.."] },
  ribbon_trail: { a: ["dd..dd", "ddAAdd", "dd..dd"] },
  pixel_blocks: { a: ["bb.gg", "bb.gg", ".kk..", ".kk.."] },
  coin_trail: { a: [".gg.", "gYYg", "gYYg", ".gg."], b: [".g..", ".Y..", ".Y..", ".g.."] },
  lightning: { a: ["..gg", ".gg.", "gggg", ".gg.", "gg.."], b: ["..YY", ".YY.", "YYYY", ".YY.", "YY.."] },
  fire_steps: { a: ["..r.", ".rr.", "ryrr", "rygr", ".gg."], b: ["....", ".r..", ".ry.", "ryyr", ".gg."] },
  candy_cane: { a: [".rW.", "W..r", "...W", "...r", "...W"] },
};

// --- 내 책상 (상점, F38) -------------------------------------------------------------------------
// 모니터는 앉은 사람 쪽을 봐서 이쪽에서는 뒷면이 보인다. led: 켜져 있을 때 깜박이는 칸
export const MONITORS = {
  laptop: {
    rows: [".OOOOOOOOOO.", ".OLLLLLLLLO.", ".OLLLLLLLLO.", ".OLLLMMLLLO.", ".OLLLMMLLLO.", ".OLLLLLLLLO.",
      ".OLLLLLLLLO.", ".OOOOOOOOOO.", "OKKKKKKKKKKO", "OOOOOOOOOOOO"],
    led: [8, 6],
  },
  monitor_one: {
    rows: ["OOOOOOOOOOOO", "OLLLLLLLLLLO", "OMMMMMMMMMMO", "OMMMMDDMMMMO", "OMMMDDDDMMMO", "OMMMMDDMMMMO",
      "OMMMMMMMMMMO", "OOOOOOOOOOOO", "....ODDO....", "....ODDO....", "..OOOOOOOO.."],
    led: [9, 6],
  },
  monitor_two: {
    rows: ["OOOOOOOOOO.OOOOOOOOOO", "OLLLLLLLLO.OLLLLLLLLO", "OMMMMMMMMO.OMMMMMMMMO", "OMMMDDMMMO.OMMMDDMMMO",
      "OMMDDDDMMO.OMMDDDDMMO", "OMMMDDMMMO.OMMMDDMMMO", "OMMMMMMMMO.OMMMMMMMMO", "OOOOOOOOOO.OOOOOOOOOO",
      "...ODDO.......ODDO...", "...ODDO.......ODDO...", ".OOOOOOOO...OOOOOOOO."],
    led: [8, 6],
  },
  // 4차(F55): 아래가 좁아지는 곡면 모니터, 뒤가 불룩한 레트로 CRT(통풍구)
  monitor_curved: {
    rows: [".OOOOOOOOOOOOOO.", "OLLLLLLLLLLLLLLO", "OMMMMMMMMMMMMMMO", "OMMMMMMDDMMMMMMO", "OMMMMMDDDDMMMMMO",
      "OMMMMMMDDMMMMMMO", ".OMMMMMMMMMMMMO.", "..OOOOOOOOOOOO..", "......ODDO......", "....OOOOOOOO...."],
    led: [12, 5],
  },
  monitor_crt: {
    rows: ["OOOOOOOOOOOO", "OLLLLLLLLLLO", "OLMMMMMMMMLO", "OLMDMDMDMMLO", "OLMMMMMMMMLO", "OLMDMDMDMMLO",
      "OLMMMMMMMMLO", ".OLLLLLLLLO.", "..OOOOOOOO..", "...OKKKKO...", ".OOOOOOOOOO."],
    led: [9, 6],
  },
};
export const MONITOR_COLORS = { O: "#3b2f3a", L: "#d9dee4", M: "#aab3bd", D: "#7d8792", K: "#a9b4c2", g: "#4fbf7a" };

// 책상 위 작은 것들. steam: 마실 것 위로 김이 두 프레임 모락모락
export const DESK_ITEMS = {
  // 6차(F67): 진열용 피규어 — 둥근 받침대(K 윗면·D 옆면) 위에 앉은 고양이, 선 오리. Y·W 는 밝은 면
  figure_cat: ["O.....O..", "OyOOOyO..", "OyyyyyO..", "OEyyyEO..", "OyyByyO..", ".OyyyO...", "OyYyyyO..",
    "OyYyyyO..", "OyyyyyOOO", "OWyyyWOyO", "OOOOOOOOO", "OKKKKKKKO", "ODDDDDDDO", "OOOOOOOOO"],
  figure_duck: ["....OOOO..", "...OggggO.", "...OEgggO.", ".OOOggggO.", "OyyyOgggO.", ".OOOgggO..", "..OggggggO",
    ".OgYYggggO", ".OggggggO.", "..OyyOyyO.", "OOOOOOOOOO", "OKKKKKKKKO", "ODDDDDDDDO", "OOOOOOOOOO"],
  figure_cactus: ["..OO..", "O.OsO.", "OsOsOO", "OsssO.", ".OssO.", "OnnnnO", ".OnnO."],
  coffee: ["OOOOO.", "OcccOO", "OwwwOO", "OwwwO.", ".OOO.."],
  bubble_tea: ["...O.", "...O.", "OOOOO", "OuuuO", "OuuuO", "OpupO", ".OOO."],
  hot_choco: ["OOOOO.", "OcwcOO", "OrrrOO", "OrrrO.", ".OOO.."],
  donut: [".OOOO.", "OddddO", "OdOOdO", "OuuuuO", ".OOOO."],
  cup_noodle: ["OOOOOO", "OuuuuO", "OwwwwO", "OrwwrO", "OwwwwO", ".OOOO."],
  mini_tree: ["...g...", "..OsO..", ".OssrO.", "..OsO..", ".OsssO.", "OsrssgO", "OOOOOOO", "..OnO..", "..OOO.."],
  // 4차(F55) 둘째 묶음
  figure_robot: ["..OO..", ".OKKO.", "OKTTKO", "OKKKKO", ".OOOO.", "OKKKKO", "OKOOKO"],
  figure_dino: ["....OO.", "...OzEO", "O..OzzO", "OOOzzO.", ".OzxzO.", ".OzOzO.", ".OO.OO."],
  milk: ["..O..", ".OwO.", "OwwwO", "OiiiO", "OwiwO", "OwwwO", "OOOOO"],
  energy_drink: [".OO.", "OKKO", "OzzO", "OgzO", "OzgO", "OzzO", ".OO."],
  kimbap: [".ppp.ppp.", "pwywpwrwp", "pwzwpwzwp", ".ppp.ppp.", "LLLLLLLLL"],
  snack_bag: ["OOOOOO", "OrrrrO", "OrggrO", "OryyrO", "OrrrrO", "OrrrrO", "OOOOOO"],
  desk_lamp: ["..OOO..", ".ODDDO.", "ODDDDDO", "..OYO..", "...D...", "...D...", "...D...", ".OOOOO.", "ODDDDDO"],
  desk_plant: [".s..s.", ".ss.s.", "..sss.", "...s..", "OOOOOO", "OccccO", ".OccO.", ".OOOO."],
  gingerbread: ["..OOO..", ".OnnnO.", ".OEnEO.", "OOnwnOO", "OnnRnnO", ".OnRnO.", ".OnOnO.", ".OO.OO."],
  // 5차(F62) 모니터 위: 모니터 윗변에 앉는 작은 장식 (desk-view.js 가 .monitor-slot 위에 얹는다)
  topper_duck: ["...OOO..", "..OggEOy", "O.OgggO.", "OOggggO.", "OgggggO.", ".OOOOO.."],
  // 6차(F67) 식빵 자세: 세모 귀 둘, 눈·코, 흰 앞발, 줄무늬 등, 앞으로 감싼 꼬리
  topper_cat: ["O...O.....", "OyOyOOOOO.", "OyyyyyuyuO", "OEyEyyyyyO", "OyByyyyyyO", "OWWyOOOOyO", "OOOOuyuyOO",
    ".....OOOO."],
  topper_cactus: [".OOO.", ".OsO.", "OsssO", ".OsO.", "OnnnO", ".OOO."],
  topper_bear: ["OO...OO", "OnOOOnO", "OnnnnnO", "OnEnEnO", "OnnunnO", ".OOOOO."],
  topper_frog: [".OO.OO.", "OzEOEzO", "OzzzzzO", "OzOOOzO", ".OOOOO."],
  // 6차(F70) 포스트잇: 노랑·분홍 두 장(각 2×2)이 겹쳐 모니터 오른쪽 옆 테두리에 붙는다(desk-view.js 의 side 자리).
  // 높이 3 = 줄 수라 모니터와 같은 칸 크기 — 더 잘게 그리면 모니터 옆에서 점처럼 뭉개진다
  topper_notes: ["gg.", "gBB", ".BB"],
  // 6차(F70) 꼬마전구: 4칸 무늬(윗변에 걸린 전선이 늘어지고 낮은 곳에 전구). 모니터 너비만큼 되풀이한다(SPAN_ITEMS)
  topper_lights: ["D...D...D...", ".D.D.D.D.D.D", "..Y...Y...Y."],
  topper_santa: ["......OWW", ".....OrOW", "...OOrrO.", "..OrrrrO.", ".OWWWWWWO", ".OOOOOOOO"],
};
// 책상 물건이 실제 책상에 놓였을 때의 높이 (6차 F66, 모니터 칸 단위). 기준: 모니터 1대 = 11칸 ≈ 45cm.
// 작은 물건은 알아보기 쉽게 실제보다 조금 크게. drawDeskItem 이 높이 ÷ 그림 줄 수를 --item-scale 로 단다
export const DESK_ITEM_HEIGHT = {
  desk_lamp: 11, mini_tree: 8, desk_plant: 6.5, bubble_tea: 6,
  figure_cat: 5.5, figure_duck: 5.5, figure_cactus: 5.5, figure_robot: 5.5, figure_dino: 5.5,
  snack_bag: 5, milk: 4.5, energy_drink: 4.5, gingerbread: 4.5, coffee: 4, hot_choco: 4, cup_noodle: 4,
  donut: 3.5, kimbap: 3,
  topper_duck: 3.5, topper_cat: 3.5, topper_bear: 3.5, topper_frog: 3.5, topper_cactus: 3, topper_santa: 3,
  topper_notes: 3, topper_lights: 3,
};
// 깜박이는 책상 물건(5차 F62 꼬마전구): 두 프레임의 전구 색을 바탕 그림 위에 번갈아 덧그린다
export const BLINKS = {
  topper_lights: [
    ["", "", "..R...g...T."],
    ["", "", "..g...T...R."],
  ],
};
// 모니터 너비로 늘어나는 책상 물건(6차 F70): 그림·깜박 프레임을 가로로 되풀이해 span 칸까지 그린다
export const SPAN_ITEMS = new Set(["topper_lights"]);
export const HOT_DRINKS = new Set(["coffee", "hot_choco"]);
export const STEAM = [["w.w", ".w.", "w.."], [".w.", "w.w", "..w"]];
