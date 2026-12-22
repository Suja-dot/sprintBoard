// 옷 그림 (상점 F37 → 8차 F78, 2026-12-13). 자세마다 따로 그리지 않고 몸 칸을 규칙으로 다시 칠한다.
// 옷 한 벌 = { rule, legs?, over?, overHead? }
//   rule(x, y, view, cell): 옷 칸(C)과 다리 칸(P)에 칠할 글자 또는 null(그대로). cell 로 다리인지 안다.
//   legs: "keep" — 다리는 일부러 그대로(바지 P). 이때 rule 은 옷 칸에만 불린다.
//   over: { front, side, back } 몸 밖으로 나오는 천(꼬리·가운 자락·치마 폭·가시) — 몸 다음, 머리 앞에.
//   overHead: { front, side, back } 머리 위(잠옷 후드·귀·뿔) — 머리 다음, 모자 앞에(모자를 쓰면 모자가 덮는다).
// 몸 좌표(character.js 16×22): 몸통 12~17째 줄(가운데 4~11칸, 팔은 14·15째 줄의 3·12칸), 18째 줄 허리 테두리,
// 다리 19·20째 줄(걷기 프레임에서도 19째 줄은 같다), 21째 줄 신발. 옆모습은 오른쪽이 앞(4~11칸).
// 글자: X 옷 밝은 면(+0.6) · U 밝게(+0.35) · C 고른 옷 색 · V 어둡게(−0.25) · Z 진한 선(−0.5).
// 단색 옷은 X·C·V·Z 네 단계만 쓴다(설계 F79). 노란 우비는 고른 색 대신 고정 노랑 Y·g·y·J.
// 나머지 글자는 character.js 고정 색·look-art.js ART_COLORS 와 같다.

import { layer } from "./look-art.js";

const COLLAR = 12;
const CHEST = 13;
const CUFF = 15;
const BELT = 16;
const HEM = 17;
const LEG_LOW = 20;  // 다리 아랫줄: 반바지 아래 맨다리·장화·양말
const ARMS = new Set([3, 12]);
const middle = (x) => x === 7 || x === 8;
const between = (value, low, high) => value >= low && value <= high;
const cuff = (x, y) => y === CUFF && ARMS.has(x);

// base 위에 patch 의 '.' 아닌 칸을 덮은 layer 하나 (후드에 귀·뿔·가시를 얹을 때)
function withPatch(base, patchY, patchRows) {
  const top = Math.min(base.y, patchY);
  const bottom = Math.max(base.y + base.rows.length, patchY + patchRows.length);
  const rows = [];
  for (let y = top; y < bottom; y += 1) {
    const under = base.rows[y - base.y] || ".".repeat(base.rows[0].length);
    const over = patchRows[y - patchY];
    rows.push(over ? [...under].map((cell, x) => (over[x] === "." ? cell : over[x])).join("") : under);
  }
  return layer(top, rows);
}

// 잠옷 후드: 얼굴 둘레를 감싸고(앞), 뒤통수를 덮고(뒤), 옆에서는 앞쪽만 열린다. 머리(3~11째 줄)보다 한 칸 크다
function hood(cloth) {
  const fill = (count) => cloth.repeat(count);
  const top = ["....OOOOOOOO....", `...O${fill(8)}O...`, `..O${fill(10)}O..`];
  const bottom = "...OOOOOOOOOO...";
  return {
    front: layer(2, [...top, `..O${fill(2)}OOOOOO${fill(2)}O..`, ...Array(4).fill(`.O${cloth}O........O${cloth}O.`),
      `..O${cloth}O......O${cloth}O..`, bottom]),
    back: layer(2, [...top, ...Array(5).fill(`.O${fill(12)}O.`), `..O${fill(10)}O..`, bottom]),
    side: layer(2, [...top, `.O${fill(7)}OOOO...`, ...Array(4).fill(`.O${fill(6)}O.......`), `..O${fill(5)}O.......`,
      "...OOOOOO......."]),
  };
}

// 후드에 얹을 것(앞·옆·뒤마다 [시작 줄, 줄들])
function decoratedHood(cloth, patches) {
  const plain = hood(cloth);
  return Object.fromEntries(Object.entries(plain).map(([view, base]) => {
    const patchList = patches[view] || [];
    return [view, patchList.reduce((piece, [patchY, rows]) => withPatch(piece, patchY, rows), base)];
  }));
}

// 엉덩이 뒤 둥근 꼬리(곰·사슴): 뒤에서는 가운데, 옆에서는 왼쪽(등 쪽)으로
function roundTail(fur) {
  return {
    back: layer(16, [".......OO.......", `......O${fur}${fur}O......`, ".......OO......."]),
    side: layer(16, ["..OO............", `.O${fur}${fur}O...........`, "..OO............"]),
  };
}

// 꽃무늬: 가운데 Y, 꽃잎 R (가로·세로 한 칸)
function flowerAt(x, y, centers) {
  for (const [cx, cy] of centers) {
    const distance = Math.abs(x - cx) + Math.abs(y - cy);
    if (distance === 0) return "Y";
    if (distance === 1) return "R";
  }
  return null;
}
const ALOHA_FLOWERS = { front: [[5, 13], [10, 15], [6, 17]], back: [[6, 14], [10, 16], [4, 17]],
  side: [[6, 14], [9, 16]] };

// 등번호 10 (축구 유니폼 뒤): 1 은 5·6칸, 0 은 8~10칸
function shirtNumber(x, y) {
  if (!between(y, CHEST, BELT)) return false;
  const one = x === 6 || (x === 5 && y === CHEST);
  const zero = x === 8 || x === 10 || (x === 9 && (y === CHEST || y === BELT));
  return one || zero;
}

const LEG_STRIPE = new Set([5, 10]);  // 앞·뒤에서 다리 바깥 칸
// 색동(10차 F102 설빔): 가슴부터 한 줄씩 빨강·노랑·초록·파랑·분홍
const SAEKDONG = ["r", "y", "z", "b", "d"];

export const OUTFITS = {
  // 후드티(단색): 목둘레 후드, 끈 둘, 배 주머니, 뒤에 늘어진 후드. 바지는 그대로
  hoodie: { legs: "keep", rule: (x, y, view) => {
    if (y === HEM || cuff(x, y)) return "V";
    if (view === "back") {
      if (between(y, COLLAR, CHEST) && between(x, 5, 10)) return "V";
      if (y === 14 && between(x, 6, 9)) return "V";
      return y === CUFF && middle(x) ? "Z" : null;
    }
    if (view === "side") {
      if (y === COLLAR && between(x, 5, 6)) return "V";
      if (x === 11 && between(y, CHEST, 14)) return "X";
      if (y === CUFF && between(x, 8, 11)) return "Z";
      return y === BELT && between(x, 8, 11) ? "V" : null;
    }
    if (y === COLLAR) return "V";
    if ((x === 6 || x === 9) && between(y, CHEST, 14)) return "X";
    if (y === CUFF && between(x, 5, 10)) return "Z";
    if (y === BELT && between(x, 5, 10)) return "V";
    return x === 4 && between(y, CHEST, 14) ? "X" : null;
  } },
  // 줄무늬 니트(단색): 밝은 줄과 짙은 목·밑단
  stripe_knit: { legs: "keep", rule: (x, y) => {
    if (y === COLLAR || y === HEM) return "V";
    return y % 2 === 0 ? "X" : null;
  } },
  // 멜빵바지(단색): 밝은 셔츠 위 멜빵 끈 둘과 단추, 가슴 받이, 다리까지 같은 천(밑단 접힘)
  overalls: { rule: (x, y, view, cell) => {
    if (cell === "P") return y >= LEG_LOW ? "V" : "C";
    if (y >= CUFF) return ARMS.has(x) ? "X" : (view === "front" && y === BELT && middle(x) ? "V" : "C");
    if (view === "side") {
      if (x === 8) return "V";
      return x >= 9 && y >= CHEST ? "C" : "X";
    }
    if (x === 5 || x === 10) return view === "front" && y === 14 ? "X" : "V";
    const bib = view === "front" && ((y === CHEST && between(x, 6, 9)) || (y === 14 && between(x, 6, 9)));
    return bib ? "C" : "X";
  } },
  // 셔츠와 넥타이: 흰 셔츠·뾰족 칼라·고른 색 넥타이(매듭 + 넓은 끝), 회색 바지
  shirt_tie: { rule: (x, y, view, cell) => {
    if (cell === "P" || y === HEM) return "D";
    if (cuff(x, y)) return "L";
    if (view === "back") return y === COLLAR ? "L" : "W";
    if (view === "side") {
      if (y === COLLAR && between(x, 9, 10)) return "L";
      if (x === 11 && between(y, CHEST, CUFF)) return "C";
      return x === 11 && y === BELT ? "V" : "W";
    }
    if (y === COLLAR) return middle(x) ? "V" : "W";
    if (y === CHEST && (x === 6 || x === 9)) return "L";
    if (y === CUFF && between(x, 6, 9)) return "C";
    if (middle(x) && between(y, CHEST, 14)) return "C";
    return middle(x) && y === BELT ? "V" : "W";
  } },
  // 교복: 남색 재킷 앞섶 V, 흰 셔츠 칼라, 빨간 넥타이, 금 단추 둘, 회색 체크 바지(신발은 검정 테두리)
  blazer: { rule: (x, y, view, cell) => {
    if (cell === "P") return (x + y) % 2 === 0 ? "D" : "K";
    if (cuff(x, y)) return "G";
    if (view === "back") return y === COLLAR ? "G" : "N";
    if (view === "side") {
      if (y === COLLAR) return x === 11 ? "W" : (between(x, 9, 10) ? "G" : "N");
      if (x === 11 && y === CHEST) return "r";
      return x === 11 && (y === CUFF || y === BELT) ? "g" : "N";
    }
    if (middle(x) && between(y, COLLAR, CHEST)) return "r";
    if ((x === 6 || x === 9) && y === COLLAR) return "W";
    if ((x === 5 || x === 10) && y === COLLAR) return "G";
    if ((x === 6 || x === 9) && y === CHEST) return "G";
    if (middle(x) && y === 14) return "G";
    return x === 7 && (y === CUFF || y === BELT) ? "g" : "N";
  } },
  // 공룡 잠옷: 초록 한 벌(다리까지), 연두 배, 주황 등 가시(옆·뒤), 꼬리, 이빨 달린 후드
  dino_pajama: {
    rule: (x, y, view, cell) => {
      if (cell === "P") return "z";
      if (view === "back") return middle(x) && y % 2 === 1 ? "y" : "z";
      if (view === "side") {
        if (between(x, 10, 11) && y >= CHEST) return "x";
        return x === 4 && y % 2 === 1 ? "y" : "z";
      }
      const belly = (between(x, 6, 9) && between(y, 14, BELT)) || (middle(x) && (y === CHEST || y === HEM));
      if (belly) return "x";
      return x === 11 && y >= CHEST ? "s" : "z";
    },
    over: {
      front: layer(17, [".............OO.", ".............OzO", "............OzzO", "............OOO."]),
      side: layer(13, ["..Oy............", "................", "..Oy............", "................",
        "..Oz............", ".OzzO...........", "OzzO............", "OOO............."]),
      back: layer(17, ["......OzzO......", ".....OzzzzO.....", "......OzzO......", ".......OO......."]),
    },
    overHead: decoratedHood("z", {
      front: [[0, ["....O..OO..O....", "...OyOOyyOOyO..."]], [6, ["....W.W..W.W...."]]],
      side: [[1, ["....O.O.O......."]], [2, ["...OyOyOy......."]], [5, ["y..............."]],
        [8, ["y..............."]]],
      back: [[0, [".......OO.......", "......OyyO......"]], [5, [".......yy......."]], [8, [".......yy......."]]],
    }),
  },
  // 산타 옷: 빨강, 흰 털 깃·가운데 줄·소매·밑단, 검정 허리띠와 금 버클, 빨간 바지와 검정 장화
  santa_suit: { rule: (x, y, view, cell) => {
    if (cell === "P") return y >= LEG_LOW ? "p" : "r";
    if (y === COLLAR || y === HEM || cuff(x, y)) return "w";
    if (y === BELT) return view === "front" && middle(x) ? "g" : "p";
    if (view === "front" && middle(x)) return "w";
    return view === "side" && x === 11 ? "w" : "r";
  } },
  // 체크 셔츠(단색): 세로·가로 짙은 줄, 만나는 칸은 더 짙게, 밝은 칼라 끝. 바지는 그대로
  check_shirt: { legs: "keep", rule: (x, y, view) => {
    if (view !== "back" && y === COLLAR && (x === 6 || x === 9)) return "X";
    const vertical = x % 3 === 1;
    const horizontal = y % 3 === 1;
    if (vertical && horizontal) return "Z";
    return vertical || horizontal ? "V" : null;
  } },
  // 노란 우비: 고른 옷 색과 상관없이 늘 노랑(2026-12-13 사용자 결정 — 고른 색을 따르니 매점에서 보라색이었다).
  // 고정 노랑 네 단계 Y 밝은 노랑 · g 노랑 · y 그림자 주황 · J 진한 겨자. 무릎까지 오는 한 벌(밝게 번들거리는
  // 왼쪽), 단추 셋, 장화. 옷 칸을 그대로 두면 고른 색이 보이므로 규칙은 늘 글자를 돌려준다
  raincoat: {
    rule: (x, y, view, cell) => {
      if (cell === "P") return y >= LEG_LOW ? "J" : "g";
      if (y === COLLAR || cuff(x, y)) return "y";
      if (view === "side") {
        if (x === 11 && y % 2 === 1) return "J";
        return x === 5 && y < HEM ? "Y" : "g";
      }
      if (x === 4 && y < HEM) return "Y";
      if (view === "back") return y === CHEST && between(x, 6, 9) ? "y" : "g";
      if (x === 7 && y % 2 === 1) return "J";
      return x === 8 ? "y" : "g";
    },
    over: {
      front: layer(18, ["...OggggygggO...", "..OyyyyyyyyyyO.."]),
      side: layer(18, ["...OggggggggO...", "...OyyyyyyyyyO.."]),
      back: layer(18, ["...OggggggggO...", "..OyyyyyyyyyyO.."]),
    },
  },
  // 우주복: 흰 한 벌, 목 둘레 링, 가슴 조종판(앞)·생명 유지 가방(뒤·옆), 무릎 주름, 회색 장화
  spacesuit: {
    rule: (x, y, view, cell) => {
      if (cell === "P") {
        if (y >= LEG_LOW) return "K";
        return x % 2 === 0 ? "L" : "w";
      }
      if (y === COLLAR) return "L";
      if (y === BELT || cuff(x, y)) return "K";
      if (view === "back") {
        if (!between(x, 5, 10) || !between(y, CHEST, CUFF)) return "w";
        return x === 5 || x === 10 || y === CHEST ? "K" : "L";
      }
      if (view === "side") {
        if (x === 10 && y === CHEST) return "R";
        return x === 11 && y === CHEST ? "b" : "w";
      }
      const panel = { [CHEST]: ["D", "R", "g", "D"], 14: ["D", "b", "T", "D"] }[y];
      if (panel && between(x, 6, 9)) return panel[x - 6];
      return x === 11 ? "L" : "w";
    },
    over: {
      side: layer(12, ["...O............", "..OK............", "..OL............", "..OL............",
        "..OK............", "...O............"]),
    },
  },
  // 앞치마: 입던 옷 위에 목끈·허리끈·무릎까지 오는 앞판과 주머니, 뒤에 매듭. 바지는 그대로
  apron: {
    legs: "keep",
    rule: (x, y, view) => {
      if (view === "back") {
        if (y === COLLAR) return middle(x) ? "w" : null;
        if (y === CUFF) return between(x, 4, 11) ? "w" : null;
        return y === BELT && between(x, 6, 9) ? "w" : null;
      }
      if (view === "side") {
        if (y === COLLAR) return x === 9 ? "w" : null;
        if (y === CUFF && between(x, 4, 9)) return "w";
        return between(x, 10, 11) && y >= CHEST ? "w" : null;
      }
      if (y === COLLAR) return x === 6 || x === 9 ? "w" : null;
      if (y === CUFF && (x === 4 || x === 11)) return "w";
      if (y === BELT && between(x, 6, 9)) return "L";
      return between(x, 5, 10) && y >= CHEST ? "w" : null;
    },
    over: {
      front: layer(18, ["....OwwwwwwO....", "....OLLLLLLO...."]),
      side: layer(15, [".Ow.............", "..O.............", "................", "........OwwwO...",
        "........OLLLO..."]),
    },
  },
  // 체육복(단색): 지퍼 재킷, 몸 양옆 밝은 줄이 바지 바깥 줄로 이어지고, 같은 색 트레이닝 바지
  tracksuit: { rule: (x, y, view, cell) => {
    if (cell === "P") {
      const stripe = view === "side" ? x === 7 : LEG_STRIPE.has(x);
      return stripe ? "X" : "C";
    }
    if (view === "side") {
      if (x === 7) return "X";
      return y === COLLAR || y === HEM ? "V" : null;
    }
    if (x === 4 || x === 11) return "X";
    if (view === "front" && x === 8 && y > COLLAR) return y === CHEST ? "X" : "Z";
    return y === COLLAR || y === HEM ? "V" : null;
  } },
  // 하와이안 셔츠: 청록 바탕 큰 꽃무늬, 열린 칼라, 베이지 반바지와 맨다리
  aloha_shirt: { rule: (x, y, view, cell) => {
    if (cell === "P") return y >= LEG_LOW ? "S" : "u";
    if (view === "front" && y === COLLAR) {
      if (middle(x)) return "S";
      if (between(x, 5, 6) || between(x, 9, 10)) return "w";
    }
    return flowerAt(x, y, ALOHA_FLOWERS[view]) || "k";
  } },
  // 축구 유니폼: 빨간 셔츠, 흰 깃·가슴 줄·소매, 금 배지, 등번호 10(뒤), 흰 반바지와 빨간 긴 양말
  soccer_kit: { rule: (x, y, view, cell) => {
    if (cell === "P") return y >= LEG_LOW ? "r" : "W";
    if (y === COLLAR || cuff(x, y)) return "W";
    if (view === "back") return shirtNumber(x, y) ? "W" : "r";
    if (y === 14 && !ARMS.has(x)) return "W";
    return view === "front" && x === 10 && y === CHEST ? "g" : "r";
  } },
  // 실험 가운: 열린 앞섶 사이로 입던 옷, 가슴 주머니와 파란 펜, 아래 주머니, 무릎까지 오는 자락. 바지는 그대로
  lab_coat: {
    legs: "keep",
    rule: (x, y, view) => {
      if (cuff(x, y)) return "L";
      if (view === "back") return y === COLLAR || (middle(x) && y >= BELT) ? "L" : "W";
      if (view === "side") {
        if (x === 11) return null;
        return y === BELT && between(x, 8, 9) ? "L" : "W";
      }
      if (middle(x)) return null;
      if ((x === 6 || x === 9) && y === COLLAR) return "L";
      if (x === 5 && y === CHEST) return "b";
      if (y === 14 && between(x, 5, 6)) return "L";
      return y === BELT && (between(x, 4, 5) || between(x, 10, 11)) ? "L" : "W";
    },
    over: {
      front: layer(18, ["..OWWWO..OWWWO..", "..OLLLO..OLLLO.."]),
      side: layer(18, ["...OWWWWWWWWO...", "...OLLLLLLLLO..."]),
      back: layer(18, ["..OWWWWWWWWWWO..", "..OLLLLLLLLLLO.."]),
    },
  },
  // 셰프복: 흰 두 줄 단추 코트, 회색 깃, 검정·흰 체크 바지
  chef_coat: { rule: (x, y, view, cell) => {
    if (cell === "P") return (x + y) % 2 === 0 ? "p" : "L";
    if (y === COLLAR || cuff(x, y)) return "L";
    const buttonRow = y === CHEST || y === CUFF;
    if (view === "front" && buttonRow && (x === 6 || x === 9)) return "K";
    return view === "side" && buttonRow && x === 11 ? "K" : "W";
  } },
  // 한복: 짧은 노랑 저고리와 흰 동정, 빨간 고름, 색동 소매, 고른 색의 넓게 퍼진 치마(다리를 덮음)
  hanbok: {
    rule: (x, y, view, cell) => {
      if (cell === "P") return "C";
      if (ARMS.has(x) && y >= 14) return y === 14 ? "d" : "b";
      const ribbon = view === "side" ? x === 11 : x === 8;
      if (view !== "back" && ribbon && between(y, CHEST, CUFF)) return "r";
      if (y <= 14) {
        const collar = view === "side" ? between(x, 9, 10) : between(x, 5, 10);
        return y === COLLAR && view !== "back" && collar ? "w" : "Y";
      }
      return x === 5 || x === 10 ? "V" : "C";
    },
    over: {
      front: layer(18, ["..OCCVCCCCVCCO..", ".OCCVCCCCCCVCCO.", ".OOOOOOOOOOOOOO."]),
      side: layer(18, ["...OCCCVCCCCO...", "..OCCCVCCCCCCO..", "..OOOOOOOOOOOO.."]),
      back: layer(18, ["..OCCVCCCCVCCO..", ".OCCVCCCCCCVCCO.", ".OOOOOOOOOOOOOO."]),
    },
  },
  // 턱시도: 검정 재킷, 회색 옷깃, 나비넥타이, 흰 셔츠와 소매, 가슴 손수건, 바깥 줄 있는 검정 바지
  tuxedo: { rule: (x, y, view, cell) => {
    if (cell === "P") return LEG_STRIPE.has(x) ? "D" : "p";
    if (cuff(x, y)) return "W";
    if (view === "back") return "p";
    if (view === "side") {
      if (y === COLLAR) return x === 10 ? "O" : (x === 11 ? "W" : "p");
      if (x === 11 && y === CHEST) return "W";
      return x === 11 && y === BELT ? "D" : "p";
    }
    if (y === COLLAR) return between(x, 6, 9) ? "O" : (x === 5 || x === 10 ? "D" : "p");
    if (middle(x) && between(y, CHEST, 14)) return "W";
    if ((x === 6 || x === 9) && y === CHEST) return "D";
    if (x === 5 && y === 14) return "W";
    return x === 7 && y === BELT ? "D" : "p";
  } },
  // 곰돌이 인형 옷: 갈색 한 벌(다리까지), 배 동그라미, 둥근 귀 후드, 둥근 꼬리
  bear_suit: {
    rule: (x, y, view, cell) => {
      if (cell === "P") return "n";
      if (view === "back") return "n";
      if (view === "side") return between(x, 10, 11) && between(y, CHEST, BELT) ? "u" : "n";
      const round = (between(y, 14, CUFF) && between(x, 5, 10)) || ((y === CHEST || y === BELT) && between(x, 6, 9));
      if (round) return "u";
      return x === 11 ? "c" : "n";
    },
    over: roundTail("u"),
    overHead: decoratedHood("n", {
      front: [[0, ["..OOO......OOO..", ".OnunO....OnunO.", ".OnnnO....OnnnO."]]],
      back: [[0, ["..OOO......OOO..", ".OnnnO....OnnnO.", ".OnnnO....OnnnO."]]],
      side: [[0, [".....OOO........", "....OnunO.......", "....OnnnO......."]]],
    }),
  },
  // 루돌프 잠옷: 짙은 갈색 한 벌(다리까지), 크림색 배, 후드 위 뿔 둘과 눈·빨간 코, 흰 꼬리, 짙은 발굽
  reindeer_pajama: {
    rule: (x, y, view, cell) => {
      if (cell === "P") return y >= LEG_LOW ? "p" : "c";
      if (view === "back") return "c";
      if (view === "side") return between(x, 10, 11) && y >= CHEST ? "w" : "c";
      const belly = (between(x, 6, 9) && between(y, 14, HEM)) || (middle(x) && y === CHEST);
      return belly ? "w" : "c";
    },
    over: roundTail("w"),
    overHead: decoratedHood("c", {
      front: [[0, [".OuO.O....O.OuO.", "..OuOuO..OuOuO..", "...OuO....OuO..."]], [3, [".....E....E....."]],
        [4, [".......rr......."]]],
      back: [[0, [".OuO.O....O.OuO.", "..OuOuO..OuOuO..", "...OuO....OuO..."]]],
      side: [[0, ["...O.O..O.O.....", "...OuO..OuO.....", "....OuO..OuO...."]], [4, ["..........rr...."]]],
    }),
  },
  // 눈꽃 스웨터: 빨강, 흰 목·밑단·소매, 흰·초록 눈꽃 줄과 점, 청바지
  snow_sweater: { rule: (x, y, view, cell) => {
    if (cell === "P") return "b";
    if (y === COLLAR || y === HEM || cuff(x, y)) return "w";
    if (y === 14) return x % 2 === 0 ? "w" : "z";
    if (y === CHEST && x % 4 === 1) return "w";
    return y === CUFF && x % 4 === 3 ? "w" : "r";
  } },
  // 8차(F86) 엘프 옷: 초록 윗옷, 빨간 톱니 깃, 금 버클 허리띠, 뾰족한 밑단, 빨강·흰 줄무늬 타이츠
  elf_suit: {
    rule: (x, y, view, cell) => {
      if (cell === "P") return y >= LEG_LOW ? "w" : "r";
      if (y === COLLAR) return x % 2 === 0 ? "r" : "z";
      if (cuff(x, y)) return "r";
      if (y === BELT) return view === "front" && middle(x) ? "g" : "p";
      return x === 11 && view === "front" ? "s" : "z";
    },
    over: {
      front: layer(18, ["...OzOzOzOzO...."]),
      back: layer(18, ["...OzOzOzOzO...."]),
      side: layer(18, ["....OzOzOzOO...."]),
    },
  },
  // 8차(F86) 진저브레드 옷: 구운 반죽색 한 벌, 흰 아이싱 물결(목·소매·밑단·발목), 젤리 단추 둘
  gingerbread_suit: { rule: (x, y, view, cell) => {
    if (cell === "P") return y >= LEG_LOW && x % 2 === 0 ? "W" : "o";
    if (y === COLLAR || y === HEM) return x % 2 === 0 ? "W" : "o";
    if (cuff(x, y)) return "W";
    if (view === "front" && middle(x) && y === CHEST) return "r";
    return view === "front" && middle(x) && y === CUFF ? "z" : "o";
  } },
  // 10차(F102) 신년: 색동 설빔 — 몸통 전체가 다섯 빛깔 가로 줄(색동), 흰 동정, 짙은 고름, 고른 색 바지(발목 짙게)
  seolbim: { rule: (x, y, view, cell) => {
    if (cell === "P") return y >= LEG_LOW ? "V" : "C";
    if (y === COLLAR) {
      const collar = view === "side" ? between(x, 9, 10) : between(x, 5, 10);
      return view !== "back" && collar ? "w" : "d";
    }
    const ribbon = view === "side" ? x === 11 : x === 8;
    if (view !== "back" && ribbon && between(y, CHEST, 14)) return "I";
    return SAEKDONG[(y - CHEST) % SAEKDONG.length];
  } },
  // 10차(F102) 신년: 양 후드 — 흰 양털(밝은 회색 l 곱슬 점), 후드 위 둥글게 말린 뿔 둘. 바지는 그대로
  sheep_hoodie: {
    legs: "keep",
    rule: (x, y) => {
      if (y === HEM || cuff(x, y)) return "l";
      return (x + y) % 3 === 0 ? "l" : "w";
    },
    overHead: decoratedHood("w", {
      front: [[0, ["..OO........OO..", ".OuuO......OuuO.", ".OuOO......OOuO."]]],
      back: [[0, ["..OO........OO..", ".OuuO......OuuO.", ".OOuO......OuOO."]]],
      side: [[0, ["....OO..........", "...OuuO.........", "...OuOO........."]]],
    }),
  },
};
