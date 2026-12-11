// 쉼터와 교실 바닥·벽 (2026-12-10 3단계, F42·F43·F44): 보드 응답의 decor(놓인 것, 데이터 파일 순서)로 그린다.
//   - 바닥재·벽지: #room 에 floor-*·wall-* 클래스 (room.css 가 무늬를 칠한다). 없으면 지금 체크 타일·벽
//   - 러그: 책상 바닥(#floor) 안, 책상 무리 아래에 깔리는 요소 (office.js 가 책상과 함께 넣는다)
//   - 쉼터(#lounge): 책상 바닥 아래 띠. 가구·어항이 바닥 선에 맞춰 줄지어 서고, 좁은 화면이면 두 줄로
// measure() 는 돌아다니는 사람(wander.js)·동물(pets.js)이 쓸 자리를 잰다: 쉼터 줄마다 앞 통로와 그리로
// 내려가는 틈(gates), 가구마다 앞·옆·앉는 자리·고양이가 올라가는 자리.

import { el } from "./api.js";
import { FURNITURE } from "./room-art.js";
import { decorClass, drawFurniture } from "./room-view.js";

const SURFACE = /^(floor|wall)-/;
const WALK_BELOW_REM = 1;    // 가구 밑선에서 이만큼 아래가 그 줄의 앞 통로
const GATE_MIN_REM = 1.25;   // 가구 사이가 이만큼은 벌어져야 지나다닌다
const SIDE_REM = 1.1;        // 옆에서 쓰는 가구(정수기·화분)는 오른쪽 이만큼에 선다
const ROW_EPS = 4;
const TV_WITH = "sofa";      // 소파에 누가 앉으면 TV 가 켜진다

export function createLounge({ room, lounge }) {
  let shownKey = "";
  let hamsterInCage = false;
  const using = new Set();

  function applySurfaces(decor) {
    [...room.classList].filter((name) => SURFACE.test(name)).forEach((name) => room.classList.remove(name));
    decor.filter((item) => item.slot === "floor" || item.slot === "wall")
      .forEach((item) => room.classList.add(decorClass(item.item_id)));
  }

  function piece(item) {
    const art = drawFurniture(item.item_id, { hamster: item.item_id === "hamster_cage" && hamsterInCage });
    const node = el("div", { class: `lounge-piece piece-${item.item_id}`, dataset: { piece: item.item_id } }, art);
    const watched = item.item_id === "tv" && using.has(TV_WITH);  // 다시 그려도 소파에 누가 있으면 TV 는 켜진 채
    if (using.has(item.item_id) || watched) node.classList.add("in-use");
    return node;
  }

  // 같은 것이 놓여 있으면 다시 그리지 않는다 (3초 폴링마다 움직임이 처음부터 시작하지 않게)
  function render(decor = []) {
    const placed = new Set(decor.map((item) => item.item_id));
    hamsterInCage = placed.has("hamster") && placed.has("hamster_cage");
    const key = JSON.stringify([decor, hamsterInCage]);
    if (key === shownKey) return;
    shownKey = key;
    applySurfaces(decor);
    const pieces = decor.filter((item) => FURNITURE[item.item_id]);
    lounge.replaceChildren(...pieces.map(piece));
    lounge.hidden = pieces.length === 0;
  }

  // 책상 바닥에 깔 러그 (없으면 빈 목록)
  function rugNodes(decor = []) {
    const rug = decor.find((item) => item.slot === "rug");
    return rug ? [el("div", { class: `rug ${decorClass(rug.item_id)}`, "aria-hidden": "true" })] : [];
  }

  function pieceNode(id) {
    return lounge.querySelector(`[data-piece="${id}"]`);
  }

  function setInUse(id, on) {
    if (on) using.add(id);
    else using.delete(id);
    pieceNode(id)?.classList.toggle("in-use", on);
    if (id === TV_WITH) pieceNode("tv")?.classList.toggle("in-use", on);
  }

  return { render, rugNodes, pieceNode, setInUse, measure: (base, rem) => measureLounge(lounge, base, rem),
    hamsterInCage: () => hamsterInCage };
}

function boxOf(node, base) {
  const rect = node.getBoundingClientRect();
  return { left: rect.left - base.left, right: rect.right - base.left, top: rect.top - base.top,
    bottom: rect.bottom - base.top };
}

// 가구 그림 한 칸의 크기(px)와, 칸 자리 [x, y] → 층 좌표
function cellPoint(spot, [x, y]) {
  return { x: spot.left + (x + 0.5) * spot.cell, y: spot.top + y * spot.cell };
}

function spotOf(node, base, rem) {
  const id = node.dataset.piece;
  const art = FURNITURE[id];
  const svg = node.querySelector("svg");
  const box = boxOf(svg, base);
  const cell = (box.right - box.left) / art.rows[0].length;
  const top = box.bottom - art.rows.length * cell;  // 김처럼 위로 올라가는 줄은 빼고 가구 윗선
  const spot = { id, ...box, top, cell, x: (box.left + box.right) / 2 };
  spot.seats = (art.seats || []).map((x) => ({ x: cellPoint(spot, [x, 0]).x, y: box.bottom + rem * 0.15 }));
  spot.perches = (art.perches || []).map((at) => cellPoint(spot, at));
  if (art.den) spot.den = cellPoint(spot, art.den);
  return spot;
}

// 한 줄의 가구 사이 틈 (앞 통로로 내려가는 길). 줄 양 끝 바깥도 틈이다
function gatesOf(row, edges, rem) {
  const sorted = [...row].sort((a, b) => a.left - b.left);
  const bounds = [edges[0], ...sorted.flatMap((spot) => [spot.left, spot.right]), edges[1]];
  const gates = [];
  for (let index = 0; index < bounds.length; index += 2) {
    const [from, to] = [bounds[index], bounds[index + 1]];
    if (to - from >= rem * GATE_MIN_REM) gates.push((from + to) / 2);
  }
  return gates;
}

function measureLounge(lounge, base, rem) {
  if (lounge.hidden || !lounge.children.length) return null;
  const spots = [...lounge.children].map((node) => spotOf(node, base, rem));
  const box = boxOf(lounge, base);
  const edges = [box.left + rem, box.right - rem];
  const rows = [];
  for (const spot of [...spots].sort((a, b) => a.bottom - b.bottom)) {
    const row = rows.find((other) => Math.abs(other.bottom - spot.bottom) < ROW_EPS);
    if (row) row.spots.push(spot);
    else rows.push({ bottom: spot.bottom, spots: [spot] });
  }
  const levels = rows.map((row) => ({ y: row.bottom + rem * WALK_BELOW_REM, gates: gatesOf(row.spots, edges, rem),
    x0: edges[0], x1: edges[1] }));
  // 가구 앞(뒷모습으로 서서 쓴다)·오른쪽 옆(왼쪽을 보고 쓴다)은 그 줄의 앞 통로 위
  rows.forEach((row, index) => row.spots.forEach((spot) => {
    spot.walkY = levels[index].y;
    spot.front = { x: spot.x, y: spot.walkY };
    spot.side = { x: spot.right + rem * SIDE_REM, y: spot.walkY };
  }));
  return { levels, pieces: new Map(spots.map((spot) => [spot.id, spot])) };
}
