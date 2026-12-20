// 아이디어판 (9차 F99): 화이트보드 뒷면. 교실마다 하나, 참여자 누구나 펜·지우개·글 상자로 쓰고
// 다른 사람 것도 보드 폴링(3초)이 버전 바뀜을 알리면 다시 받아 그린다.
// 판 좌표는 1600×900(16:9) 하나로 저장하고 화면에서는 판 너비에 맞춰 줄인다(서버 ideas.py 와 같은 값).
// 선은 도트 느낌으로 각지게(끝 네모, 부드럽게 하지 않음), 글 상자는 DOM 이라 도트 글꼴과 고치기가 쉽다.

import { api, askConfirm, byId, el, toast } from "./api.js";

const BOARD_W = 1600;
const BOARD_H = 900;
const PEN_COLORS = ["ink", "red", "blue", "green", "orange", "purple"];
const PEN_SIZES = [4, 10];
const MAX_POINTS = 500;       // 선 하나의 점 수 (넘으면 나눠 보낸다)
const MIN_STEP = 4;           // 이만큼(판 좌표) 움직여야 점을 더한다
const ERASER_RADIUS = 14;     // 지우개 반지름 (판 좌표)
const TEXT_X_LIMIT = BOARD_W - 1;
const TEXT_Y_LIMIT = BOARD_H - 1;
const DOUBLE_TAP_MS = 350;
const COLOR_NAMES = { ink: "검정", red: "빨강", blue: "파랑", green: "초록", orange: "주황", purple: "보라" };

export function initIdeaBoard({ projectId }) {
  const paper = byId("idea-paper");
  const canvas = byId("idea-canvas");
  const texts = byId("idea-texts");
  const tools = byId("idea-tools");
  const state = {
    items: [], tool: "pen", color: PEN_COLORS[0], size: PEN_SIZES[0],
    canWrite: false, visible: false, pending: false, mine: [],
  };
  let stroke = null;    // 그리는 중인 선 {points}
  let erasing = null;   // 지우는 중 {ids: Set}
  let moving = null;    // 끌어 옮기는 글 상자 {item, node, startX, startY, grabX, grabY}
  let lastTap = { id: null, at: 0 };
  let closeInput = null;  // 열린 글 입력 칸을 닫는 함수 (새 칸을 열기 전에 먼저 저장한다)
  let activePointer = null;  // 지금 손짓 중인 포인터 (두 번째 손가락·뗀 뒤 움직임은 무시)
  let inFlight = 0;          // 서버에 보내는 중인 요청 수 (그동안 폴링 새로 받기를 미룬다)
  const outgoing = [];       // 펜을 뗐지만 아직 저장 응답이 안 온 선 (사라져 보이지 않게 그린다)

  // --- 좌표 -------------------------------------------------------------------------------------
  const scale = () => paper.clientWidth / BOARD_W;

  function boardPoint(event) {
    const box = paper.getBoundingClientRect();
    const x = Math.round(((event.clientX - box.left) / box.width) * BOARD_W);
    const y = Math.round(((event.clientY - box.top) / box.height) * BOARD_H);
    return [Math.min(BOARD_W, Math.max(0, x)), Math.min(BOARD_H, Math.max(0, y))];
  }

  // --- 그리기 -----------------------------------------------------------------------------------
  const penColor = (name) => getComputedStyle(paper).getPropertyValue(`--idea-${name}`).trim();

  function fitCanvas() {
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(paper.clientWidth * ratio);
    canvas.height = Math.round(paper.clientHeight * ratio);
    const context = canvas.getContext("2d");
    context.setTransform(ratio * scale(), 0, 0, ratio * scale(), 0, 0);
    context.imageSmoothingEnabled = false;
    context.lineCap = "square";
    context.lineJoin = "miter";
    return context;
  }

  function drawLine(context, { points, color, size }) {
    const [firstX, firstY] = points[0];
    if (points.every(([x, y]) => x === firstX && y === firstY)) {
      // 길이 0 인 선은 canvas 가 끝 모양도 그리지 않으므로 콕 찍은 점은 네모로 칠한다
      context.fillStyle = penColor(color);
      context.fillRect(firstX - size / 2, firstY - size / 2, size, size);
      return;
    }
    context.strokeStyle = penColor(color);
    context.lineWidth = size;
    context.beginPath();
    points.forEach(([x, y], index) => (index ? context.lineTo(x, y) : context.moveTo(x, y)));
    context.stroke();
  }

  function textNode(item) {
    const node = el("div", { class: `idea-text pen-${item.color}`, text: item.text, dataset: { ideaId: item.id } });
    node.style.setProperty("--x", String(item.x / BOARD_W));
    node.style.setProperty("--y", String(item.y / BOARD_H));
    if (erasing?.ids.has(item.id)) node.classList.add("erasing");
    return node;
  }

  function render() {
    if (!paper.clientWidth) return;
    const context = fitCanvas();
    context.clearRect(0, 0, BOARD_W, BOARD_H);
    state.items.filter((item) => item.kind === "stroke" && !erasing?.ids.has(item.id))
      .forEach((item) => drawLine(context, item));
    outgoing.forEach((line) => drawLine(context, line));
    if (stroke) drawLine(context, { points: stroke.points, color: state.color, size: state.size });
    texts.replaceChildren(...state.items.filter((item) => item.kind === "text").map(textNode));
  }

  // --- 불러오기 ---------------------------------------------------------------------------------
  const busy = () => Boolean(stroke || erasing || moving || inFlight || paper.querySelector(".idea-input"));

  async function sending(task) {
    inFlight += 1;
    try {
      return await task();
    } finally {
      inFlight -= 1;
    }
  }

  async function load() {
    if (busy()) {
      state.pending = true;  // 쓰는 중에는 놓은 뒤에 다시 받는다
      return;
    }
    state.pending = false;
    const data = await api(`/api/projects/${projectId}/ideas`);
    state.items = data.items;
    state.canWrite = data.can_write;
    tools.hidden = !data.can_write;
    byId("idea-readonly").hidden = data.can_write;
    byId("idea-clear").hidden = !data.can_clear;
    render();
  }

  function afterGesture() {
    if (state.pending) load().catch((error) => toast(error.message));
  }

  const remember = (item) => {
    // 폴링이 먼저 받아 와 이미 있으면 다시 넣지 않는다
    if (!state.items.some((entry) => entry.id === item.id)) state.items.push(item);
    state.mine.push(item.id);  // 되돌리기는 이 화면에서 내가 쓴 것만
  };

  // --- 펜 ---------------------------------------------------------------------------------------
  async function sendStroke({ points, color, size }) {
    // 점이 많으면 이어지게 끝 점을 겹쳐 나눠 보낸다
    for (let start = 0; start < points.length - 1; start += MAX_POINTS - 1) {
      const part = points.slice(start, start + MAX_POINTS);
      const { item } = await api(`/api/projects/${projectId}/ideas`, { method: "POST",
        body: { kind: "stroke", points: part, color, size } });
      remember(item);
    }
  }

  function penDown(event) {
    stroke = { points: [boardPoint(event)] };
    render();
  }

  function penMove(event) {
    const point = boardPoint(event);
    const [lastX, lastY] = stroke.points[stroke.points.length - 1];
    if (Math.hypot(point[0] - lastX, point[1] - lastY) < MIN_STEP) return;
    stroke.points.push(point);
    render();
  }

  async function penUp() {
    // 응답을 기다리기 전에 그리는 중인 선을 비워, 그사이 시작한 다음 선과 섞이지 않게 한다
    const line = { points: stroke.points, color: state.color, size: state.size };
    stroke = null;
    if (line.points.length === 1) line.points.push([...line.points[0]]);  // 콕 찍으면 점 하나
    outgoing.push(line);
    try {
      await sending(() => sendStroke(line));
    } catch (error) {
      toast(error.message || "그리지 못했어요.");
    }
    outgoing.splice(outgoing.indexOf(line), 1);
    render();
    afterGesture();
  }

  // --- 지우개 -----------------------------------------------------------------------------------
  function hits(point) {
    const found = state.items.filter((item) => item.kind === "stroke" && item.points.some(([x, y]) =>
      Math.hypot(x - point[0], y - point[1]) <= ERASER_RADIUS + item.size / 2));
    const under = document.elementFromPoint(...clientOf(point))?.closest(".idea-text");
    const text = under && state.items.find((item) => item.id === Number(under.dataset.ideaId));
    return text ? [...found, text] : found;
  }

  function clientOf([x, y]) {
    const box = paper.getBoundingClientRect();
    return [box.left + (x / BOARD_W) * box.width, box.top + (y / BOARD_H) * box.height];
  }

  function eraseMove(event) {
    const before = erasing.ids.size;
    hits(boardPoint(event)).forEach((item) => erasing.ids.add(item.id));
    if (erasing.ids.size !== before) render();
  }

  async function eraseIds(ids) {
    if (!ids.length) return;
    await api(`/api/projects/${projectId}/ideas/erase`, { method: "POST", body: { ids } });
    state.items = state.items.filter((item) => !ids.includes(item.id));
  }

  async function eraseUp() {
    const ids = [...erasing.ids];
    erasing = null;
    state.items = state.items.filter((item) => !ids.includes(item.id));  // 먼저 지워 보이고
    render();
    try {
      await sending(() => eraseIds(ids));
    } catch (error) {
      toast(error.message || "지우지 못했어요.");
      state.pending = true;  // 서버에 남은 것을 다시 받아 보인다
    }
    afterGesture();
  }

  // --- 글 상자 ----------------------------------------------------------------------------------
  function openInput([x, y], item = null) {
    closeInput?.(true);
    const color = item?.color || state.color;
    const input = el("textarea", { class: `idea-input pen-${color}`, maxlength: "100", rows: "2",
      "aria-label": item ? "글 고치기" : "아이디어판에 글 쓰기" });
    input.value = item?.text || "";
    input.style.setProperty("--x", String(Math.min(x, TEXT_X_LIMIT) / BOARD_W));
    input.style.setProperty("--y", String(Math.min(y, TEXT_Y_LIMIT) / BOARD_H));
    let done = false;
    const finish = async (save) => {
      if (done) return;
      done = true;
      closeInput = null;
      const text = input.value.trim();
      input.remove();
      if (save && text) await sending(() => saveText(text, [x, y], item, color));
      afterGesture();
    };
    input.addEventListener("keydown", (event) => {
      if (event.isComposing) return;  // 한글 조합 중 Enter 는 글자 확정
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        finish(true);
      } else if (event.key === "Escape") {
        finish(false);
      }
    });
    input.addEventListener("blur", () => finish(true));
    closeInput = finish;
    paper.append(input);
    input.focus();
  }

  async function saveText(text, [x, y], item, color) {
    try {
      if (item) {
        const { item: saved } = await api(`/api/ideas/${item.id}`, { method: "PATCH", body: { text } });
        Object.assign(item, saved);
      } else {
        const { item: saved } = await api(`/api/projects/${projectId}/ideas`, { method: "POST",
          body: { kind: "text", text, x: Math.min(x, TEXT_X_LIMIT), y: Math.min(y, TEXT_Y_LIMIT), color } });
        remember(saved);
      }
    } catch (error) {
      toast(error.message || "글을 붙이지 못했어요.");
    }
    render();
  }

  function textDown(event) {
    const node = event.target.closest(".idea-text");
    if (!node) {
      openInput(boardPoint(event));
      return;
    }
    const item = state.items.find((entry) => entry.id === Number(node.dataset.ideaId));
    if (!item) return;
    const now = performance.now();
    if (lastTap.id === item.id && now - lastTap.at < DOUBLE_TAP_MS) {
      lastTap = { id: null, at: 0 };
      openInput([item.x, item.y], item);  // 두 번 누르면 고치기
      return;
    }
    lastTap = { id: item.id, at: now };
    const [x, y] = boardPoint(event);
    moving = { item, node, grabX: x - item.x, grabY: y - item.y, moved: false };
  }

  function textMove(event) {
    const [x, y] = boardPoint(event);
    moving.moved = true;
    moving.item.x = Math.min(TEXT_X_LIMIT, Math.max(0, x - moving.grabX));
    moving.item.y = Math.min(TEXT_Y_LIMIT, Math.max(0, y - moving.grabY));
    moving.node.style.setProperty("--x", String(moving.item.x / BOARD_W));
    moving.node.style.setProperty("--y", String(moving.item.y / BOARD_H));
  }

  async function textUp() {
    const { item, moved } = moving;
    moving = null;
    if (moved) {
      try {
        await sending(() => api(`/api/ideas/${item.id}`, { method: "PATCH", body: { x: item.x, y: item.y } }));
      } catch (error) {
        toast(error.message || "옮기지 못했어요.");
      }
    }
    afterGesture();
  }

  // --- 손짓 연결 --------------------------------------------------------------------------------
  const GESTURES = {
    pen: { down: penDown, move: penMove, up: penUp, active: () => stroke },
    eraser: { down: (event) => { erasing = { ids: new Set() }; eraseMove(event); }, move: eraseMove, up: eraseUp,
      active: () => erasing },
    text: { down: textDown, move: textMove, up: textUp, active: () => moving },
  };

  paper.addEventListener("pointerdown", (event) => {
    if (!state.canWrite || event.button !== 0 || event.target.closest(".idea-input")) return;
    if (activePointer !== null) return;  // 두 번째 손가락은 무시
    event.preventDefault();
    activePointer = event.pointerId;
    paper.setPointerCapture(event.pointerId);
    GESTURES[state.tool].down(event);
  });
  paper.addEventListener("pointermove", (event) => {
    const gesture = GESTURES[state.tool];
    if (event.pointerId === activePointer && gesture.active()) gesture.move(event);
  });
  const release = (event) => {
    if (event.pointerId !== activePointer) return;
    activePointer = null;
    const gesture = GESTURES[state.tool];
    if (gesture.active()) gesture.up();
  };
  paper.addEventListener("pointerup", release);
  paper.addEventListener("pointercancel", release);

  // --- 도구 띠 ----------------------------------------------------------------------------------
  function pressOnly(selector, chosen) {
    tools.querySelectorAll(selector).forEach((button) => button.setAttribute("aria-pressed", String(button === chosen)));
  }

  function chooseTool(button) {
    state.tool = button.dataset.tool;
    pressOnly("[data-tool]", button);
    paper.className = `idea-paper tool-${state.tool}`;
  }

  function buildPalette() {
    byId("idea-colors").replaceChildren(...PEN_COLORS.map((color, index) => {
      const swatch = el("span");
      swatch.style.setProperty("--swatch", `var(--idea-${color})`);
      return el("button", { class: "idea-swatch", type: "button", "aria-pressed": String(index === 0),
        "aria-label": `${COLOR_NAMES[color]} 펜`, title: COLOR_NAMES[color], dataset: { color } }, swatch);
    }));
    byId("idea-sizes").replaceChildren(...PEN_SIZES.map((size, index) => el("button", {
      class: `idea-size size-${size}`, type: "button", "aria-pressed": String(index === 0),
      "aria-label": index ? "굵게" : "가늘게", title: index ? "굵게" : "가늘게", dataset: { size: String(size) } },
    el("span"))));
  }

  async function undo() {
    const existing = new Set(state.items.map((item) => item.id));
    while (state.mine.length && !existing.has(state.mine[state.mine.length - 1])) state.mine.pop();
    const last = state.mine.pop();
    if (last === undefined) {
      toast("되돌릴 것이 없어요.");
      return;
    }
    try {
      await eraseIds([last]);
    } catch (error) {
      toast(error.message || "되돌리지 못했어요.");
    }
    render();
  }

  async function clearAll() {
    const yes = await askConfirm({ title: "모두 지우기", message: "아이디어판의 그림과 글을 모두 지울까요?",
      hint: "모든 참여자 화면에서 지워져요.", ok: "모두 지우기", danger: true });
    if (!yes) return;
    try {
      await api(`/api/projects/${projectId}/ideas/clear`, { method: "POST", body: {} });
      state.items = [];
      state.mine = [];
      render();
    } catch (error) {
      toast(error.message || "지우지 못했어요.");
    }
  }

  tools.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.tool) chooseTool(button);
    else if (button.dataset.color) {
      state.color = button.dataset.color;
      pressOnly(".idea-swatch", button);
    } else if (button.dataset.size) {
      state.size = Number(button.dataset.size);
      pressOnly(".idea-size", button);
    } else if (button.id === "idea-undo") undo();
    else if (button.id === "idea-clear") clearAll();
  });

  buildPalette();
  new ResizeObserver(() => state.visible && render()).observe(paper);

  return {
    show() {
      state.visible = true;
      load().catch((error) => toast(error.message));
    },
    hide() {
      state.visible = false;
    },
    // 보드 폴링이 버전이 바뀐 것을 알릴 때 (보이는 동안만 다시 받는다)
    changed() {
      if (state.visible) load().catch(() => {});
    },
  };
}
