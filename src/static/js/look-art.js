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
  figure_cat: ["O....O", "OO..OO", "OyyyyO", "OEyyEO", "OyyyyO", ".OOOO."],
  figure_duck: [".OOO..", "OgggO.", "OgEgyy", "OgggO.", "OggggO", ".OOOO."],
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
};
export const HOT_DRINKS = new Set(["coffee", "hot_choco"]);
export const STEAM = [["w.w", ".w.", "w.."], [".w.", "w.w", "..w"]];
