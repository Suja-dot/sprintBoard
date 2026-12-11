// 시즌 장식 그림 (4차 F45): 눈 대신 크리스마스 장식. 픽셀 지도와 색만 두고, 그리기는 season.js 가 한다.
// 트리(별·깜박이는 불빛 두 프레임)와 눈사람(당근 코·목도리)은 교실 장식 그림(room-art.js FURNITURE)을 그대로 쓴다.
// 지도 글자 색은 SEASON_COLORS. 전구 줄은 알 수만큼 지도를 이어 붙여 만든다(lightRows).

export const SEASON_COLORS = {
  O: "#3b2f3a", W: "#ffffff", E: "#2b2230", S: "#ffd9b8", p: "#ff9a8a", K: "#2b2230", Y: "#ffd66b",
  R: "#e0453a", r: "#8f3a37", H: "#8a5a35", F: "#b07a48", x: "#e8c49a", q: "#4fbf7a",
  G: "#2f8f57", g: "#4fbf7a", w: "#2f5f3f", k: "#6b5a4e",
  // 전구: 켜진 색(대문자 자리)과 꺼진 색. 전구 한 알의 색은 BULB_COLORS 차례로 돈다
  1: "#ff5a5a", 2: "#ffd84a", 3: "#6fb8ff", 4: "#5fd68a",
  5: "#8f3a3a", 6: "#9a7f2a", 7: "#3d5f86", 8: "#2f7048",
};

const BULB_ON = ["1", "2", "3", "4"];
const BULB_OFF = ["5", "6", "7", "8"];
const BULB_WIDTH = 4;  // 알 하나의 칸: 전선(맨 윗줄)·소켓·전구 두 줄

// 가로 전구 줄 지도: 알 count 개. lit 이 짝수 알이면 0, 홀수 알이면 1 (두 프레임이 번갈아 켜진다)
export function lightRows(count, lit) {
  const bulb = (index) => {
    const color = index % 2 === lit ? BULB_ON : BULB_OFF;
    return color[index % color.length];
  };
  const indexes = Array.from({ length: count }, (_, index) => index);
  return [
    "w".repeat(count * BULB_WIDTH),
    indexes.map(() => ".kk.").join(""),
    indexes.map((index) => `.${bulb(index).repeat(2)}.`).join(""),
    indexes.map((index) => `.${bulb(index).repeat(2)}.`).join(""),
  ];
}

// 세로 전구 줄(창문 양옆): 가로 줄을 눕힌 것. 전선이 왼쪽(창틀 쪽)에 온다
export function standing(rows) {
  return Array.from({ length: rows[0].length }, (_, x) => rows.map((row) => row[x]).join(""));
}

// 벽에 거는 크리스마스 양말: S 양말 색, z 무늬 색 (번갈아 바꾼다)
export const STOCKING = [
  "....O...",
  "...O.O..",
  ".OOOOOOO",
  ".OWWWWWO",
  ".OWWWWWO",
  ".OOOOOOO",
  "..OSSSO.",
  "..OSzSO.",
  "..OSSSO.",
  ".OSSSSO.",
  "OSSSSSO.",
  "OSSSSO..",
  ".OOOO...",
];
export const STOCKING_COLORS = [{ S: "#e0453a", z: "#ffd66b" }, { S: "#2f8f57", z: "#ffffff" }];

// 종이 오림: 산타 얼굴과 몸, 루돌프 얼굴 (벽에 붙인 흰 테두리 오림은 CSS 그림자로)
export const SANTA = [
  "......OOO.....",
  ".....ORRRO.OO.",
  "....ORRRRROWWO",
  "...ORRRRRRROO.",
  "..OWWWWWWWWO..",
  "..OSSSSSSSSO..",
  "..OSESSSSESO..",
  "..OSSSppSSSO..",
  ".OWWWWWWWWWWO.",
  ".OWWWSSSSWWWO.",
  "..OWWWWWWWWO..",
  "...OWWWWWWO...",
  "..ORRRRRRRRO..",
  ".ORRRRWWRRRRO.",
  ".OKKKKYYKKKKO.",
  ".ORRRRWWRRRRO.",
  "..ORRRRRRRRO..",
  "..OKKO..OKKO..",
  "..OOOO..OOOO..",
];

export const RUDOLPH = [
  "H.H.H....H.H.H",
  "HHHHH....HHHHH",
  "..HH......HH..",
  "..OOOOOOOOOO..",
  ".OFFFFFFFFFFO.",
  "OFFFFFFFFFFFFO",
  "OFFEFFFFFFEFFO",
  ".OFFFFFFFFFFO.",
  "..OFFxxxxFFO..",
  "..OFxxRRxxFO..",
  "..OFxxRRxxFO..",
  "...OxxxxxxO...",
  "....OOOOOO....",
  "....OqqqqO....",
  ".....OOOO.....",
];

// 차양 아래 가랜드 한 토막 (이어 붙여 너비를 맞춘다): 잎 두 줄과 매달린 빨강·금색 방울
export const GARLAND_TILE = [
  "gGgGgGgG",
  "GgGgGgGg",
  ".R...Y..",
];
export const GARLAND_TILES = 12;
