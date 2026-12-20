// 메모판 (F19): 메모는 메모판 위 자리(x·y, 0~1)에 붙은 작은 포스트잇이고, 누르면 크게 본다.
// 메모판 아래 받침대의 포스트잇 뭉치를 메모판 위 원하는 자리로 끌어다 놓으면 그 자리에 쓴다
// (그냥 누르면 빈자리). 쓰는 동안은 서버에 알려 내 캐릭터가 메모판 앞에서 쓰는 모습으로 보인다.
// 메모는 언제나 익명이다. 붙일 때 정한 4자리 비밀번호로 떼고, 담당자·관리자는 비밀번호 없이 뗀다.
// 붙은 메모는 누구나 끌어서 메모판 위 다른 자리로 옮길 수 있다 (터치는 길게 누른 뒤 끌기). 그냥 누르면 크게 본다.
// 메모 위에서는 브라우저가 화면 스크롤로 손짓을 가져가지 않게(touch-action: none) 해 터치 끌기가 끊기지 않는다.

import { api, askConfirm, byId, el, formatTime, showError, toast } from "./api.js";
import { remPx } from "./walk.js";
import { writingSignal } from "./writing.js";

const $ = byId;
const MEMO_COLORS = ["yellow", "pink", "mint", "sky", "lavender"];
const DRAG_START_PX = 6;
const LONG_PRESS_MS = 280;   // 터치로 메모를 옮길 때는 길게 눌러야 끌기가 시작된다 (스크롤과 겹치지 않게)
const PIN_RE = /^\d{4}$/;
const TILTS = [-3, 2, -1, 3, -2, 1];
const SLOT_ROOM = 1.15;  // 칸 하나 = 포스트잇 크기의 1.15배 (조금 띄워 붙인다)
const clamp01 = (value) => Math.min(1, Math.max(0, value));

// 자리를 모르는(예전) 메모와 '그냥 누르기'로 쓰는 메모가 들어갈 칸. 지금 메모판 크기에 맞춰 가로·세로로 나눈다.
function slots() {
  const list = $("memo-list");
  const rootFont = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const memoSize = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--memo-size")) * rootFont;
  const fit = (length) => Math.max(1, Math.floor(length / (memoSize * SLOT_ROOM)));
  const cols = list.clientWidth ? fit(list.clientWidth) : 2;
  const rows = list.clientHeight ? fit(list.clientHeight) : 5;
  const spread = (index, count) => (count > 1 ? index / (count - 1) : 0.5);
  return Array.from({ length: cols * rows }, (_, index) => ({
    x: spread(index % cols, cols),
    y: spread(Math.floor(index / cols), rows),
  }));
}

// 서버가 준 쌓인 순서(아래 → 위)대로 놓는다: 옮기거나 새로 붙인 메모가 맨 위 (9차 F97, 모두에게 같은 순서).
// 자리를 모르는 메모는 붙은 차례(모든 메모 중 몇째로 붙었나)의 칸에 놓아, 하나를 옮겨도 나머지는 제 칸에 있다
function placeMemos(memos) {
  const grid = slots();
  const byAge = memos.map((memo) => memo.id).sort((a, b) => a - b);
  return memos.map((memo) => {
    if (memo.x !== null && memo.y !== null) return { memo, place: { x: memo.x, y: memo.y } };
    return { memo, place: grid[byAge.indexOf(memo.id) % grid.length] };
  });
}

// 이미 붙은 메모들에서 가장 멀리 떨어진 칸
function freeSpot(placed) {
  const grid = slots();
  let best = grid[0];
  let bestGap = -1;
  for (const slot of grid) {
    const gap = Math.min(Infinity, ...placed.map(({ place }) => Math.hypot(place.x - slot.x, place.y - slot.y)));
    if (gap > bestGap) {
      best = slot;
      bestGap = gap;
    }
  }
  return best;
}

function setPlace(node, place) {
  node.style.setProperty("--x", String(place.x));
  node.style.setProperty("--y", String(place.y));
}

// --- 블라인드 끌기 (4차 F46): 손잡이를 누른 채 아래로 당기면 천이 손가락을 따라 내려온다 ----------
const PULL_START_PX = 4;  // 이보다 적게 움직이면 끌기가 아니라 누르기(내리기·올리기)
const SETTLE_AT = 0.5;    // 반 넘게 당기고 놓으면 끝까지 내려간다

// 당긴 거리 dy(px)로 천이 내려온 정도(0~1). 내려와 있던 블라인드는 당기는 동안 천이 그대로다
// (실제 당김 블라인드처럼 손잡이만 따라 내려왔다가 놓으면 올라간다)
export function blindDrop(dy, sheetHeight, wasDown) {
  if (wasDown) return 1;
  if (!(sheetHeight > 0)) return 0;
  return clamp01(dy / sheetHeight);
}

// 놓았을 때 내려간 채로 둘지
export function settleBlind(drop) {
  return drop > SETTLE_AT;
}

// 메모판 블라인드 (F29): 내 화면에서만, 교실마다 이 브라우저에 기억한다. 가린 동안 메모 목록은 누를 수도 읽을 수도
// 없게(inert) 하고, 메모 쓰기 뭉치는 그대로 쓸 수 있다
function initBlind(projectId) {
  const key = `memo-blind:${projectId}`;
  const cord = $("memo-blind-cord");
  const board = $("memo-board");
  const sheet = board.querySelector(".blind-sheet");
  const remembered = () => {
    try {
      return window.localStorage.getItem(key) === "down";
    } catch {
      return false;  // 저장소를 막아 둔 브라우저: 기억만 못 하고 블라인드는 쓸 수 있다
    }
  };
  const remember = (down) => {
    try {
      if (down) window.localStorage.setItem(key, "down");
      else window.localStorage.removeItem(key);
    } catch {
      // 위와 같음: 이번 화면에서만 내려 둔다
    }
  };
  function show(down) {
    board.classList.toggle("blind-down", down);
    cord.setAttribute("aria-pressed", down ? "true" : "false");
    cord.setAttribute("aria-label", down ? "메모판 블라인드 올리기" : "메모판 블라인드 내리기");
    const list = $("memo-list");
    list.inert = down;
    list.setAttribute("aria-hidden", down ? "true" : "false");
  }
  const set = (down) => {
    remember(down);
    show(down);
  };
  let pull = null;  // { id, startY, wasDown, moved, drop }
  let justPulled = false;
  const reset = () => {
    board.classList.remove("blind-pulling");
    sheet.style.removeProperty("--drop");
    cord.style.removeProperty("--pull");
  };
  cord.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    pull = { id: event.pointerId, startY: event.clientY, wasDown: board.classList.contains("blind-down"),
      moved: false, drop: 0 };
    cord.setPointerCapture(event.pointerId);
  });
  cord.addEventListener("pointermove", (event) => {
    if (!pull || event.pointerId !== pull.id) return;
    const dy = Math.max(0, event.clientY - pull.startY);
    if (!pull.moved && dy <= PULL_START_PX) return;
    pull.moved = true;
    pull.drop = blindDrop(dy, board.clientHeight, pull.wasDown);
    board.classList.add("blind-pulling");
    sheet.style.setProperty("--drop", String(pull.drop));
    cord.style.setProperty("--pull", `${Math.min(dy, board.clientHeight) / remPx()}rem`);
  });
  const release = (event) => {
    if (!pull || event.pointerId !== pull.id) return;
    const { moved, wasDown, drop } = pull;
    pull = null;
    if (!moved) return;  // 누르기는 click 이 맡는다
    justPulled = true;  // 바로 뒤따르는 click 하나만 건너뛴다
    setTimeout(() => {
      justPulled = false;
    }, 0);
    reset();
    set(wasDown ? false : settleBlind(drop));
  };
  cord.addEventListener("pointerup", release);
  cord.addEventListener("pointercancel", (event) => {
    if (pull && event.pointerId === pull.id) {
      pull = null;
      reset();
    }
  });
  cord.addEventListener("click", () => {
    if (justPulled) {  // 끌고 놓은 뒤 따라오는 click 은 이미 처리했다
      justPulled = false;
      return;
    }
    set(!board.classList.contains("blind-down"));
  });
  show(remembered());
}

function memoNode({ memo, place }) {
  const node = el("li", { class: `memo c-${memo.color}` },
    el("button", { class: "memo-open", type: "button", "aria-label": `메모 크게 보기: ${memo.text}`,
      title: "누르면 크게 보고, 끌면 다른 자리로 옮겨요", dataset: { memoId: memo.id } },
    el("span", { class: "memo-text", text: memo.text })));
  setPlace(node, place);
  node.style.setProperty("--tilt", `${TILTS[memo.id % TILTS.length]}deg`);
  return node;
}

export function initMemoBoard({ projectId, getData, reload }) {
  let placed = [];
  let draft = null;        // 쓰는 중인 메모의 자리 { x, y }
  let draftColor = MEMO_COLORS[0];
  let viewing = null;      // 크게 보는 중인 메모
  let moving = null;       // 끌어 옮기는 중인 메모 { node, id, ... }
  let held = null;         // 옮기는 동안 들어온 새 보드 (놓은 뒤에 그린다)
  const writing = writingSignal(projectId, "memo", reload);  // 쓰는 동안 메모판 앞에서 쓰는 모습

  function render(data) {
    // 누르고 있는 동안(끌기 시작 전 포함) 다시 그리면 손에 든 메모가 새 노드로 바뀌어 화면의 메모가 따라오지
    // 않는다(2026-12-10 옮기기 버그). 놓을 때까지 미룬다
    if (moving) {
      held = data;
      return;
    }
    placed = placeMemos(data.memos);
    const items = placed.map(memoNode);
    if (draft) {
      const pin = el("li", { class: `memo memo-draft c-${draftColor}`, "aria-hidden": "true" });
      setPlace(pin, draft);
      items.push(pin);
    }
    $("memo-list").replaceChildren(...items);
  }

  // --- 쓰기 창 ------------------------------------------------------------------------------
  function colorSwatches() {
    return MEMO_COLORS.map((color, index) => {
      const swatch = el("span");
      swatch.style.setProperty("background", `var(--memo-${color})`);
      return el("label", {}, el("input", { type: "radio", name: "memo-color", value: color,
        checked: index === 0, "aria-label": color }), swatch);
    });
  }

  function openWriter(place) {
    if (!getData()) return;
    draft = place;
    draftColor = MEMO_COLORS[0];
    $("memo-text").value = "";
    $("memo-pin").value = "";
    $("memo-error").textContent = "";
    $("memo-colors").replaceChildren(...colorSwatches());
    render(getData());
    $("memo-dialog").showModal();
    writing.start();
  }

  async function submitMemo(event) {
    event.preventDefault();
    const color = document.querySelector("input[name=memo-color]:checked")?.value;
    const pin = $("memo-pin").value.trim();
    if (!PIN_RE.test(pin)) {
      $("memo-error").textContent = "비밀번호는 숫자 4자리로 정해 주세요.";
      $("memo-pin").focus();
      return;
    }
    try {
      await api(`/api/projects/${projectId}/memos`, { method: "POST", body: {
        text: $("memo-text").value, pin, color, x: draft?.x ?? null, y: draft?.y ?? null } });
      draft = null;
      $("memo-dialog").close();
    } catch (error) {
      showError($("memo-error"), error);
    }
  }

  async function onWriterClosed() {
    draft = null;
    render(getData());
    await writing.stop();
    await reload();
  }

  // --- 크게 보기·떼기 -----------------------------------------------------------------------
  // 담당자·관리자는 바로 떼고, 다른 사람은 비밀번호 칸이 보인다. 비밀번호가 없거나 잠긴 메모는 떼기 단추가 없다
  function openMemo(memoId) {
    viewing = getData().memos.find((memo) => memo.id === memoId);
    if (!viewing) return;
    const view = $("memo-view");
    view.className = `memo-view c-${viewing.color}`;
    view.replaceChildren(
      el("p", { class: "memo-view-text", text: viewing.text }),
      el("p", { class: "memo-sign", text: formatTime(viewing.created_at) }));
    $("memo-remove").hidden = !(viewing.removable || viewing.pin);
    $("memo-unpin").hidden = viewing.removable || !viewing.pin;
    $("memo-remove-pin").value = "";
    $("memo-view-error").textContent = "";
    $("memo-view-dialog").showModal();
  }

  async function removeRequest() {
    if (viewing.removable) {
      const yes = await askConfirm({ title: "메모 떼기", message: "이 메모를 뗄까요?", ok: "떼기", danger: true });
      return yes ? { method: "DELETE" } : null;
    }
    const pin = $("memo-remove-pin").value.trim();
    if (!PIN_RE.test(pin)) {
      $("memo-view-error").textContent = "붙일 때 정한 비밀번호 4자리를 적어 주세요.";
      $("memo-remove-pin").focus();
      return null;
    }
    return { method: "DELETE", body: { pin } };
  }

  async function removeViewed() {
    const request = viewing && (await removeRequest());
    if (!request) return;
    try {
      await api(`/api/memos/${viewing.id}`, request);
      $("memo-view-dialog").close();
      toast("메모를 뗐어요.");
      await reload();
    } catch (error) {
      showError($("memo-view-error"), error);
    }
  }

  // --- 포스트잇 뭉치 끌어다 놓기 ------------------------------------------------------------
  // 메모판 안에 놓으면 포스트잇 왼쪽 위가 메모판 안에 들어가도록 0~1 자리로 바꾼다
  function spotAt(clientX, clientY, ghost) {
    const board = $("memo-board").getBoundingClientRect();
    if (clientX < board.left || clientX > board.right || clientY < board.top || clientY > board.bottom) return null;
    const area = $("memo-list").getBoundingClientRect();
    const width = ghost.offsetWidth;
    const height = ghost.offsetHeight;
    return {
      x: clamp01((clientX - width / 2 - area.left) / Math.max(1, area.width - width)),
      y: clamp01((clientY - height / 2 - area.top) / Math.max(1, area.height - height)),
    };
  }

  function wirePad() {
    const pad = $("new-memo");
    let drag = null;
    let skipClick = false;

    // 그림을 끌면 브라우저가 이미지 끌기를 시작해 우리 끌기를 끊으므로 막는다
    pad.addEventListener("dragstart", (event) => event.preventDefault());
    pad.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      drag = { x: event.clientX, y: event.clientY, ghost: null };
      pad.setPointerCapture(event.pointerId);
    });

    pad.addEventListener("pointermove", (event) => {
      if (!drag) return;
      if (!drag.ghost) {
        if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < DRAG_START_PX) return;
        drag.ghost = el("div", { class: "memo-ghost c-yellow", "aria-hidden": "true" });
        document.body.append(drag.ghost);
        pad.classList.add("lifting");
      }
      drag.ghost.style.left = `${event.clientX - drag.ghost.offsetWidth / 2}px`;
      drag.ghost.style.top = `${event.clientY - drag.ghost.offsetHeight / 2}px`;
      $("memo-board").classList.toggle("drop-hover", Boolean(spotAt(event.clientX, event.clientY, drag.ghost)));
    });

    function end(event, dropped) {
      if (!drag) return;
      const { ghost } = drag;
      drag = null;
      if (!ghost) return;  // 그냥 누르기: 이어서 오는 click 이 맡는다
      skipClick = true;
      setTimeout(() => {
        skipClick = false;
      }, 0);
      const spot = dropped ? spotAt(event.clientX, event.clientY, ghost) : null;
      ghost.remove();
      pad.classList.remove("lifting");
      $("memo-board").classList.remove("drop-hover");
      if (spot) openWriter(spot);
    }

    pad.addEventListener("pointerup", (event) => end(event, true));
    pad.addEventListener("pointercancel", (event) => end(event, false));
    pad.addEventListener("click", () => {
      if (!skipClick) openWriter(freeSpot(placed));
    });
  }

  // --- 붙은 메모 끌어 옮기기 ------------------------------------------------------------------
  // 누른 곳이 메모 안에서 그대로 따라오게(grab) 왼쪽 위 기준 자리를 0~1 로 바꾼다
  function memoSpot({ node, grabX, grabY }, clientX, clientY) {
    const area = $("memo-list").getBoundingClientRect();
    return {
      x: clamp01((clientX - grabX - area.left) / Math.max(1, area.width - node.offsetWidth)),
      y: clamp01((clientY - grabY - area.top) / Math.max(1, area.height - node.offsetHeight)),
    };
  }

  function beginMove() {
    moving.active = true;
    moving.node.classList.add("moving");
  }

  async function dropMemo(memoId, spot) {
    const memo = getData()?.memos.find((item) => item.id === memoId);
    const before = memo ? { x: memo.x, y: memo.y } : null;
    if (memo) Object.assign(memo, spot);  // 서버 답을 기다리는 동안 제자리로 튀지 않게
    try {
      await api(`/api/memos/${memoId}`, { method: "PATCH", body: spot });
    } catch (error) {
      if (memo) Object.assign(memo, before);
      render(getData());
      toast(error.message || "메모를 옮기지 못했어요.");
    }
    await reload();
  }

  function endMove(event) {
    const current = moving;
    moving = null;
    clearTimeout(current.timer);
    if (current.active) {
      current.node.classList.remove("moving");
      // 끌기가 끝난 직후의 click 은 크게 보기로 보지 않는다
      current.node.dataset.justMoved = "1";
      setTimeout(() => delete current.node.dataset.justMoved, 0);
    }
    const latest = held;
    held = null;
    if (event && current.active) {
      const spot = memoSpot(current, event.clientX, event.clientY);
      setPlace(current.node, spot);
      dropMemo(current.id, spot);
    } else if (latest) {
      render(latest);
    }
  }

  function wireMemoMoves() {
    const list = $("memo-list");
    list.addEventListener("pointerdown", (event) => {
      const node = event.target.closest(".memo:not(.memo-draft)");
      const button = node?.querySelector(".memo-open");
      if (!button || event.button !== 0) return;
      const box = node.getBoundingClientRect();
      moving = { node, id: Number(button.dataset.memoId), startX: event.clientX, startY: event.clientY,
        grabX: event.clientX - box.left, grabY: event.clientY - box.top, active: false,
        touch: event.pointerType === "touch" };
      if (moving.touch) moving.timer = setTimeout(() => moving && beginMove(), LONG_PRESS_MS);
    });
    document.addEventListener("pointermove", (event) => {
      if (!moving) return;
      if (!moving.active) {
        const moved = Math.hypot(event.clientX - moving.startX, event.clientY - moving.startY);
        if (moved < DRAG_START_PX) return;
        if (moving.touch) {
          endMove(null);  // 길게 누르기 전에 움직이면 화면을 스크롤하려는 손짓
          return;
        }
        beginMove();
      }
      setPlace(moving.node, memoSpot(moving, event.clientX, event.clientY));
    });
    document.addEventListener("pointerup", (event) => moving && endMove(event));
    document.addEventListener("pointercancel", () => moving && endMove(null));
    // 터치로 옮기는 중에는 화면이 같이 스크롤되지 않게
    document.addEventListener("touchmove", (event) => {
      if (moving?.active) event.preventDefault();
    }, { passive: false });
    // 메모를 누른 채 브라우저 기본 끌기(글자 선택)가 시작되지 않게
    list.addEventListener("dragstart", (event) => event.preventDefault());
  }

  // --- 연결 -----------------------------------------------------------------------------------
  initBlind(projectId);
  wirePad();
  wireMemoMoves();
  $("memo-form").addEventListener("submit", submitMemo);
  $("memo-dialog").addEventListener("close", onWriterClosed);
  $("memo-colors").addEventListener("change", (event) => {
    draftColor = event.target.value;
    render(getData());
  });
  $("memo-list").addEventListener("click", (event) => {
    const button = event.target.closest(".memo-open");
    if (button && !button.closest(".memo").dataset.justMoved) openMemo(Number(button.dataset.memoId));
  });
  $("memo-remove").addEventListener("click", removeViewed);
  $("memo-remove-pin").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      removeViewed();
    }
  });
  return { render };
}
