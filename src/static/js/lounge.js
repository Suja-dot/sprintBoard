// 쉼터와 교실 바닥·벽 (2026-12-10 3단계, F42·F43·F44 → 8차 2단계 F87·F88): 보드 응답의 decor(놓인 것)로 그린다.
//   - 바닥재·벽지: #room 에 floor-*·wall-* 클래스 (room.css 가 무늬를 칠한다). 없으면 지금 체크 타일·벽
//   - 러그: 책상 바닥(#floor) 안, 책상 무리 아래에 깔리는 요소 (office.js 가 책상과 함께 넣는다)
//   - 쉼터(#lounge): 책상 바닥 아래의 칸 바닥(.lounge-floor, 넓은 화면 64 × 12칸, 한 칸 1rem). 가구는 서버가 정한
//     자리(x, y, 너비 w, 깊이 d 칸)에 바닥선이 차지한 칸의 아랫줄에 닿게 선다. 쉼터가 64rem 보다 좁으면 저장된 자리
//     순서대로 그 너비에 접어 놓는다(packLayout). 금붕어 어항처럼 자리가 없는 것은 빈자리에 저절로.
// measure() 는 돌아다니는 사람(wander.js)·동물(pets.js)이 쓸 칸 바닥을 잰다: 막힌 칸, 갈 수 있는 칸, 입구(맨 윗줄 빈 칸),
// 가구마다 앉는 자리·앞·옆·올라가는 자리(lounge-grid.js useSpots).

import { el } from "./api.js";
import {
  ART_PER_CELL, blockedCells, cellKey, freeSpot, LOUNGE_COLS, LOUNGE_ROWS, packLayout, reachable, useSpots,
} from "./lounge-grid.js";
import { FURNITURE } from "./room-art.js";
import { decorClass, drawFurniture, furnitureShape } from "./room-view.js";
import { remPx } from "./walk.js";

const SURFACE = /^(floor|wall)-/;
const SEAT_DROP_REM = 0.15;  // 앉는 자리: 가구 밑선에서 이만큼 아래 (앞 칸에서 한 걸음 올라가 앉는다)
const TV_WITH = ["sofa", "armchair"];  // 여기에 누가 앉으면 TV 가 켜진다

const pick = (list) => list[Math.floor(Math.random() * list.length)];

// onLayout(moved): 놓인 가구가 바뀌어 다시 그렸을 때(처음 그릴 때 빼고) 자리가 바뀌거나 새로 놓이거나 빠진 가구 id
export function createLounge({ room, lounge, onLayout = () => {} }) {
  let shownKey = "";
  let hamsterInCage = false;
  let lastDecor = [];
  let layout = { pieces: [], cols: LOUNGE_COLS, rows: LOUNGE_ROWS, packed: false };
  let editing = false;
  const using = new Set();
  const floor = el("div", { class: "lounge-floor" });
  lounge.replaceChildren(floor);

  function applySurfaces(decor) {
    [...room.classList].filter((name) => SURFACE.test(name)).forEach((name) => room.classList.remove(name));
    decor.filter((item) => item.slot === "floor" || item.slot === "wall")
      .forEach((item) => room.classList.add(decorClass(item.item_id)));
  }

  // 쉼터에 들어갈 칸 수: 넓으면 64, 좁으면 그 너비에 들어가는 만큼
  function columnsNow() {
    const width = lounge.hidden ? lounge.parentElement.clientWidth : lounge.clientWidth;  // 숨으면 너비가 0
    const fit = Math.floor(width / remPx());
    return fit >= LOUNGE_COLS ? LOUNGE_COLS : Math.max(1, fit);
  }

  // 서버 자리가 있는 가구 + 자리 없는 것(어항)은 빈자리에. 좁은 화면이면 접는다
  function layoutOf(decor, cols) {
    const shaped = decor.filter((item) => FURNITURE[item.item_id]).map((item) => {
      const art = FURNITURE[item.item_id];
      const w = item.w ?? Math.ceil(art.rows[0].length / ART_PER_CELL);
      return { id: item.item_id, x: item.x, y: item.y, w, d: item.d ?? 1, facing: item.facing || "front",
        movable: item.x !== undefined };
    });
    const pieces = shaped.filter((item) => item.movable);
    for (const extra of shaped.filter((item) => !item.movable)) {
      const spot = freeSpot(pieces, extra.w, extra.d, LOUNGE_COLS, LOUNGE_ROWS);
      if (spot) pieces.push({ ...extra, ...spot });
    }
    if (cols >= LOUNGE_COLS) return { pieces, cols, rows: LOUNGE_ROWS, packed: false };
    const packed = packLayout(pieces, cols);
    return { pieces: packed.pieces, cols, rows: packed.rows, packed: true };
  }

  function place(node, item) {
    node.style.setProperty("--x", item.x);
    node.style.setProperty("--y", item.y);
    node.style.setProperty("--d", item.d);
  }

  function piece(item) {
    const art = drawFurniture(item.id, { hamster: item.id === "hamster_cage" && hamsterInCage, facing: item.facing });
    const auto = item.movable ? "" : " lounge-auto";  // 자리 없는 어항: 옮기기 모드에서 숨긴다
    const node = el("div", { class: `lounge-piece piece-${item.id} facing-${item.facing}${auto}`,
      dataset: { piece: item.id } }, art);
    place(node, item);
    const watched = item.id === "tv" && TV_WITH.some((id) => using.has(id));  // 다시 그려도 소파에 누가 있으면 TV 는 켜진 채
    if (using.has(item.id) || watched) node.classList.add("in-use");
    return node;
  }

  function draw() {
    floor.style.setProperty("--cols", layout.cols);
    floor.style.setProperty("--rows", layout.rows);
    lounge.classList.toggle("lounge-packed", layout.packed);
    floor.replaceChildren(...layout.pieces.map(piece));
    lounge.hidden = layout.pieces.length === 0;
  }

  // 같은 것이 놓여 있으면 다시 그리지 않는다 (3초 폴링마다 움직임이 처음부터 시작하지 않게).
  // 옮기기 모드 동안은 받아 두기만 하고 끝나면 그린다
  function render(decor = lastDecor, { force = false } = {}) {
    lastDecor = decor;
    if (editing) return;
    const placed = new Set(decor.map((item) => item.item_id));
    hamsterInCage = placed.has("hamster") && placed.has("hamster_cage");
    const cols = columnsNow();
    const key = JSON.stringify([decor, hamsterInCage, cols]);
    if (key === shownKey && !force) return;
    shownKey = key;
    applySurfaces(decor);
    const before = layout;
    layout = layoutOf(decor, cols);
    draw();
    const moved = changedPieces(before.pieces, layout.pieces);
    if (before.pieces.length && moved.size) onLayout(moved);
  }

  // 화면 너비가 바뀌어 접기·펴기가 달라지면 다시 놓는다
  new ResizeObserver(() => {
    if (!editing && columnsNow() !== layout.cols) render(lastDecor);
  }).observe(lounge);

  // 책상 바닥에 깔 러그 (없으면 빈 목록)
  function rugNodes(decor = []) {
    const rug = decor.find((item) => item.slot === "rug");
    return rug ? [el("div", { class: `rug ${decorClass(rug.item_id)}`, "aria-hidden": "true" })] : [];
  }

  function pieceNode(id) {
    return floor.querySelector(`[data-piece="${id}"]`);
  }

  function setInUse(id, on) {
    if (on) using.add(id);
    else using.delete(id);
    pieceNode(id)?.classList.toggle("in-use", on);
    if (TV_WITH.includes(id)) pieceNode("tv")?.classList.toggle("in-use", TV_WITH.some((seat) => using.has(seat)));
  }

  // 옮기기 모드(lounge-edit.js): 그동안 폴링이 다시 그리지 않게 하고, 끝나면 받아 둔 decor 로 다시 그린다
  function setEditing(on) {
    editing = on;
    if (!on) render(lastDecor, { force: true });
  }

  return {
    render, rugNodes, pieceNode, setInUse, setEditing, place,
    floor: () => floor,
    layout: () => layout,
    measure: (base, rem) => measureLounge(floor, lounge, layout, base, rem),
    hamsterInCage: () => hamsterInCage,
  };
}

// 두 배치 사이에 자리·방향이 바뀌었거나 한쪽에만 있는 가구 id
function changedPieces(before, after) {
  const spot = (pieces) => new Map(pieces.map((piece) => [piece.id, `${piece.x},${piece.y},${piece.facing}`]));
  const old = spot(before);
  const now = spot(after);
  const ids = new Set([...old.keys(), ...now.keys()]);
  return new Set([...ids].filter((id) => old.get(id) !== now.get(id)));
}

function boxOf(node, base) {
  const rect = node.getBoundingClientRect();
  return { left: rect.left - base.left, right: rect.right - base.left, top: rect.top - base.top,
    bottom: rect.bottom - base.top };
}

// 가구 하나의 그림 자리와 쓰는 자리(층 좌표 px). 그림 한 픽셀 크기는 그림 너비 ÷ 그림 칸 수.
// 옆으로 돌린 가구(F92)는 앉는 자리가 그림 위 점이고 걸어가 닿는 곳은 옆 칸 한가운데
function spotOf(node, item, grid, base, rem) {
  const art = furnitureShape(item.id, item.facing);
  const box = boxOf(node.querySelector("svg"), base);
  const pixel = (box.right - box.left) / art.rows[0].length;
  const top = box.bottom - art.rows.length * pixel;  // 김처럼 위로 올라가는 줄은 빼고 가구 윗선
  const artPoint = ([x, y]) => ({ x: box.left + (x + 0.5) * pixel, y: top + y * pixel });
  const ground = (cell, x) => ({ x, y: grid.pointOf(cell).y });
  const uses = useSpots(item, art, grid.ok);
  const perchOf = ({ at, ground: cell }) => ({ ...artPoint(at),
    ground: art.turned ? grid.pointOf(cell) : ground(cell, artPoint(at).x) });
  const pointOrNull = (cell) => cell && grid.pointOf(cell);
  return {
    id: item.id, facing: item.facing, ...box, top, cell: pixel, x: (box.left + box.right) / 2,
    seats: uses.seats.map(({ artX, at, ground: cell }) => {
      if (art.turned) return { ...artPoint(at), ground: grid.pointOf(cell) };
      const x = artPoint([artX, 0]).x;
      return { x, y: box.bottom + rem * SEAT_DROP_REM, ground: ground(cell, x) };
    }),
    perches: uses.perches.map(perchOf),
    den: uses.den ? perchOf(uses.den) : null,
    front: pointOrNull(uses.front),
    side: pointOrNull(uses.side),
    leftSide: pointOrNull(uses.leftSide),
  };
}

function measureLounge(floor, lounge, layout, base, rem) {
  if (lounge.hidden || !layout.pieces.length) return null;
  const box = boxOf(floor, base);
  const { cols, rows } = layout;
  const blocked = blockedCells(layout.pieces);
  const ok = reachable(blocked, cols, rows);
  const origin = { x: box.left, y: box.top };
  const pointOf = ({ c, r }) => ({ x: origin.x + (c + 0.5) * rem, y: origin.y + (r + 0.5) * rem });
  const cellOf = (point) => {
    const cell = { c: Math.floor((point.x - origin.x) / rem), r: Math.floor((point.y - origin.y) / rem) };
    return cell.c >= 0 && cell.r >= 0 && cell.c < cols && cell.r < rows ? cell : null;
  };
  const grid = { cols, rows, cell: rem, origin, blocked, ok, pointOf, cellOf };
  const nodes = new Map([...floor.children].map((node) => [node.dataset.piece, node]));
  const pieces = new Map(layout.pieces.filter((item) => nodes.has(item.id))
    .map((item) => [item.id, spotOf(nodes.get(item.id), item, grid, base, rem)]));
  const cells = [...ok].map((key) => {
    const [c, r] = key.split(",").map(Number);
    return { c, r };
  });
  return {
    ...grid,
    entries: cells.filter((cell) => cell.r === 0).map((cell) => cell.c),
    pieces,
    randomSpot: () => (cells.length ? pointOf(pick(cells)) : null),
    onFloor: (point) => {
      const cell = cellOf(point);
      return Boolean(cell && ok.has(cellKey(cell)));
    },
  };
}
