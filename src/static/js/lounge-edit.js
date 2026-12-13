// 쉼터 가구 옮기기 모드 (8차 2단계 F87): 교실 꾸미기 창의 '가구 옮기기' → 쉼터 바닥에 칸 선을 보이고
// 가구를 끌거나(포인터) 고른 뒤 화살표로 한 칸씩 옮긴다. 겹치면 빨간 테두리(.lounge-bad)로 보이고 거기서 놓으면
// 처음 자리로 돌아간다. '저장' 은 옮긴 것만 PUT /room/layout 으로 보내 교실 사람 모두에게 같은 자리가 되게 하고,
// 그사이 다른 사람이 옮겼으면(409) 보드를 다시 받아 모드를 다시 연다. 옮기는 동안 쉼터의 사람·동물은 잠깐 숨는다.
// 자리가 없는 것(금붕어 어항)은 서버 자리가 없어 옮기지 않고, 그동안 숨긴다(저장 뒤 빈자리에 저절로).
// 8차 3단계 F92: 옆모습이 있는 가구(소파·안락의자·TV·피아노)는 고른 뒤 '돌리기' 나 R 키로 앞 → 오른쪽 → 왼쪽 → 앞.
// 옆으로 서면 가로·세로 칸 수가 바뀌므로, 그 자리에서 다른 가구와 겹치거나 바닥을 벗어나면 돌리지 않고 알린다.

import { api, byId, showError, toast } from "./api.js";
import { fits, LOUNGE_COLS, LOUNGE_ROWS } from "./lounge-grid.js";
import { FURNITURE } from "./room-art.js";
import { drawFurniture } from "./room-view.js";
import { remPx } from "./walk.js";

const STEPS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const CONFLICT = 409;
const FRONT = "front";
const FACING_ORDER = [FRONT, "right", "left"];
const FACING_NAMES = { front: "앞 보기", right: "오른쪽 보기", left: "왼쪽 보기" };
const TURN_KEY = "KeyR";  // event.code: 한글 입력기에서도 같은 자리 키
const CANNOT_TURN_HERE = "여기서는 돌릴 수 없어요. 빈 곳으로 옮긴 뒤 돌려 주세요.";

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

export function createLoungeEdit({ room, lounge, projectId, pausers, reload }) {
  const bar = byId("lounge-edit-bar");
  const errorBox = byId("lounge-edit-error");
  const floor = lounge.floor();
  const turnButton = byId("lounge-edit-turn");
  let pieces = [];  // { id, x, y, w, d, facing, node, start: {x, y, w, d, facing} }
  let names = new Map();
  let drag = null;  // { piece, pointerX, pointerY, fromX, fromY }
  let selected = null;  // 돌리기 대상: 마지막으로 고른(포커스한) 가구
  let active = false;

  const others = (piece) => pieces.filter((other) => other !== piece);
  const fitsAt = (piece, x, y) => fits({ ...piece, x, y }, others(piece), LOUNGE_COLS, LOUNGE_ROWS);
  const pieceOf = (target) => pieces.find((piece) => piece.node === target.closest?.(".lounge-piece"));

  const nameOf = (piece) => names.get(piece.id) || piece.id;
  const turnable = (piece) => Boolean(piece && FURNITURE[piece.id]?.side);

  function label(piece) {
    const facing = turnable(piece) ? `, ${FACING_NAMES[piece.facing]}` : "";
    piece.node.setAttribute("aria-label", `${nameOf(piece)} 옮기기${facing}, 가로 ${piece.x} 세로 ${piece.y}`);
  }

  // 고른 가구가 옆모습이 있을 때만 '돌리기' 를 켠다
  function select(piece) {
    selected = piece || null;
    turnButton.disabled = !turnable(selected);
    turnButton.setAttribute("aria-label", turnable(selected) ? `${nameOf(selected)} 돌리기` : "돌리기");
  }

  // 방향을 바꾸고 그림·칸 크기를 다시 맞춘다. 앞 ↔ 옆이면 가로·세로 칸 수가 바뀐다
  function setFacing(piece, facing, size) {
    piece.facing = facing;
    piece.w = size.w;
    piece.d = size.d;
    FACING_ORDER.forEach((name) => piece.node.classList.toggle(`facing-${name}`, name === facing));
    piece.node.replaceChildren(drawFurniture(piece.id, { facing }));
    lounge.place(piece.node, piece);
    label(piece);
  }

  function turnedSize(piece, facing) {
    const swap = (piece.facing === FRONT) !== (facing === FRONT);
    return swap ? { w: piece.d, d: piece.w } : { w: piece.w, d: piece.d };
  }

  // 끄는 동안은 돌리지 않는다: 놓을 때 되돌아갈 처음 자리가 돌린 크기와 맞지 않을 수 있다
  function turn(piece) {
    if (drag || !turnable(piece)) return;
    const next = FACING_ORDER[(FACING_ORDER.indexOf(piece.facing) + 1) % FACING_ORDER.length];
    const size = turnedSize(piece, next);
    if (!fits({ ...piece, ...size }, others(piece), LOUNGE_COLS, LOUNGE_ROWS)) {
      errorBox.textContent = CANNOT_TURN_HERE;
      return;
    }
    errorBox.textContent = "";
    setFacing(piece, next, size);
  }

  function moveTo(piece, x, y) {
    piece.x = x;
    piece.y = y;
    lounge.place(piece.node, piece);
    label(piece);
  }

  function setPaused(on) {
    pausers.forEach((target) => target.pause(on));
  }

  function start(itemNames = new Map()) {
    if (active || lounge.layout().packed) return;
    active = true;
    names = itemNames;
    lounge.setEditing(true);
    setPaused(true);
    room.classList.add("lounge-editing");
    errorBox.textContent = "";
    bar.hidden = false;
    pieces = lounge.layout().pieces.filter((item) => item.movable).map((item) => {
      const node = lounge.pieceNode(item.id);
      node.tabIndex = 0;
      node.setAttribute("role", "button");
      return { ...item, node, start: { x: item.x, y: item.y, w: item.w, d: item.d, facing: item.facing } };
    });
    pieces.forEach(label);
    select(pieces[0]);
    pieces[0]?.node.focus();
  }

  // 모드를 끝낸다. 쉼터는 받아 둔 보드(저장했으면 새 자리)로 다시 그려지고 사람·동물이 다시 움직인다
  function finish() {
    active = false;
    drag = null;
    pieces = [];
    select(null);
    bar.hidden = true;
    room.classList.remove("lounge-editing");
    lounge.setEditing(false);
    setPaused(false);
  }

  function cancel() {
    if (!active) return;
    pieces.forEach((piece) => {
      if (piece.facing !== piece.start.facing) setFacing(piece, piece.start.facing, piece.start);
      moveTo(piece, piece.start.x, piece.start.y);
    });
    finish();
  }

  async function save() {
    const moved = pieces.filter((piece) => piece.x !== piece.start.x || piece.y !== piece.start.y
      || piece.facing !== piece.start.facing);
    if (!moved.length) {
      finish();
      return;
    }
    const moves = moved.map((piece) => ({ item_id: piece.id, x: piece.x, y: piece.y, facing: piece.facing }));
    const saveButton = byId("lounge-edit-save");
    saveButton.disabled = true;  // 응답을 기다리는 동안 두 번 보내지 않게
    try {
      await api(`/api/projects/${projectId}/room/layout`, { method: "PUT", body: { moves } });
    } catch (error) {
      saveButton.disabled = false;
      if (error.status === CONFLICT) await reopen(error);
      else showError(errorBox, error);
      return;
    }
    saveButton.disabled = false;
    // 저장은 됐다. 다시 받기가 실패해도 다음 폴링이 새 자리를 가져오므로 모드는 끝낸다
    await reload().catch(() => {});
    finish();
  }

  // 그사이 다른 사람이 옮겼다(409): 알리고 보드를 다시 받아 새 자리로 모드를 다시 연다 (그동안 취소했으면 그대로)
  async function reopen(error) {
    toast(error.message);
    const shown = names;
    await reload().catch(() => {});
    if (!active) return;
    finish();
    start(shown);
  }

  function onPointerDown(event) {
    const piece = active && pieceOf(event.target);
    if (!piece || event.button !== 0) return;
    event.preventDefault();
    piece.node.focus();
    select(piece);
    piece.node.setPointerCapture(event.pointerId);
    drag = { piece, pointerX: event.clientX, pointerY: event.clientY, fromX: piece.x, fromY: piece.y };
  }

  // 칸에 맞춰 따라오고, 바닥 밖으로는 나가지 않는다. 겹치면 빨간 테두리
  function onPointerMove(event) {
    if (!drag) return;
    const { piece } = drag;
    const cell = remPx();
    const x = clamp(drag.fromX + Math.round((event.clientX - drag.pointerX) / cell), 0, LOUNGE_COLS - piece.w);
    const y = clamp(drag.fromY + Math.round((event.clientY - drag.pointerY) / cell), 0, LOUNGE_ROWS - piece.d);
    if (x !== piece.x || y !== piece.y) moveTo(piece, x, y);
    piece.node.classList.toggle("lounge-bad", !fitsAt(piece, x, y));
  }

  function onPointerUp() {
    if (!drag) return;
    const { piece, fromX, fromY } = drag;
    if (!fitsAt(piece, piece.x, piece.y)) moveTo(piece, fromX, fromY);
    piece.node.classList.remove("lounge-bad");
    drag = null;
  }

  function onKeyDown(event) {
    if (!active) return;
    if (event.key === "Escape") {
      event.preventDefault();
      cancel();
      return;
    }
    const plainKey = !event.ctrlKey && !event.metaKey && !event.altKey;  // Ctrl+R 새로고침은 그대로
    if (plainKey && event.code === TURN_KEY && pieceOf(event.target)) {
      event.preventDefault();
      turn(pieceOf(event.target));
      return;
    }
    const step = STEPS[event.key];
    const piece = step && pieceOf(event.target);
    if (!piece) return;
    event.preventDefault();
    const [dx, dy] = step;
    if (fitsAt(piece, piece.x + dx, piece.y + dy)) moveTo(piece, piece.x + dx, piece.y + dy);
  }

  floor.addEventListener("pointerdown", onPointerDown);
  floor.addEventListener("pointermove", onPointerMove);
  floor.addEventListener("pointerup", onPointerUp);
  floor.addEventListener("pointercancel", onPointerUp);
  floor.addEventListener("focusin", (event) => {
    if (active && pieceOf(event.target)) select(pieceOf(event.target));
  });
  document.addEventListener("keydown", onKeyDown);
  byId("lounge-edit-save").addEventListener("click", save);
  byId("lounge-edit-cancel").addEventListener("click", cancel);
  turnButton.addEventListener("click", () => turn(selected));

  return { start, active: () => active };
}
