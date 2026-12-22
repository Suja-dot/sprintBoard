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
  // 8차(F80): 꼭지 + 뜨개 줄(q) + 밝은 왼쪽(j) + 골지 접단
  beanie: {
    front: layer(1, [".......OO.......", ".....OOkkOO.....", "...OOkkkkkkOO...", "..OjkqkkqkkqkO..",
      "..OjkkkkkkkkkO..", "..OqkqkqkqkqkO.."]),
    side: layer(1, ["......OO........", "....OOkkOO......", "...OOkkkkkkOO...", "..OjkqkkqkkqkO..",
      "..OjkkkkkkkkkO..", "..OqkqkqkqkqkO.."]),
    back: layer(1, [".......OO.......", ".....OOkkOO.....", "...OOkkkkkkOO...", "..OkkqkkqkkqkO..",
      "..OkkkkkkkkkkO..", "..OqkqkqkqkqkO.."]),
  },
  cap: {
    front: layer(2, ["....OOOOOOOO....", "...ObbbbbbbbO...", "..ObbbbWWbbbbO..", "..ObbbbbbbbbbO..",
      ".OOOOOOOOOOOOOO."]),
    back: layer(2, ["....OOOOOOOO....", "...ObbbbbbbbO...", "..ObbbbbbbbbbO..", "..ObbbbbbbbbbO..",
      "..OOOOObbOOOOO.."]),
    side: layer(2, ["....OOOOOOOO....", "...ObbbbbbbbO...", "..ObbbbbbbbbbO..", "..OOOOOOOOOOOOOO",
      "..........OOOOO."]),
  },
  // 8차(F80): 뾰족한 귀(분홍 속) + 머리띠, 뒤에서는 귀 뒷면
  cat_ears: {
    front: layer(0, ["..O..........O..", "..OdO......OdO..", "..OddO....OddO..", "..OpppO..OpppO..",
      "..OAAAAAAAAAAO.."]),
    side: layer(0, ["......O.........", "......OdO.......", "......OddO......", "......OpppO.....",
      "....OAAAAAAO...."]),
    back: layer(0, ["..O..........O..", "..OpO......OpO..", "..OppO....OppO..", "..OpppO..OpppO..",
      "..OAAAAAAAAAAO.."]),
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
  // 선글라스(8차 F80): 굵은 테, 위는 반사광(W)·아래로 보랏빛, 뒷모습에서는 다리 끝만
  sunglasses: {
    front: layer(6, ["..OOOOOOOOOOOO..", "..OWppOOOOWppO..", "..OpvvO..OpvvO..", "...OOO....OOO..."]),
    back: layer(7, ["..OO........OO.."]),
    side: layer(6, ["......OOOOOOOO..", "..........OWpO..", "..........OpvO..", "...........OO..."]),
  },
  earmuffs: {
    front: layer(2, ["....OOOOOOOO....", "...OrrrrrrrrO...", "..Or........rO..", "..Or........rO..",
      "OwwwO......OwwwO", "OwwwO......OwwwO", "OwwwO......OwwwO", ".OOO........OOO."]),
    side: layer(2, ["....OOOOOOOO....", "...OrrrrrrrrO...", ".......Or.......", ".......Or.......",
      ".....OwwwO......", ".....OwwwO......", ".....OwwwO......", "......OOO......."]),
  },
  // 8차(F80): 갈래 진 뿔(밝은 면 o) + 빨간 머리띠
  reindeer: {
    front: layer(0, ["O.O..........O.O", "OoO.O......O.OoO", ".OnOoO....OoOnO.", "..OnnO....OnnO..",
      "..OIrrrrrrrrIO.."]),
    side: layer(0, ["...O.O..O.O.....", "...OoO..OoOO....", "....OnOOnO......", ".....OnnO.......",
      ".....OrrO.......", "......OrO.......", "......OIO......."]),
    back: layer(0, ["O.O..........O.O", "OoO.O......O.OoO", ".OnOoO....OoOnO.", "..OnnO....OnnO..",
      "..OIrrrrrrrrIO.."]),
  },
  // 5차(F63) 셋째 묶음: 베레모·안전모·셰프 모자·고글·개구리 모자·토끼 귀·꽃 화관·해적·우산·마법사·방울 털모자
  // 8차(F80): 한쪽으로 기운 베레모, 꼭지·밝은 면(R)·그늘(I)
  beret: {
    front: layer(1, ["........OO......", "....OOOOrrOOO...", "..OOrRRrrrrrrO..", ".ORRrrrrrrrrrrrO",
      ".OIIIIIIIIIIIIO."]),
    side: layer(1, ["......OO........", "..OOOOrrOOO.....", ".OrRRrrrrrrOO...", "ORRrrrrrrrrrrrO.",
      ".OIIIIIIIIIIIO.."]),
    back: layer(1, ["........OO......", "....OOOOrrOOO...", "..OOrrrrrrrrrO..", ".OrrrrrrrrrrrrrO",
      ".OIIIIIIIIIIIIO."]),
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
  // 8차(F80): 툭 튀어나온 두 눈, 웃는 입, 분홍 볼, 아래 그늘(s)
  frog_hat: {
    front: layer(0, ["..OOOO....OOOO..", ".OWWpWO..OWpWWO.", ".OWWWWOOOOWWWWO.", "..OzzzzzzzzzzO..",
      ".OzdzOzzzzOzdzO.", ".OsszzOOOOzzssO.", "..OOOOOOOOOOOO.."]),
    side: layer(0, ["....OOOO........", "...OWWpWO.......", "...OWWWWOOO.....", "..OzzzzzzzzO....",
      ".OzzzzzzzzzzO...", ".OsszzzzzzdzzO..", "..OOOOOOOOOOOO.."]),
    back: layer(0, ["..OOOO....OOOO..", ".OzzzzO..OzzzzO.", ".OzzzzOOOOzzzzO.", "..OzzzzzzzzzzO..",
      ".OzzzzzzzzzzzzO.", ".OssssssssssssO.", "..OOOOOOOOOOOO.."]),
  },
  bunny_ears: {
    front: layer(0, ["...OO......OO...", "..OWdO....OWdO..", "..OWdO....OWdO..", "..OWdO....OWdO..",
      "..OAAAAAAAAAAO.."]),
    side: layer(0, [".....OO.........", "....OWdO........", "....OWdO........", "....OWdO........",
      "...OAAAAAAO....."]),
  },
  // 8차(F80): 꽃 넷(분홍·빨강·보라, 노란 가운데)과 잎이 섞인 덩굴
  flower_crown: {
    front: layer(2, ["...d..R..t..d...", "..dgdRYRtgtdgd..", "..OdsjRsjtsjdO.."]),
    side: layer(2, ["....R..t..d.....", "...RYRtgtdgd....", "...OsRsjtsjdO..."]),
    back: layer(2, ["...d..R..t..d...", "..dgdRYRtgtdgd..", "..OdsjRsjtsjdO.."]),
  },
  // 8차(F80): 삼각 해적 모자, 해골과 뼈, 금 테두리(그늘 h)
  pirate_hat: {
    front: layer(0, ["......OOOO......", "...OOOppppOOO...", "..OppppWWppppO..", ".OpppWpWWpWpppO.",
      "OhgggggggggggghO", ".OOOOOOOOOOOOOO."]),
    side: layer(0, ["....OOOO........", "..OOppppOO......", ".OppppppppO.....", "OpppppppppppO...",
      "OhgggggggggggghO", ".OOOOOOOOOOOOOO."]),
    back: layer(0, ["......OOOO......", "...OOOppppOOO...", "..OppppppppppO..", ".OppppppppppppO.",
      "OhgggggggggggghO", ".OOOOOOOOOOOOOO."]),
  },
  // 8차(F80): 네 빛깔 우산 천(아래는 그늘), 물결 끝단, 머리끈
  umbrella_hat: {
    front: layer(0, [".......OO.......", ".....OORYOO.....", "...OORRRYYkkOO..", ".ORRRRYYYkkkbbbO",
      "OIIIIhhhqqqNNNNO", ".OO.OO.OO.OO.OO.", "..O..........O.."]),
    side: layer(0, ["......OO........", "....OORYOO......", "..OORRRYYkkOO...", "ORRRRYYYkkkbbbO.",
      "IIIIhhhqqqNNNNO.", "OO.OO.OO.OO.OO..", "..O.......O....."]),
    back: layer(0, [".......OO.......", ".....OObkOO.....", "...OObbbkkYYOO..", ".ObbbkkkYYYRRRRO",
      "ONNNNqqqhhhIIIIO", ".OO.OO.OO.OO.OO.", "..O..........O.."]),
  },
  wizard_hat: {
    front: layer(0, ["........OO......", ".......ObbO.....", "......ObbgbO....", ".....ObbbbbbO...",
      "....ObbgbbbbbO..", "OggggggggggggggO"]),
    side: layer(0, [".......OO.......", "......ObbO......", ".....ObbgbO.....", "....ObbbbbbO....",
      "...ObbgbbbbbO...", "OggggggggggggggO"]),
  },
  // 8차(F80): 털방울(그늘 l) + 뜨개 줄 + 골지 접단
  pompom_beanie: {
    front: layer(0, ["......OOOO......", ".....OwwlwO.....", "....OOlwwlOO....", "...OrrrrrrrrO...",
      "..OrIrrIrrIrrO..", "..OwlwlwlwlwlO.."]),
    side: layer(0, [".....OOOO.......", "....OwwlwO......", "...OOlwwlOO.....", "...OrrrrrrrrO...",
      "..OrIrrIrrIrrO..", "..OwlwlwlwlwlO.."]),
    back: layer(0, ["......OOOO......", ".....OwwlwO.....", "....OOlwwlOO....", "...OrrrrrrrrO...",
      "..OrIrrIrrIrrO..", "..OwlwlwlwlwlO.."]),
  },
  // 8차(F86) 크리스마스: 끝에 방울 단 엘프 모자, 호랑가시 잎과 빨간 열매 머리핀
  elf_hat: {
    front: layer(0, ["..........OOO...", "..........OgO...", ".......OOOzO....", ".....OOzzzzO....",
      "...OOzzzzzszO...", "..OrwrwrwrwrwO.."]),
    side: layer(0, ["...OOO..........", "...OgO..........", "....OzOOO.......", "....OzzzzOO.....",
      "...OzszzzzzOO...", "..OrwrwrwrwrwO.."]),
  },
  holly_pin: {
    front: layer(1, ["..........OO....", ".........OssOO..", "........OssrrsO.", ".........OrrssO.",
      "..........OOOO.."]),
    side: layer(1, ["......OO........", ".....OssOO......", "....OssrrsO.....", ".....OrrssO.....",
      "......OOOO......"]),
  },
  // 10차(F102) 신년: 둥글게 말린 양 뿔 머리띠, 조바위(짙은 비단·금 장식·빨간 테, 귀를 덮는 자락과 뒤로 늘어진 술)
  sheep_horns: {
    front: layer(1, ["..OOO......OOO..", ".OuuuO....OuuuO.", "OuOOOuO..OuOOOuO", "OuOuOAAAAAAOuOuO",
      ".OuuO......OuuO.", "..OO........OO.."]),
    side: layer(1, ["....OOO.........", "...OuuuO........", "..OuOOOuO.......", "..OuOuOAAAAO....",
      "...OuuO.........", "....OO.........."]),
  },
  jobawi: {
    front: layer(2, ["...OOOOOOOOOO...", "..OppppggppppO..", "..OrrrrrrrrrrO..", "..Op........pO..",
      "..Op........pO..", "..Op........pO..", "..OOO......OOO..", "...r........r...",
      "...r........r..."]),
    side: layer(2, ["....OOOOOOOO....", "...OpppggpppO...", "...OrrrrrrrrO...", "...OppO.........",
      "...OppO.........", "...OppO.........", "....OO..........", "....r...........",
      "....r..........."]),
    back: layer(2, ["...OOOOOOOOOO...", "..OppppggppppO..", "..OrrrrrrrrrrO..", "..OppppppppppO..",
      ".......rr.......", "......rrrr......", ".......rr......."]),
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

// 옷 그림은 outfit-art.js 에 있다 (8차 F78).

// --- 이펙트·자국 전용 색 (7차 F72·F74): 캐릭터 색(art.colors)·ART_COLORS 위에 덮어 쓴다 -------------------
export const FX_COLORS = {
  a: "#d4efff", e: "#ffd6e2", f: "#e07a2e", h: "#e0a21b", j: "#7fe0c3", l: "#ece7e1", m: "#bdb5ad",
  o: "#c49a6c", t: "#c7b0f5", v: "#9b7be0",
};

// --- 주변 이펙트 (상점, F37 · 7차 F74 다시) -------------------------------------------------------------
// motion: float 둥실 떠오름 · fall 살랑 떨어짐 · twinkle 반짝 · bob 제자리 둥실 · orbit 몸 둘레 돌기 · worn 몸에 붙음.
// at: 입자 자리 [x, y](캐릭터 칸, 몸 밖은 음수·16 이상) — 몸 칸(가로 1~14, 세로 0~21)에서 2칸 이상 떨어진다.
// 입자 순번마다 움직임 시차(fx-delay-0~3)를 CSS 가 준다. sprites: 입자마다 다른 그림(돌아가며), spriteB: 둘째 프레임.
// worn(불꽃·오라·반짝 전구)은 예전처럼 a·b 두 프레임 자리에 깜박인다
const SPARKLE = ["..g..", "..Y..", "gYWYg", "..Y..", "..g.."];
const STAR = ["..g..", ".gYg.", "gYWYg", ".gYg.", ".h.h."];  // 8차(F81): 5×5 별
const STAR_DIM = ["..h..", ".hgh.", "hgYgh", ".hgh.", ".h.h."];  // 반짝임이 잦아든 둘째 프레임
// 8차(F81): 앞에서 본 동전(반짝임 W)과 돌아 옆으로 선 동전
const COIN = [".hhh.", "hgWgh", "hWggh", "hgggh", ".hhh."];
const COIN_EDGE = ["..h..", ".hgh.", ".hYh.", ".hgh.", "..h.."];
// 8차(F81): 잎맥(진한 색) 있는 5×5 잎과 꼭지 — 주황·빨강·노랑
const LEAF_ORANGE = ["...yy", "..yfy", ".yfyy", "yfyy.", "n...."];
const LEAF_RED = ["...rr", "..rIr", ".rIrr", "rIrr.", "n...."];
const LEAF_GOLD = ["...gg", "..ghg", ".ghgg", "ghgg.", "n...."];
// 8차(F81): 지그재그 번개(가운데 밝게)
const BOLT = ["..gW", ".gY.", "gYgg", "hhgY", "..gh", ".gh.", "gh.."];
const BOLT_FLASH = ["..YW", ".YW.", "YWYY", "YYYW", "..YW", ".YW.", "YW.."];
const EIGHTH_NOTE = (color) => ["..CC.", "..C.C", "..C..", "..C..", "CCC..", "CC..."].map((row) => row.replaceAll("C", color));
export const EFFECTS = {
  sparkle: { motion: "twinkle", sprite: SPARKLE, at: [[-6, 2], [17, 6], [-6, 13], [18, 16]] },
  hearts: { motion: "float", sprite: [".RR.RR.", "RWRRRRA", "RRRRRRA", ".RRRRA.", "..RRA..", "...A..."],
    at: [[17, 1], [-8, 6]] },
  music: { motion: "float",
    sprites: [EIGHTH_NOTE("R"), [".TTTTT", ".T...T", ".T...T", ".T...T", "TT..TT", "TT..TT"], EIGHTH_NOTE("j")],
    at: [[-7, 2], [17, 0], [-7, 10]] },
  snowflakes: { motion: "fall", sprite: ["a.i.a", ".aia.", "iiWii", ".aia.", "a.i.a"],
    at: [[-6, -2], [17, 3], [-6, 10]] },
  // 4차(F55): 머리 위 먹구름(빗방울이 번갈아), 둥실 비눗방울, 불꽃 — 불꽃은 진행중 일이 3개 넘을 때만 보인다(busyOnly:
  // 교실 사람 노드의 .on-fire, 매점·꾸미기 미리보기에서는 늘 보인다)
  storm_cloud: { motion: "bob",
    sprite: ["..KKKK...", ".KLLLLKK.", "KLLLLLLLK", "DKKKKKKKD", ".........", ".i...i...", "....i...i"],
    spriteB: ["..KKKK...", ".KLLLLKK.", "KLLLLLLLK", "DKKKKKKKD", ".........", "...i...i.", "i...i...."],
    at: [[3, -9]] },
  bubbles: { motion: "float", sprite: [".iii.", "iW..i", "iW..i", "i...i", ".iii."], at: [[-6, 6], [17, 11], [-6, 15]] },
  // 불꽃(8차 F81): 몸에서 두 칸 넘게 떨어진 양옆에서 일렁인다(진한 주황 f 그늘)
  fire: { motion: "bob", sprite: ["..r..", ".rr..", ".ryr.", "rygyr", "fyWgf", ".fgf."],
    spriteB: ["...r.", "..rr.", ".ryr.", "rygyr", "fgWyf", ".fgf."], at: [[-6, 3], [17, 5]], busyOnly: true },
  // 5차(F63): 셋째 묶음
  zzz: { motion: "float", sprites: [["NNNNN", "...N.", "..N..", ".N...", "NNNNN"], ["GGGG", "..G.", ".G..", "GGGG"]],
    at: [[17, -3], [19, -8]] },
  exclaim: { motion: "bob", sprite: ["rW", "rr", "rr", "rr", "..", "rr"], at: [[13, -8]] },
  wifi: { motion: "bob", sprite: [".bbbbb.", "b.....b", "..bbb..", ".b...b.", "...b..."],
    spriteB: [".......", ".......", "..bbb..", ".b...b.", "...b..."], at: [[4, -7]] },
  sparks: { motion: "twinkle", sprite: BOLT, spriteB: BOLT_FLASH, at: [[-6, 1], [17, 7], [-6, 12]] },
  leaves: { motion: "fall", sprites: [LEAF_ORANGE, LEAF_RED, LEAF_GOLD], at: [[-6, -1], [17, 3], [-6, 9]] },
  butterflies: { motion: "bob", sprite: ["dd.dd", "deOed", ".dOd.", "dd.dd"],
    spriteB: [".d.d.", ".dOd.", "..O..", ".d.d."], at: [[-7, 4], [18, 0]] },
  // 반딧불(8차 F81): 노란 점 둘레로 빛이 한 칸 번졌다가 꺼지듯 작아진다
  fireflies: { motion: "float", sprite: ["..x..", ".xYx.", "xYWYx", ".xYx.", "..x.."],
    spriteB: [".....", "..x..", ".xYx.", "..x..", "....."], at: [[-6, 4], [18, 2], [-6, 12], [17, 16]] },
  cherry_blossom: { motion: "fall", sprite: [".d.e.", "ddYdd", ".ddd.", "..d.."], at: [[-6, -1], [17, 4], [-6, 10]] },
  mini_rainbow: { motion: "bob",
    sprite: ["...rrrr...", "..ryyyyr..", ".ryzzzzyr.", "ryzTTTTzyr", "yzT....Tzy", "zT......Tz"], at: [[3, -8]] },
  orbit_stars: { motion: "orbit", sprite: STAR, spriteB: STAR_DIM, at: [[-6, 10], [-6, 10]] },
  halo: { motion: "bob", sprite: [".gYYg.", "g....g", ".hhhh."], at: [[5, -5]] },
  coin_rain: { motion: "fall", sprite: COIN, spriteB: COIN_EDGE, at: [[-7, -3], [17, 2], [-7, 9]] },
  // 오라(8차 F81): 머리 위 호와 몸 양옆 두 칸 빛이 두 프레임으로 일렁인다
  aura: { motion: "worn",
    sprite: [
      "....aaaaaaaa....", "..ii........ii..", "T..............T", "i..............i", "aa............aa",
      "i..............i", "T..............T", "ia............ai", "a..............a", "i..............i",
      "Ta............aT", "i..............i", "a..............a", "ia............ai", "T..............T",
      "i..............i", "aa............aa", "i..............i", "T..............T", "ia............ai"],
    spriteB: [
      "....iiiiiiii....", "..TT........TT..", "i..............i", "aa............aa", "i..............i",
      "T..............T", "ia............ai", "a..............a", "i..............i", "Ta............aT",
      "i..............i", "a..............a", "ia............ai", "T..............T", "i..............i",
      "aa............aa", "i..............i", "T..............T", "ia............ai", "a..............a"],
    a: [[0, 2]], b: [[0, 2]] },
  // 반짝 전구(7차): 트리처럼 몸통에 사선으로 두 번 감긴 줄(왼쪽 어깨 → 오른쪽 옆구리, 등 뒤로 돌아 다시 왼쪽에서).
  // 8차(F81): 전구가 반씩 번갈아 켜진다(켜진 전구는 W·Y 빛, 꺼진 전구는 회색 K·D)
  fairy_lights: { motion: "worn",
    sprite: ["OO........", "rWOO......", "..KDOO....", "OO..TWOO..", "KDOO..rWOO", "..jWOO..K.", "....KD...."],
    spriteB: ["OO........", "KDOO......", "..gYOO....", "OO..KDOO..", "jYOO..KDOO", "..KDOO..g.", "....TY...."],
    a: [[3, 12]], b: [[3, 12]] },
  // 8차(F86) 크리스마스: 금 리본 선물 상자가 둥실 떠오르며 뚜껑이 팡(둘째 프레임), 사탕·눈송이가 섞여 내린다
  gift_pop: { motion: "float", sprite: ["gg.gg", ".ggg.", "rrgrr", "rrgrr", "IIgII"],
    spriteB: ["Y.g.Y", ".ggg.", "rrgrr", "rrgrr", "IIgII"], at: [[-6, 2], [17, 8], [-6, 13]] },
  candy_snow: { motion: "fall",
    sprites: [[".rrr.", "drWrd", ".rrr."], ["a.i.a", ".aia.", "iiWii", ".aia.", "a.i.a"], [".zzz.", "xzWzx", ".zzz."]],
    at: [[-6, -2], [17, 3], [-6, 10]] },
  // 10차(F102) 신년: 양옆에서 터지는 새해 폭죽(둘째 프레임에 불티가 퍼짐), 머리 위로 떠오르는 해돋이(빛살이 번갈아)
  new_year_fireworks: { motion: "twinkle", sprite: ["..r.r..", "r..g..r", "..gWg..", "rgWYWgr", "..gWg..", "r..g..r", "..r.r.."],
    spriteB: ["T..r..T", ".......", "...g...", "r.gYg.r", "...g...", ".......", "T..r..T"], at: [[-8, 1], [17, -2], [-8, 11]] },
  sunrise_glow: { motion: "bob", sprite: ["g....g....g", ".g..yyy..g.", "...yyYyy...", "..yyYWYyy..", ".yyyYYYyyy.", "fffffffffff"],
    spriteB: ["..g.....g..", "g...yyy...g", "...yyYyy...", "..yyYWYyy..", ".yyyYYYyyy.", "fffffffffff"], at: [[2, -9]] },
};

// --- 걸음 자국 (5차 F63 · 7차 F72 다시) ----------------------------------------------------------------
// 걷는 반대쪽 뒤로 흩날리는 작은 픽셀 그림(캐릭터와 같은 도트 크기). motion: puff 뭉게뭉게 퍼짐 · rise 둥실 떠오름 ·
// fall 팔랑 떨어짐 · streak 뒤로 길게 남는 꼬리. a: 모양, b: (있으면) 둘째 프레임 — 같은 크기. 잔상은 그림 대신 실루엣(walk.js)
export const TRAILS = {
  footprints: { motion: "puff", a: ["..uu.", ".uuuo", "uuuoo", ".oo.."], b: ["u..u.", ".uu.o", "u.oo.", "..o.."] },
  dust: { motion: "puff", a: ["..ll.", ".lWll", "lllll", ".mlm."], b: [".l..l", "l.ll.", ".lllm", "m..l."] },
  rainbow: { motion: "streak", a: [".rrrrr", "yyyyyy", "zzzzzz", ".TTTTT"] },
  snow_steps: { motion: "puff", a: ["W.a.W", ".aWa.", "aWWWa", ".a.a."], b: ["a...a", "..W..", ".a.a.", "W...W"] },
  petals: { motion: "fall", a: ["..dd", ".ded", "dd.."], b: ["dd..", "ded.", "..dd"] },
  shooting_star: { motion: "streak", a: ["......g.", "..aWWgYg", "......g."] },
  paw_prints: { motion: "rise", a: ["d.d.d", ".....", ".ddd.", "deddd", ".ddd."] },
  smoke: { motion: "puff", a: ["..LL.", ".LWLL", "LLLLL", ".KLL."], b: [".LL..", "LLLL.", "LLLLL", ".LLK."] },
  heart_steps: { motion: "rise", a: [".R.R.", "RWRRA", ".RRA.", "..A.."] },
  puddles: { motion: "puff", a: ["..i..", ".iWi.", "iTTTi", ".iii."], b: ["i...i", "..i..", ".iWi.", "..i.."] },
  note_steps: { motion: "rise", a: ["..vv", "..vt", "..v.", "vvv.", "vv.."] },
  bubble_trail: { motion: "rise", a: [".ii.", "iW.i", "i..i", ".ii."] },
  stardust: { motion: "rise", a: ["..g..", ".gWg.", "..g.."], b: ["g...g", "..Y..", "g...g"] },
  sprouts: { motion: "fall", a: ["xz.zx", ".zsz.", "..s.."] },
  ribbon_trail: { motion: "fall", a: ["dd..dd", "edAAde", "dd..dd"] },
  pixel_blocks: { motion: "fall", a: ["ab.Yg", "bb.gg", ".xk..", ".kk.."] },
  // 8차(F82): 반짝이는 앞면 동전과 돌아서 옆으로 선 동전
  coin_trail: { motion: "fall", a: [".hhh.", "hgWgh", "hWggh", "hgggh", ".hhh."],
    b: ["..h..", ".hgh.", ".hYh.", ".hgh.", "..h.."] },
  // 8차(F82): 가운데가 밝은 지그재그 번개와 번쩍이는 둘째 프레임
  lightning: { motion: "streak", a: ["...gW", "..gY.", ".gYgg", "ghhgY", "...gh", "..gh.", ".gh.."],
    b: ["...YW", "..YW.", ".YWYY", "YYYYW", "...YW", "..YW.", ".YW.."] },
  fire_steps: { motion: "rise", a: ["..r.", ".rr.", "ryrr", "rygr", ".gg."], b: ["....", ".r..", ".ry.", "ryyr", ".gg."] },
  // 8차(F82): 두 칸 굵기에 빨강·흰 사선 줄무늬가 감긴 지팡이
  candy_cane: { motion: "fall", a: [".rWr.", "W..Wr", "r...W", "...rW", "...Wr", "...rW", "...Wr"] },
  // 8차(F86) 크리스마스: 쿠키 부스러기(초코 칩 c)
  cookie_crumbs: { motion: "puff", a: [".oo..", "ocoo.", ".oo.c", "...oo"], b: ["o..o.", ".oc..", "..oo.", "o...c"] },
  // 10차(F102) 신년: 가운데 네모 구멍 난 엽전(돌아 옆으로 선 둘째 프레임), 두 갈래 양 발굽
  yeopjeon_trail: { motion: "fall", a: [".hhh.", "hgggh", "hgOgh", "hgggh", ".hhh."], b: ["..h..", ".hgh.", ".hOh.", ".hgh.", "..h.."] },
  hoof_steps: { motion: "puff", a: ["nn.nn", "nc.cn", ".n.n."], b: ["n...n", "nn.nn", ".c.c."] },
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
  bubble_tea: ["....d..", "....d..", ".OLLdLO", ".OWuuuO", ".OWuuuO", ".OuuuuO", ".OpupuO", ".OupupO", "..OOOO."],
  hot_choco: ["OOOOO.", "OcwcOO", "OrrrOO", "OrrrO.", ".OOO.."],
  donut: [".OOOO.", "OddddO", "OdOOdO", "OuuuuO", ".OOOO."],
  cup_noodle: ["....n.n", "...n.n.", "OOOOOOO", "OYuYuYO", "OOOOOOO", "OwrrrwO", "OrWrWrO", "OwwwwwO", ".OwwwO.",
    ".OOOOO."],
  mini_tree: ["...g...", "..OsO..", ".OssrO.", "..OsO..", ".OsssO.", "OsrssgO", "OOOOOOO", "..OnO..", "..OOO.."],
  // 4차(F55) 둘째 묶음
  figure_robot: ["..OO..", ".OKKO.", "OKTTKO", "OKKKKO", ".OOOO.", "OKKKKO", "OKOOKO"],
  figure_dino: ["....OO.", "...OzEO", "O..OzzO", "OOOzzO.", ".OzxzO.", ".OzOzO.", ".OO.OO."],
  milk: ["..O..", ".OwO.", "OwwwO", "OiiiO", "OwiwO", "OwwwO", "OOOOO"],
  energy_drink: [".OO.", "OKKO", "OzzO", "OgzO", "OzgO", "OzzO", ".OO."],
  kimbap: [".ppp.ppp.", "pwywpwrwp", "pwzwpwzwp", ".ppp.ppp.", "LLLLLLLLL"],
  snack_bag: ["OOOOOOO", "OIrIrIO", ".OrrrO.", "OrWyyrO", "OryuyrO", "OryyyrO", "OrrrrIO", "OIrIrIO", "OOOOOOO"],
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
  // 8차(F86) 크리스마스: 트리 그린 머그(코코아·마시멜로), 스노볼, 리스(빨간 리본·열매)
  xmas_mug: ["OOOOO.", "OcwcOO", "OrgrOO", "OsssOO", "OwswO.", ".OOO.."],
  snow_globe: ["..OOO..", ".OiWiO.", "OiisiiO", "OisssiO", ".OwwwO.", "OnnnnnO", "OOOOOOO"],
  topper_wreath: ["..OOO..", ".OsrsO.", "OsO.OsO", "OrO.OsO", "OsO.OrO", ".OsssO.", ".rrOrr.", "..r.r.."],
  // 8차(F85) 책상 옆 가구: 책상 오른쪽 바닥에 선다(서랍 손잡이 O, 철제는 회색 L·K·D, 책꽂이는 책 색 여럿)
  side_desk: ["OOOOOOOOOO", "OuuuuuuuuO", "OOOOOOOOOO", ".OuuuuuuO.", ".OuuOOuuO.", ".OOOOOOOO.", ".On....nO.",
    ".On....nO.", ".On....nO.", ".OO....OO."],
  drawer_cabinet: ["OOOOOOOO", "OuuuuuuO", "OuuOOuuO", "OOOOOOOO", "OuuuuuuO", "OuuOOuuO", "OOOOOOOO", "OuuuuuuO", "OuuOOuuO",
    "OOOOOOOO", ".OO..OO."],
  file_cabinet: ["OOOOOOOO", "OLLLLLLO", "OLWWWWLO", "OLLDDLLO", "OKKKKKKO", "OOOOOOOO", "OLLLLLLO", "OLWWWWLO", "OLLDDLLO",
    "OKKKKKKO", "OOOOOOOO", "OLLLLLLO", "OLWWWWLO", "OLLDDLLO", "OKKKKKKO", "OOOOOOOO"],
  mini_shelf: ["OOOOOOOOO", "OnnnnnnnO", "OOOOOOOOO", "OrbgyrbkO", "OrbgyrbkO", "OrbgyrbkO", "OnnnnnnnO", "OdkwbnssO",
    "OdkwbnssO", "OdkwbnnnO", "OnnnnnnnO", "OOOOOOOOO"],
  // 10차(F102) 신년: 식혜(밥알 동동), 떡국(떡·지단·김), 2027 탁상 달력(모니터 위), 복주머니
  sikhye: ["OOOOO", "OLLLO", "OuwuO", "OwuuO", "OuuwO", ".OOO."],
  tteokguk: ["...p...", ".wYwpw.", "OOOOOOO", "ObbbbbO", ".ObbbO.", "..OOO.."],
  topper_calendar: [".K..K.", "OrrrrO", "OwwwwO", "OwpwpO", "OwwwwO", "OOOOOO"],
  bokjumeoni: ["..g.g..", "...g...", ".OOgOO.", "OrrrrrO", "OrgYgrO", "OrrrrrO", ".OOOOO."],
  // 10차(F103) 넷째 묶음: 마실 것·먹을 것·스탠드·피규어(받침대)·책상 옆 가구
  iced_americano: ["...k.", "...k.", "OLLkO", "OcicO", "OiccO", "OcciO", ".OOO."],
  orange_juice: ["...yy", "OLLyO", "OyyyO", "OyWyO", "OyyyO", ".OOO."],
  green_tea: ["OOOOO", "OxzxO", "OwwwO", "OwwwO", ".OOO."],
  sandwich: ["O.....", "OuO...", "OzuO..", "OrzuO.", "OyrzuO", "OOOOOO"],
  tteokbokki: [".ruIrr.", "rIrrurI", "OwwwwwO", ".OOOOO."],
  fruit_cup: ["OLLLLO", "OryzrO", "OzdyyO", "OyrdzO", ".OOOO."],
  mood_lamp: ["..OOO..", ".OYYYO.", "OYWYYYO", "OYYYYYO", ".OYYYO.", "..OOO..", ".OnnnO.", "OOOOOOO"],
  lava_lamp: ["..OOO..", "..OKO..", ".ObdbO.", ".ObbbO.", ".OdbbO.",
    ".ObbdO.", "OdbbbdO", "OKKKKKO", ".OKKKO.", "OOOOOOO"],
  figure_penguin: ["...OOO...", "..OpppO..", ".OpwwwpO.", ".OwEwEwO.", ".OwwywwO.", "OpwwwwwpO", "OpwwwwwpO",
    ".OwwwwwO.", "..OyOyO..", "OOOOOOOOO", "OKKKKKKKO", "ODDDDDDDO", "OOOOOOOOO"],
  figure_astronaut: ["...OOO...", "..OLLLO..", ".OLTTTLO.", ".OLTWTLO.", ".OLLLLLO.", "OLLrLbLLO", "OLLLLLLLO",
    ".OLLOLLO.", ".OKO.OKO.", "OOOOOOOOO", "OKKKKKKKO", "ODDDDDDDO", "OOOOOOOOO"],
  plant_stand: [".s..s.s.", "..ssss..", ".ssssss.", "..OOOO..", "..OccO..", ".OOOOOO.",
    "..OnnO..", "..OnnO..", "..OnnO..", ".OnnnnO.", "OOOOOOOO"],
  mini_fridge: ["OOOOOOOO", "OWWWWrWO", "OWKWWWWO", "OWKWWWWO", "OOOOOOOO", "OWWWWWWO",
    "OWKWWWWO", "OWKWWWWO", "OWWWWWWO", "OOOOOOOO", ".OO..OO."],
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
  xmas_mug: 4.5, snow_globe: 5, topper_wreath: 3.5,
  // 8차(F85) 책상 옆 가구: 바닥에서 상판 윗면까지가 10칸쯤
  side_desk: 10, drawer_cabinet: 9, file_cabinet: 11, mini_shelf: 12,
  // 10차(F102·F103)
  sikhye: 4, tteokguk: 3, topper_calendar: 3.5, bokjumeoni: 4, iced_americano: 5, orange_juice: 4.5,
  green_tea: 3.5, sandwich: 3, tteokbokki: 3, fruit_cup: 3.5, mood_lamp: 6, lava_lamp: 9, figure_penguin: 5.5,
  figure_astronaut: 5.5, plant_stand: 11, mini_fridge: 9,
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
export const HOT_DRINKS = new Set(["coffee", "hot_choco", "xmas_mug", "green_tea"]);
export const STEAM = [["w.w", ".w.", "w.."], [".w.", "w.w", "..w"]];
