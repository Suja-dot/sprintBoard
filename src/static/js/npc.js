// 교실·매점의 고정 인물 (4차, F47·F52): 청소부와 매점 아주머니. 옷장 상품이 아니라서 진열대에는 없다.
// NPC_LOOKS 는 drawCharacter(character.js) 가 그대로 그리는 캐릭터. 두건(모자)과 앞치마(옷) 그림은 여기 두고
// character.js 가 NPC_HATS·NPC_OUTFITS 를 모자·옷 표에 더한다 (이 파일은 character.js 를 부르지 않는다).
// 지도 글자는 look-art.js 와 같다: r 산타 빨강, b 청색, w 털 흰색.

import { layer } from "./look-art.js";

// 두건: 이마를 덮고 뒤에서 묶은 천. 앞모습은 양옆 머리(뽀글 머리)가 그대로 보인다
function kerchief(cloth, dot) {
  return {
    front: layer(2, ["....OOOOOOOO....", `...O${cloth.repeat(8)}O...`,
      `..O${cloth}${cloth}${dot}${cloth.repeat(4)}${dot}${cloth}${cloth}O..`, "..OOOOOOOOOOOO.."]),
    back: layer(2, ["....OOOOOOOO....", `...O${cloth.repeat(8)}O...`, `..O${cloth.repeat(10)}O..`,
      `..O${cloth.repeat(10)}O..`, `......O${cloth}${cloth}O......`, `.....O${cloth}O.O${cloth}O....`]),
    side: layer(2, ["....OOOOOOOO....", `...O${cloth.repeat(8)}O...`, `..O${cloth.repeat(10)}O..`,
      "..OOOOOOOOOO....", `..O${cloth}............`, `.O${cloth}.............`]),
  };
}

export const NPC_HATS = {
  npc_kerchief_blue: kerchief("b", "b"),
  npc_kerchief_red: kerchief("r", "w"),
};

// 앞치마: 몸통 앞(가운데 여섯 칸)을 흰 천으로, 어깨끈 두 줄. 뒷모습은 허리끈만, 옆모습은 앞(오른쪽) 두 칸
const APRON_LEFT = 5;
const APRON_RIGHT = 10;
const BODY_TOP = 12;
const WAIST = 14;
const SIDE_FRONT = 10;
export const NPC_OUTFITS = {
  npc_apron: { legs: "keep", rule: (x, y, view) => {
    if (view === "back") return y === WAIST ? "w" : null;
    if (view === "side") return x >= SIDE_FRONT && y > BODY_TOP ? "w" : null;
    if (y === BODY_TOP) return x === APRON_LEFT || x === APRON_RIGHT ? "w" : null;
    return x >= APRON_LEFT && x <= APRON_RIGHT ? "w" : null;
  } },
};

const npc = (look) => ({ kind: "npc", has_photo: false, photo_url: null, look: {
  base: "human", eyes: "round", glasses: "none", pattern: "none", effect: "none", trail: "none", ...look,
} });

export const NPC_LOOKS = Object.freeze({
  janitor: npc({ hair: "short", hat: "npc_kerchief_blue", outfit: "npc_apron",
    colors: { skin: "#f2c9a5", hair: "#6b5a4e", outfit: "#7f93bd" } }),
  shopkeeper: npc({ hair: "curly", hat: "npc_kerchief_red", outfit: "npc_apron",
    colors: { skin: "#ffe0c7", hair: "#4a3b3f", outfit: "#ffb36b" } }),
});
