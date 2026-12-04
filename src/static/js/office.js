// 사무실 화면: 보드 불러오기·그리기, 캐릭터 자리, 3초 폴링, 포스트잇 옮기기·상세·완료·버리기, 메모판.

import { api, ApiError, byId, el, formatTime, initTopbar, showError, toast, wireDialogCloses } from "./api.js";
import { findTask, PRIORITY_LABELS, renderColumns, STATUS_LABELS } from "./board.js";
import { drawCharacter, miniAvatar } from "./character.js";
import { enableDrag } from "./drag.js";
import { initMinutes } from "./minutes.js";

const POLL_MS = 3000;
const MEMO_COLORS = ["yellow", "pink", "mint", "sky", "lavender"];
const ACTION_LABELS = { create: "붙임", edit: "고침", move: "옮김", discard: "버림", restore: "되살림", carry: "이월" };
const DESK_DECOS = ["☕", "🪴", "📚", "🧸", "🍩"];

const projectId = Number(document.body.dataset.projectId);
const $ = byId;
// followLatest: 지난 스프린트를 직접 고르지 않았으면 새 스프린트가 생길 때 따라간다.
const state = { data: null, sprintId: null, version: null, openTaskId: null, pending: null, followLatest: true };

function editable() {
  return Boolean(state.data?.sprint?.editable);
}

function membersById() {
  return new Map((state.data?.members || []).map((member) => [member.id, member]));
}

// --- 불러오기·폴링 ---------------------------------------------------------------------------
async function loadBoard() {
  const query = !state.followLatest && state.sprintId ? `?sprint=${state.sprintId}` : "";
  const data = await api(`/api/projects/${projectId}/board${query}`);
  const previous = state.data;
  // 내가 옮긴 뒤 다시 받기와 폴링이 겹치면 같은 보드를 두 번 받는다. 이미 그린 것이면 그대로 둬서
  // 막 시작한 움직임(F22)을 지우지 않는다. 버전은 방 단위라 스프린트도 함께 본다.
  if (previous && data.version === previous.version && data.sprint?.id === previous.sprint?.id) return;
  const moves = reducedMotion.matches ? [] : pickups(previous, data);
  const positions = moves.length ? snapshotPositions() : null;
  state.data = data;
  state.version = data.version;
  state.sprintId = data.sprint?.id ?? null;
  clearPickups();
  render();
  moves.forEach((item) => playPickup(item, positions));
}

async function poll() {
  if (document.hidden || drag.isDragging()) return;
  try {
    const { version } = await api(`/api/projects/${projectId}/board/version`);
    if (version !== state.version) await loadBoard();
  } catch (error) {
    if (error instanceof ApiError && error.status === 403) window.location.href = "/";
  }
}

async function reloadWithMessage(error) {
  toast(error instanceof ApiError ? error.message : "문제가 생겼어요.");
  await loadBoard();
}

// --- 그리기 -----------------------------------------------------------------------------------
function render() {
  const { data } = state;
  renderHead(data);
  renderBoard(data);
  renderScene(data);
  renderMemos(data);
}

function renderHead(data) {
  const select = $("sprint-select");
  select.replaceChildren(...data.sprints.slice().reverse().map((sprint) => el("option", {
    value: sprint.id, selected: sprint.id === state.sprintId,
    text: `스프린트 ${sprint.number} (${sprint.start_date.slice(5)}~${sprint.end_date.slice(5)})${sprint.editable ? "" : " · 지난"}`,
  })));
  select.hidden = data.sprints.length === 0;
  $("manage-link").hidden = !data.can_manage;
  $("new-task").disabled = !editable();
  $("open-minutes").disabled = !editable();
  renderProgress(data.progress);
}

function renderProgress(progress) {
  const total = progress.total || 1;
  const segment = (key) => el("span", { class: `seg-${key}` });
  const bar = $("progress-bar");
  const parts = ["done", "review", "doing"].map((key) => {
    const node = segment(key);
    node.style.width = `${(progress[key] / total) * 100}%`;
    return node;
  });
  bar.replaceChildren(...parts);
  bar.setAttribute("aria-label", `완료 ${progress.done} / 전체 ${progress.total} (${progress.percent}%)`);
  const dot = (cls) => el("span", { class: `legend-dot ${cls}` });
  $("progress-label").replaceChildren(
    el("strong", { text: `완료 ${progress.done} / 전체 ${progress.total} (${progress.percent}%)` }),
    el("span", {}, dot("seg-review"), `검증중 ${progress.review}`),
    el("span", {}, dot("seg-doing"), `진행중 ${progress.doing}`),
    el("span", { text: `해야할일 ${progress.todo}` }));
}

function renderBoard(data) {
  const empty = $("wb-empty");
  const dday = $("dday");
  $("readonly-badge").hidden = !data.sprint || data.sprint.editable;
  $("trash-count").textContent = String(data.trash_count);
  if (!data.sprint) {
    $("columns").replaceChildren();
    dday.textContent = "";
    empty.hidden = false;
    empty.replaceChildren(el("p", { text: data.can_manage
      ? "아직 스프린트가 없어요. '담당자 관리'에서 첫 스프린트를 만들어 주세요."
      : "담당자가 첫 스프린트를 만들면 화이트보드가 시작돼요." }));
    return;
  }
  empty.hidden = true;
  dday.textContent = data.sprint.dday;
  dday.classList.toggle("past", data.sprint.dday.startsWith("D+"));
  renderColumns($("columns"), data);
}

function nameTag(member) {
  return el("span", { class: "name-tag" }, miniAvatar(member.character, member.name), member.name);
}

// 이름은 평소 숨긴 말풍선(F23): 마우스 올리기·키보드 초점·터치 누르기로 보인다
// 화면 읽기 도구는 캐릭터 SVG 의 라벨(이름·진행 수)을 읽으므로 말풍선은 읽지 않게 숨긴다(이중 읽기 방지)
function nameBubble(member, ...extra) {
  return el("div", { class: "name-bubble", "aria-hidden": "true" }, nameTag(member), ...extra);
}

function personNode(member, pose) {
  const label = pose === "sitting" ? `${member.name}, 할 일 ${member.doing_count}개 진행 중`
    : `${member.name}, 보드를 보는 중`;
  const person = el("div", { class: "person", dataset: { memberId: member.id } },
    drawCharacter(member.character, pose, label));
  if (pose === "standing") {
    person.tabIndex = 0;
    person.append(nameBubble(member));
  }
  return person;
}

// 3초마다 다시 그려도 키보드 초점과 터치로 켠 이름이 사라지지 않게 기억했다가 되살린다
const SCENE_HOLDERS = "#board-front .person, #floor .desk";

function holderSelector(node) {
  const area = node.classList.contains("desk") ? "#floor .desk" : "#board-front .person";
  return `${area}[data-member-id="${node.dataset.memberId}"]`;
}

function sceneState() {
  const focused = document.activeElement?.closest?.(SCENE_HOLDERS);
  return { focused: focused ? holderSelector(focused) : null,
    shown: [...document.querySelectorAll(".show-name")].map(holderSelector) };
}

function restoreScene(saved) {
  saved.shown.forEach((selector) => document.querySelector(selector)?.classList.add("show-name"));
  if (saved.focused) document.querySelector(saved.focused)?.focus({ preventScroll: true });
}

function renderScene(data) {
  const saved = sceneState();
  const idle = data.members.filter((member) => !member.working);
  const busy = data.members.filter((member) => member.working);
  $("board-front").replaceChildren(...idle.map((member) => personNode(member, "standing")));
  const desks = busy.map((member) => el("div", { class: "desk", tabindex: 0, dataset: { memberId: member.id } },
    personNode(member, "sitting"),
    el("div", { class: "desk-top" }, el("span", { class: "desk-deco", "aria-hidden": "true",
      text: DESK_DECOS[member.id % DESK_DECOS.length] })),
    el("div", { class: "desk-legs" }),
    nameBubble(member, el("span", { class: "busy", text: `할 일 ${member.doing_count}개 진행 중` }))));
  $("floor").replaceChildren(printerDesk, ...(desks.length ? desks
    : [el("p", { class: "floor-empty", text: "지금 자리에서 일하는 사람이 없어요." })]));
  printerDesk.querySelector(".printer").disabled = !data.sprint;
  restoreScene(saved);
}

function memoNode(memo) {
  const sign = memo.author ? memo.author.name : "익명의 동료";
  const item = el("li", { class: `memo c-${memo.color}` },
    el("span", { text: memo.text }),
    el("span", { class: "memo-sign", text: `— ${sign}${memo.mine ? " (나)" : ""}` }));
  if (memo.removable) {
    item.append(el("button", { class: "memo-remove", type: "button", "aria-label": "메모 떼기",
      onclick: () => removeMemo(memo) }, el("span", { text: "✕" })));
  }
  return item;
}

function renderMemos(data) {
  const list = $("memo-list");
  list.replaceChildren(...(data.memos.length ? data.memos.map(memoNode)
    : [el("li", { class: "memo-empty", text: "아직 메모가 없어요. 첫 메모를 붙여 보세요!" })]));
}

// --- 일 가져오는 모션 (F22) ------------------------------------------------------------------
const PICKUP_WALK_MS = 1400;
const PICKUP_FLY_MS = 900;
const WALK_STEPS = 8;
const FLY_STEPS = 6;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const overlays = new Set();

function statusById(data) {
  const statuses = new Map();
  for (const [status, value] of Object.entries(data.columns)) {
    const lists = Array.isArray(value) ? [value] : Object.values(value);
    lists.flat().forEach((task) => statuses.set(task.id, status));
  }
  return statuses;
}

// 이전 보드에서 해야할일이던 일이 새 보드에서 진행중이 된 것을 사람마다 하나씩 (같은 스프린트일 때만)
function pickups(oldData, newData) {
  if (!oldData?.sprint || !newData?.sprint || oldData.sprint.id !== newData.sprint.id) return [];
  const before = statusById(oldData);
  const wasWorking = new Set(oldData.members.filter((member) => member.working).map((member) => member.id));
  const found = new Map();
  for (const task of Object.values(newData.columns.doing).flat()) {
    const assigneeId = task.assignee?.id;
    if (assigneeId && before.get(task.id) === "todo" && !found.has(assigneeId)) {
      found.set(assigneeId, { taskId: task.id, assigneeId, wasWorking: wasWorking.has(assigneeId) });
    }
  }
  return [...found.values()];
}

// 다시 그리기 전 자리: 보드 앞에 서 있던 캐릭터와 포스트잇의 화면 위치
function pageRect(node) {
  const rect = node.getBoundingClientRect();
  return { left: rect.left + window.scrollX, top: rect.top + window.scrollY, width: rect.width,
    height: rect.height };
}

function snapshotPositions() {
  const rectsBy = (selector, key, inner) => new Map([...document.querySelectorAll(selector)].map((node) =>
    [Number(node.dataset[key]), pageRect(inner ? node.querySelector(inner) : node)]));
  return { people: rectsBy("#board-front .person", "memberId", ".char"),
    notes: rectsBy("#columns .note", "taskId", null) };
}

function clearPickups() {
  overlays.forEach((node) => node.remove());
  overlays.clear();
  document.querySelectorAll(".pickup-waiting").forEach((node) => node.classList.remove("pickup-waiting"));
}

function launch(node, from, to, timing) {
  node.style.left = `${from.left}px`;
  node.style.top = `${from.top}px`;
  document.body.append(node);
  overlays.add(node);
  const path = [{ transform: "translate(0, 0)" },
    { transform: `translate(${to.left - from.left}px, ${to.top - from.top}px)` }];
  return node.animate(path, { duration: timing.duration, easing: `steps(${timing.steps})`, fill: "forwards" })
    .finished
    // 다시 그리면서 층을 떼어 내면 브라우저에 따라 움직임이 취소(AbortError)된다 — 예상한 끝이다
    .catch((error) => {
      if (error.name !== "AbortError") throw error;
    })
    .finally(() => {
      node.remove();
      overlays.delete(node);
    });
}

// 서 있던 사람은 포스트잇을 들고 책상까지 걷고, 이미 일하던 사람에게는 포스트잇이 날아간다
function playPickup(item, positions) {
  const seat = document.querySelector(`#floor .desk[data-member-id="${item.assigneeId}"] .char`);
  const member = state.data.members.find((person) => person.id === item.assigneeId);
  if (!seat || !member) return;
  const target = pageRect(seat);
  const note = positions.notes.get(item.taskId);
  // 설계: 서 있던 자리에서, 그 자리를 모르면(방금 들어온 사람) 포스트잇이 있던 칸에서 출발
  const start = positions.people.get(item.assigneeId) || note;
  if (!item.wasWorking && start) {
    const walker = el("div", { class: "pickup-walker", "aria-hidden": "true" },
      drawCharacter(member.character, "carrying"));
    walker.style.width = `${target.width}px`;
    seat.classList.add("pickup-waiting");
    launch(walker, start, target, { duration: PICKUP_WALK_MS, steps: WALK_STEPS })
      .then(() => seat.classList.remove("pickup-waiting"));
    return;
  }
  if (!note) return;
  const from = { left: note.left + note.width / 2, top: note.top + note.height / 2 };
  const to = { left: target.left + target.width / 2, top: target.top + target.height / 2 };
  launch(el("div", { class: "pickup-note", "aria-hidden": "true" }), from, to,
    { duration: PICKUP_FLY_MS, steps: FLY_STEPS });
}

// --- 프린터기 (F20) ----------------------------------------------------------------------------
const PRINT_ANIMATION_MS = 900;
const printerDesk = $("printer-template").content.firstElementChild.cloneNode(true);

function printReport() {
  if (!state.sprintId) return;
  const button = printerDesk.querySelector(".printer");
  // 팝업 차단을 피하려고 누른 순간 바로 새 탭을 열고, 종이 나오는 움직임은 함께 보여 준다.
  window.open(`/p/${projectId}/sprints/${state.sprintId}/report`, "_blank", "noopener");
  button.classList.add("printing");
  setTimeout(() => button.classList.remove("printing"), PRINT_ANIMATION_MS);
}

printerDesk.querySelector(".printer").addEventListener("click", printReport);

// --- 포스트잇 옮기기 ------------------------------------------------------------------------------
async function sendMove(task, body) {
  try {
    await api(`/api/tasks/${task.id}/move`, { method: "POST", body: { ...body, version: task.version } });
    await loadBoard();
  } catch (error) {
    await reloadWithMessage(error);
  }
}

function askDone(task, body) {
  state.pending = { task, body };
  $("done-task-name").textContent = task.title;
  $("done-result").value = "";
  $("done-error").textContent = "";
  $("done-dialog").showModal();
}

function askDiscard(task) {
  state.pending = { task };
  $("discard-task-name").textContent = task.title;
  $("discard-reason").value = "";
  $("discard-error").textContent = "";
  $("discard-dialog").showModal();
}

function moveBody(target) {
  const body = { to_status: target.drop, position: target.position };
  if (target.priority) body.priority = Number(target.priority);
  if (target.assignee) body.assignee_id = Number(target.assignee);
  return body;
}

function onDrop(taskId, target) {
  const task = findTask(state.data, taskId);
  if (!task) return;
  if (target.drop === "trash") {
    askDiscard(task);
    return;
  }
  const body = moveBody(target);
  if (body.to_status === "done" && task.status !== "done") askDone(task, body);
  else sendMove(task, body);
}

const drag = enableDrag($("whiteboard"), {
  canDrag: (taskId) => {
    const task = editable() && findTask(state.data, taskId);
    return Boolean(task && !task.carried_to);
  },
  onDrop,
  positionOf: (taskId) => findTask(state.data, taskId)?.position ?? null,
});

// --- 포스트잇 상세 --------------------------------------------------------------------------------
function metaRow(term, value) {
  return [el("dt", { text: term }), el("dd", {}, value ?? "—")];
}

function historyLine(entry) {
  const parts = [`${entry.actor} · ${ACTION_LABELS[entry.action] || entry.action}`];
  if (entry.from_status !== entry.to_status && entry.to_status) {
    parts.push(`${STATUS_LABELS[entry.from_status] || "새로"} → ${STATUS_LABELS[entry.to_status]}`);
  }
  if (entry.to_assignee && entry.from_assignee !== entry.to_assignee) parts.push(`담당 ${entry.to_assignee}`);
  if (entry.from_priority && entry.to_priority && entry.from_priority !== entry.to_priority) {
    parts.push(`우선순위 ${PRIORITY_LABELS[entry.to_priority]}`);
  }
  if (entry.detail) parts.push(`“${entry.detail}”`);
  return el("li", {}, el("time", { text: formatTime(entry.at) }), parts.join(" · "));
}

function fillTaskMeta(task) {
  $("task-dialog-title").textContent = task.title;
  $("task-meta").replaceChildren(
    ...metaRow("상태", STATUS_LABELS[task.status]),
    ...metaRow("요청", task.requester.kind === "all" ? "ALL (회의록)" : task.requester.name),
    ...metaRow("우선순위", PRIORITY_LABELS[task.priority]),
    ...metaRow("담당", task.assignee?.name),
    ...metaRow("설명", task.description || null),
    ...(task.status === "done" ? [...metaRow("결과", task.result), ...metaRow("완료한 사람", task.completed_by?.name)] : []),
    ...metaRow("붙인 사람", `${task.created_by?.name || ""} · ${formatTime(task.created_at)}`));
}

function fillTaskControls(task) {
  const canEdit = editable() && !task.carried_to;
  $("task-edit-fields").hidden = !canEdit;
  $("task-move-fields").hidden = !canEdit;
  $("task-discard").hidden = !canEdit;
  if (!canEdit) return;
  $("task-edit-title").value = task.title;
  $("task-edit-desc").value = task.description;
  $("task-priority").value = String(task.priority);
  const assignee = $("task-assignee");
  assignee.replaceChildren(...state.data.members.map((member) => el("option", {
    value: member.id, text: `담당: ${member.name}`,
    selected: member.id === (task.assignee?.id ?? state.data.me.id) })));
  $("status-buttons").replaceChildren(...Object.entries(STATUS_LABELS).map(([status, label]) => el("button", {
    class: `btn btn-small ${status === task.status ? "btn-lemon" : ""}`, type: "button", text: label,
    onclick: () => moveFromDialog(task, status) })));
}

async function openTask(taskId) {
  const task = findTask(state.data, taskId);
  if (!task) return;
  state.openTaskId = taskId;
  fillTaskMeta(task);
  fillTaskControls(task);
  $("task-error").textContent = "";
  $("task-history").replaceChildren(el("li", { text: "불러오는 중…" }));
  $("task-dialog").showModal();
  try {
    const { history } = await api(`/api/tasks/${taskId}/history`);
    $("task-history").replaceChildren(...history.slice().reverse().map(historyLine));
  } catch (error) {
    showError($("task-error"), error);
  }
}

function moveFromDialog(task, status) {
  const body = { to_status: status, priority: Number($("task-priority").value) };
  if (status === "doing") body.assignee_id = Number($("task-assignee").value);
  $("task-dialog").close();
  if (status === "done") askDone(task, body);
  else sendMove(task, body);
}

async function saveTaskText() {
  const task = findTask(state.data, state.openTaskId);
  try {
    await api(`/api/tasks/${task.id}`, { method: "PATCH", body: {
      title: $("task-edit-title").value, description: $("task-edit-desc").value, version: task.version } });
    $("task-dialog").close();
    await loadBoard();
  } catch (error) {
    showError($("task-error"), error);
  }
}

// --- 대화상자 처리 ------------------------------------------------------------------------------
async function submitDone(event) {
  event.preventDefault();
  const { task, body } = state.pending;
  const result = $("done-result").value.trim();
  if (!result) {
    $("done-error").textContent = "결과를 한 줄이라도 적어 주세요.";
    return;
  }
  $("done-dialog").close();
  await sendMove(task, { ...body, result });
}

async function submitDiscard(event) {
  event.preventDefault();
  const { task } = state.pending;
  try {
    await api(`/api/tasks/${task.id}/discard`, { method: "POST",
      body: { reason: $("discard-reason").value, version: task.version } });
    $("discard-dialog").close();
    toast("쓰레기통에 버렸어요.");
    await loadBoard();
  } catch (error) {
    $("discard-dialog").close();
    await reloadWithMessage(error);
  }
}

async function submitNewTask(event) {
  event.preventDefault();
  try {
    await api(`/api/sprints/${state.sprintId}/tasks`, { method: "POST", body: {
      title: $("new-task-name").value, description: $("new-task-desc").value,
      priority: Number($("new-task-priority").value) } });
    $("new-task-dialog").close();
    await loadBoard();
  } catch (error) {
    showError($("new-task-error"), error);
  }
}

function trashItem(task) {
  const who = task.discarded_by ? task.discarded_by.name : "";
  return el("li", {},
    el("div", { class: "what" },
      el("strong", { text: task.title }),
      el("div", { class: "hint", text: `${who} 님이 버림 · ${formatTime(task.discarded_at)}${task.discard_reason ? ` · “${task.discard_reason}”` : ""}` })),
    editable() ? el("button", { class: "btn btn-small btn-mint", type: "button", text: "되살리기",
      onclick: () => restoreTask(task) }) : null);
}

async function openTrash() {
  if (!state.sprintId) return;
  $("trash-error").textContent = "";
  $("trash-dialog").showModal();
  try {
    const { tasks } = await api(`/api/sprints/${state.sprintId}/trash`);
    $("trash-list").replaceChildren(...(tasks.length ? tasks.map(trashItem)
      : [el("li", { text: "쓰레기통이 비어 있어요." })]));
  } catch (error) {
    showError($("trash-error"), error);
  }
}

async function restoreTask(task) {
  try {
    await api(`/api/tasks/${task.id}/restore`, { method: "POST", body: {} });
    $("trash-dialog").close();
    toast("해야할일로 되살렸어요.");
    await loadBoard();
  } catch (error) {
    showError($("trash-error"), error);
  }
}

// --- 메모판 ----------------------------------------------------------------------------------
function openMemoDialog() {
  $("memo-text").value = "";
  $("memo-anonymous").checked = true;
  $("memo-error").textContent = "";
  $("memo-colors").replaceChildren(...MEMO_COLORS.map((color, index) => {
    const swatch = el("span");
    swatch.style.setProperty("background", `var(--memo-${color})`);
    return el("label", {}, el("input", { type: "radio", name: "memo-color", value: color, checked: index === 0,
      "aria-label": color }), swatch);
  }));
  $("memo-dialog").showModal();
}

async function submitMemo(event) {
  event.preventDefault();
  const color = document.querySelector("input[name=memo-color]:checked")?.value;
  try {
    await api(`/api/projects/${projectId}/memos`, { method: "POST", body: {
      text: $("memo-text").value, anonymous: $("memo-anonymous").checked, color } });
    $("memo-dialog").close();
    await loadBoard();
  } catch (error) {
    showError($("memo-error"), error);
  }
}

async function removeMemo(memo) {
  if (!window.confirm("이 메모를 뗄까요?")) return;
  try {
    await api(`/api/memos/${memo.id}`, { method: "DELETE" });
    await loadBoard();
  } catch (error) {
    await reloadWithMessage(error);
  }
}

// --- 연결 -----------------------------------------------------------------------------------
function wireDialogs() {
  wireDialogCloses();
  $("done-form").addEventListener("submit", submitDone);
  $("discard-form").addEventListener("submit", submitDiscard);
  $("new-task-form").addEventListener("submit", submitNewTask);
  $("memo-form").addEventListener("submit", submitMemo);
  $("task-save").addEventListener("click", saveTaskText);
  $("task-discard").addEventListener("click", () => {
    const task = findTask(state.data, state.openTaskId);
    $("task-dialog").close();
    askDiscard(task);
  });
}

// 손가락으로 누르면(터치·혼합 기기 모두) 이름을 켜고 끄고, 다른 곳을 누르면 숨긴다.
// 마우스는 올리기, 키보드는 :focus-visible 이 맡는다.
function wireNameBubbles() {
  document.addEventListener("pointerup", (event) => {
    const holder = event.target.closest(SCENE_HOLDERS);
    document.querySelectorAll(".show-name").forEach((node) => {
      if (node !== holder) node.classList.remove("show-name");
    });
    if (holder && event.pointerType === "touch") holder.classList.toggle("show-name");
  });
}

function wireBoard() {
  $("columns").addEventListener("click", (event) => {
    const note = event.target.closest(".note");
    if (note && !note.dataset.justDragged) openTask(Number(note.dataset.taskId));
  });
  $("columns").addEventListener("keydown", (event) => {
    const note = event.target.closest(".note");
    if (note && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      openTask(Number(note.dataset.taskId));
    }
  });
  $("trash").addEventListener("click", openTrash);
  $("new-memo").addEventListener("click", openMemoDialog);
  $("new-task").addEventListener("click", () => {
    $("new-task-form").reset();
    $("new-task-error").textContent = "";
    $("new-task-dialog").showModal();
  });
  $("sprint-select").addEventListener("change", async (event) => {
    state.sprintId = Number(event.target.value);
    state.followLatest = event.target.selectedIndex === 0;
    await loadBoard();
  });
}

initTopbar();
wireNameBubbles();
wireDialogs();
wireBoard();
initMinutes({ getState: () => state, onCommitted: loadBoard });
loadBoard().catch((error) => toast(error.message));
setInterval(poll, POLL_MS);
