// 화이트보드 뒤집기 (9차 F99): 오른쪽 나무 테두리(보이지 않는 띠)를 잡고 왼쪽으로 끌면 끄는 만큼 보드가
// 가로로 돌고, 반(90°) 넘게 끌고 놓으면 끝까지 뒤집혀 뒷면 아이디어판이 나온다. 보이지 않는 자리라
// 콕 누르기로는 뒤집지 않고(잘못 눌러 뒤집히지 않게), 키보드 Enter·Space 로는 뒤집는다.
// 뒷면에서 다시 끌면 같은 쪽으로 계속 돌아 앞면이 된다. 뒤집은 상태는 내 화면에만.
// 움직임 줄이기면 끄는 동안 돌리지 않고 놓을 때 반 넘게 끌었으면 바로 바뀐다.

import { byId } from "./api.js";

const HALF_TURN = 180;
const TAP_SLOP_PX = 6;  // 이보다 덜 움직이고 놓으면 끌기가 아니라 누르기 (아무 일도 안 함)
const KEYBOARD_CLICK = 0;  // 키보드로 누른 click 은 event.detail 이 0
const TURN_MS = 300;    // CSS transition 과 같은 길이

export function initBoardFlip({ onShow, onHide, reducedMotion }) {
  const card = byId("wb-card");
  const front = byId("whiteboard");
  const back = byId("idea-board");
  const handle = byId("wb-flip");
  let showingBack = false;
  let grab = null;  // { startX, width, moved }
  let settleTimer = null;
  let pendingBack = null;  // 돌아가는 중이면 끝나서 될 면 (true 뒷면, false 앞면)

  const setDegrees = (degrees) => card.style.setProperty("--flip-deg", String(degrees));
  const base = () => (showingBack ? HALF_TURN : 0);

  function settle(toBack) {
    clearTimeout(settleTimer);
    pendingBack = null;
    showingBack = toBack;
    card.classList.remove("turning", "animating");
    card.classList.toggle("show-back", toBack);
    setDegrees(toBack ? HALF_TURN : 0);
    front.inert = toBack;
    back.inert = !toBack;
    handle.setAttribute("aria-pressed", String(toBack));
    if (toBack) onShow();
    else onHide();
  }

  // 지금 각도(from)에서 끝(to)까지 돌린 뒤 자리를 굳힌다. 360° 는 앞면(0°)과 같다
  function turnTo(from, to) {
    clearTimeout(settleTimer);
    const toBack = to % (HALF_TURN * 2) === HALF_TURN;
    if (reducedMotion.matches || from === to) {
      settle(toBack);
      return;
    }
    card.classList.add("turning");
    setDegrees(from);
    void card.offsetWidth;  // 시작 각도를 먼저 그려야 transition 이 이어진다
    card.classList.add("animating");
    setDegrees(to);
    pendingBack = toBack;
    settleTimer = setTimeout(() => settle(toBack), TURN_MS);
  }

  const flip = () => turnTo(base(), base() + HALF_TURN);

  function progressOf(event) {
    const pulled = grab.startX - event.clientX;  // 왼쪽으로 끈 거리
    return Math.min(1, Math.max(0, pulled / grab.width));
  }

  handle.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    handle.setPointerCapture(event.pointerId);
    grab = { startX: event.clientX, width: Math.max(1, front.getBoundingClientRect().width), moved: false };
  });
  handle.addEventListener("pointermove", (event) => {
    if (!grab) return;
    if (!grab.moved && Math.abs(event.clientX - grab.startX) < TAP_SLOP_PX) return;
    // 돌아가는 중에 끌기 시작하면 그 뒤집기를 먼저 끝내고 새 면에서 시작한다
    // (콕 누르기만 하면 돌던 것은 그대로 끝난다)
    if (!grab.moved && pendingBack !== null) settle(pendingBack);
    grab.moved = true;
    if (reducedMotion.matches) return;
    card.classList.remove("animating");
    card.classList.add("turning");
    setDegrees(base() + progressOf(event) * HALF_TURN);
  });
  handle.addEventListener("pointerup", (event) => {
    if (!grab) return;
    const { moved } = grab;
    const progress = progressOf(event);
    grab = null;
    if (!moved) return;  // 콕 누르기는 뒤집지 않는다
    const from = base() + (reducedMotion.matches ? 0 : progress * HALF_TURN);
    turnTo(from, progress > 0.5 ? base() + HALF_TURN : base());
  });
  handle.addEventListener("pointercancel", () => {
    if (!grab) return;
    const { moved } = grab;
    grab = null;
    if (moved) turnTo(base(), base());
  });
  handle.addEventListener("click", (event) => {
    if (event.detail === KEYBOARD_CLICK) flip();  // 마우스·손가락 click 은 끌기가 맡는다
  });

  return { isBack: () => showingBack };
}
