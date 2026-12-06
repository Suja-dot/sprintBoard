// 포스트잇 끌어 옮기기 (Pointer Events: 마우스·터치 같은 코드).
// 터치는 길게 눌러야(LONG_PRESS_MS) 끌기가 시작돼 화면 스크롤과 겹치지 않는다.

const MOVE_THRESHOLD_PX = 6;
const LONG_PRESS_MS = 280;
const POSITION_GAP = 1;

// 놓은 자리의 앞뒤 포스트잇 position 사이 값. 끝이면 한 칸 더한다(서버에서 정렬용).
export function positionBetween(before, after) {
  if (before === null && after === null) return null;
  if (before === null) return after - POSITION_GAP;
  if (after === null) return before + POSITION_GAP;
  return (before + after) / 2;
}

function dropTargetAt(x, y) {
  const hit = document.elementFromPoint(x, y);
  return hit ? hit.closest("[data-drop]") : null;
}

// 줄 안의 포스트잇은 왼쪽→오른쪽, 위→아래 차례로 놓인다. 놓은 점보다 뒤에 오는 첫 포스트잇 앞에 끼운다
// (그 포스트잇의 줄보다 위에 놓았거나, 같은 줄에서 그 가운데보다 왼쪽에 놓았을 때)
function neighborPositions(laneNode, x, y, draggedId, positionOf) {
  const notes = [...laneNode.querySelectorAll(".note")]
    .filter((node) => Number(node.dataset.taskId) !== draggedId);
  let before = null;
  for (const node of notes) {
    const box = node.getBoundingClientRect();
    const position = positionOf(Number(node.dataset.taskId));
    if (y < box.top || (y <= box.bottom && x < box.left + box.width / 2)) return [before, position];
    before = position;
  }
  return [before, null];
}

export function enableDrag(root, { canDrag, onDrop, positionOf }) {
  let state = null;

  function clearHover() {
    root.ownerDocument.querySelectorAll(".drop-hover").forEach((node) => node.classList.remove("drop-hover"));
  }

  function begin() {
    state.active = true;
    state.ghost = state.note.cloneNode(true);
    state.ghost.classList.add("note-ghost");
    state.ghost.removeAttribute("tabindex");
    root.ownerDocument.body.append(state.ghost);
    state.note.classList.add("dragging");
    moveGhost(state.lastX, state.lastY);
  }

  function moveGhost(x, y) {
    state.ghost.style.left = `${x - state.ghost.offsetWidth / 2}px`;
    state.ghost.style.top = `${y - 20}px`;
    clearHover();
    const target = dropTargetAt(x, y);
    if (target) target.classList.add("drop-hover");
  }

  function finish(event) {
    const current = state;
    state = null;
    clearTimeout(current.timer);
    if (!current.active) return;
    current.ghost.remove();
    current.note.classList.remove("dragging");
    clearHover();
    // 끌기가 끝난 직후의 click 은 상세 열기로 보지 않는다.
    current.note.dataset.justDragged = "1";
    setTimeout(() => delete current.note.dataset.justDragged, 0);
    const target = event ? dropTargetAt(event.clientX, event.clientY) : null;
    if (!target) return;
    const [before, after] = target.dataset.drop === "trash" ? [null, null]
      : neighborPositions(target, event.clientX, event.clientY, current.taskId, positionOf);
    onDrop(current.taskId, { ...target.dataset, position: positionBetween(before, after) });
  }

  root.addEventListener("pointerdown", (event) => {
    const note = event.target.closest(".note");
    if (!note || event.button !== 0 || !canDrag(Number(note.dataset.taskId))) return;
    state = { note, taskId: Number(note.dataset.taskId), startX: event.clientX, startY: event.clientY,
      lastX: event.clientX, lastY: event.clientY, active: false, touch: event.pointerType === "touch" };
    if (state.touch) state.timer = setTimeout(() => state && begin(), LONG_PRESS_MS);
  });

  root.ownerDocument.addEventListener("pointermove", (event) => {
    if (!state) return;
    state.lastX = event.clientX;
    state.lastY = event.clientY;
    const moved = Math.hypot(event.clientX - state.startX, event.clientY - state.startY);
    if (!state.active) {
      if (state.touch && moved > MOVE_THRESHOLD_PX) finish(null); // 스크롤하려는 손짓
      else if (!state.touch && moved > MOVE_THRESHOLD_PX) begin();
      return;
    }
    moveGhost(event.clientX, event.clientY);
  });

  // 터치로 끄는 중에는 화면이 같이 스크롤되지 않게 막는다.
  root.ownerDocument.addEventListener("touchmove", (event) => {
    if (state?.active) event.preventDefault();
  }, { passive: false });

  root.ownerDocument.addEventListener("pointerup", (event) => state && finish(event));
  root.ownerDocument.addEventListener("pointercancel", () => state && finish(null));

  return { isDragging: () => Boolean(state?.active) };
}
