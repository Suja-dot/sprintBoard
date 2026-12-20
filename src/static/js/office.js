// 교실 화면: 보드 불러오기·그리기, 캐릭터 자리, 3초 폴링, 포스트잇 옮기기·완료·버리기.
// 메모판은 memo-board.js, 스프린트를 바꿀 때 지우고 다시 쓰는 연출은 board-wipe.js,
// 쉬는 사람들이 교실을 돌아다니는 것은 wander.js. 할 일 붙이기 창을 연 사람은 화이트보드 앞에서 쓰는 모습(writing.js).
// 포스트잇 자세히 보기(맡기기·댓글·이력)는 task-detail.js, 막 적은 글을 할 일로 정리하기는 task-organize.js.

import { api, ApiError, askConfirm, byId, el, formatTime, initTopbar, setTopbarCoins, showError, toast,
  wireDialogCloses } from "./api.js";
import { findTask, renderColumns } from "./board.js";
import { initBoardFlip } from "./board-flip.js";
import { eraseBoard, writeBoard } from "./board-wipe.js";
import { drawCharacter, drawEmptySeat, drawProgressFace, nameBubble } from "./character.js";
import { initCopierMenu } from "./copier-menu.js";
import { initDecor } from "./decor.js";
import { deskTopNode, NO_DESK } from "./desk-view.js";
import { enableDrag } from "./drag.js";
import { createLounge } from "./lounge.js";
import { createLoungeEdit } from "./lounge-edit.js";
import { initIdeaBoard } from "./idea-board.js";
import { createJanitor, janitorDue } from "./janitor.js";
import { initMemoBoard } from "./memo-board.js";
import { initMinutes } from "./minutes.js";
import { createPets } from "./pets.js";
import { initTaskDetail } from "./task-detail.js";
import { initTaskOrganize } from "./task-organize.js";
import { remPx, walkFacing } from "./walk.js";
import { createWander } from "./wander.js";
import { writingSignal } from "./writing.js";

const POLL_MS = 3000;
const SHEETS_PER_TASK = 3;  // 진행 중인 일이 하나 늘 때마다 책상 옆 서류가 이만큼 쌓인다
const MAX_SHEETS = 12;
const MAX_BUSY_LEVEL = 4;   // 진행 중인 일 3개부터 땀, 4개부터 머리를 감싸 쥐고 한숨

const projectId = Number(document.body.dataset.projectId);
const $ = byId;
// followLatest: 지난 스프린트를 직접 고르지 않았으면 새 스프린트가 생길 때 따라간다.
// expanded: 펼쳐 둔 완료 포스트잇 id (다시 그려도 펼친 채로 둔다). switching: 스프린트 바꾸는 연출 중.
const state = { data: null, sprintId: null, version: null, pending: null, followLatest: true,
  expanded: new Set(), switching: false };
const stackSizes = new Map();  // 사람마다 지난번에 그린 서류 장 수 (새로 쌓인 장만 떨어지는 모습으로)

// 할 일을 붙이고 옮기는 건 지금 스프린트에서, 그 방 참여자만 (관리자도 참여해야 한다)
function editable() {
  return Boolean(state.data?.sprint?.editable && state.data?.me?.participant);
}

function membersById() {
  return new Map((state.data?.members || []).map((member) => [member.id, member]));
}

// --- 불러오기·폴링 ---------------------------------------------------------------------------
function fetchBoard() {
  const query = !state.followLatest && state.sprintId ? `?sprint=${state.sprintId}` : "";
  return api(`/api/projects/${projectId}/board${query}`);
}

async function loadBoard() {
  applyBoard(await fetchBoard());
}

function applyBoard(data) {
  const previous = state.data;
  // 내가 옮긴 뒤 다시 받기와 폴링이 겹치면 같은 보드를 두 번 받는다. 이미 그린 것이면 그대로 둬서
  // 막 시작한 움직임(F22)을 지우지 않는다. 버전은 방 단위라 스프린트도 함께 본다.
  if (previous && data.version === previous.version && data.sprint?.id === previous.sprint?.id) return;
  const moves = reducedMotion.matches ? [] : pickups(previous, data);
  const positions = moves.length ? snapshotPositions() : null;
  const finished = completions(previous, data);
  state.data = data;
  state.version = data.version;
  state.sprintId = data.sprint?.id ?? null;
  clearPickups();
  render();
  moves.forEach((item) => playPickup(item, positions));
  finished.forEach(celebrate);
  if (janitorDue(previous, data)) janitor.visit();  // 쓰레기통을 비웠다 (4차 F47)
  detail.refresh();
}

async function poll() {
  if (document.hidden || drag.isDragging() || state.switching) return;
  try {
    const { version } = await api(`/api/projects/${projectId}/board/version`);
    if (version === state.version) return;
    await loadBoard();
    ideaBoard.changed();  // 아이디어판도 같은 버전으로 바뀜을 안다 (9차 F99, 보이는 동안만 다시 받음)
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
  memoBoard.render(data);
}

function renderHead(data) {
  const select = $("sprint-select");
  select.replaceChildren(...data.sprints.slice().reverse().map((sprint) => el("option", {
    value: sprint.id, selected: sprint.id === state.sprintId,
    text: `스프린트 ${sprint.number} (${sprint.start_date.slice(5)}~${sprint.end_date.slice(5)})${sprint.past ? " · 지난" : ""}`,
  })));
  select.hidden = data.sprints.length === 0;
  $("manage-link").hidden = !data.can_manage;
  $("new-task").disabled = !editable();
  copierMenu.update({ canScan: editable(), scanReason: scanReason(data) });
  renderProgress(data.progress, state.sprintId);
}

// 완료도: 도트 게임 체력 막대 하나를 완료(초록) · 진행중(노랑) · 아직 시작 안 한 해야할일(까망) 순서로 나눠 채운다.
// 막대 옆에 글자 범례는 두지 않고 색으로만 보인다(칸에 마우스를 올리면 '완료 3개'처럼, 화면 읽기에는 숨긴 글로).
// 같은 스프린트에서 완료가 늘면 초록 칸이 차오르며 반짝인다 (칸은 그대로 두고 너비만 바꿔 차오르는 게 보이게)
const HP_PARTS = [["done", "완료"], ["doing", "진행중"], ["todo", "해야할일"]];
const SPARKS = [0, -0.22, -0.48, -0.75];  // 반짝이 자리: 차오른 끝에서부터 막대 안쪽으로 (끝 위치에 곱한다)
const SPARKLE_MS = 1800;
let shownProgress = null;  // { sprintId, done } 지난번에 그린 완료 수
let sparkleTimer = null;

function hpPart(bar, key) {
  let part = bar.querySelector(`:scope > .hp-${key}`);
  if (!part) {
    part = el("span", { class: `hp-part hp-${key}` });
    const spark = bar.querySelector(":scope > .hp-spark");
    if (spark) spark.before(part);
    else bar.append(part);
  }
  return part;
}

// 진행 표정 (F30): 일이 없으면 평온, 다 끝났으면 환호, 그 밖에는 가장 많은 칸 — 해야할일 조급·진행중 지침·완료 웃음.
// 같은 수면 완료 > 진행중 > 해야할일 순으로 고른다
export function progressMood(progress) {
  if (!progress.total) return "calm";
  if (progress.done === progress.total) return "party";
  const ranked = [["happy", progress.done], ["tired", progress.doing], ["anxious", progress.todo]];
  return ranked.reduce((best, item) => (item[1] > best[1] ? item : best))[0];
}

let shownMood = null;

function renderFace(progress, summary) {
  const mood = progressMood(progress);
  const slot = $("progress-face");
  slot.title = summary;
  if (mood === shownMood) return;
  slot.replaceChildren(drawProgressFace(mood));
  // 처음 그릴 때가 아니라 표정이 바뀔 때만 한 번 통통 튄다
  if (shownMood !== null) {
    slot.classList.remove("face-bounce");
    void slot.offsetWidth;
    slot.classList.add("face-bounce");
  }
  shownMood = mood;
}

function renderProgress(progress, sprintId) {
  const share = (count) => (progress.total ? (count / progress.total) * 100 : 0);
  const bar = $("progress-bar");
  for (const [key, label] of HP_PARTS) {
    const part = hpPart(bar, key);
    part.style.width = `${share(progress[key])}%`;
    part.title = `${label} ${progress[key]}개`;
  }
  const summary = `진행: 전체 ${progress.total}개 중 완료 ${progress.done}개, `
    + `진행중 ${progress.doing}개, 해야할일 ${progress.todo}개 (${progress.percent}% 완료)`;
  bar.setAttribute("aria-label", summary);
  bar.title = `완료 ${progress.done} · 진행중 ${progress.doing} · 해야할일 ${progress.todo}`;
  $("progress-label").textContent = summary;
  renderFace(progress, summary);
  const gained = shownProgress?.sprintId === sprintId && progress.done > shownProgress.done;
  shownProgress = { sprintId, done: progress.done };
  if (gained && !reducedMotion.matches) sparkle(bar, share(progress.done));
}

function sparkle(bar, percent) {
  clearTimeout(sparkleTimer);
  bar.querySelectorAll(".hp-spark").forEach((node) => node.remove());
  bar.classList.remove("hp-gain");
  void bar.offsetWidth;  // 이어서 또 끝내도 반짝임을 처음부터 다시
  bar.classList.add("hp-gain");
  const sparks = SPARKS.map((share, index) => {
    const spark = el("span", { class: `hp-spark s${index}`, "aria-hidden": "true" });
    spark.style.left = `${Math.min(98, Math.max(2, percent * (1 + share)))}%`;
    return spark;
  });
  bar.append(...sparks);
  sparkleTimer = setTimeout(() => {
    bar.classList.remove("hp-gain");
    sparks.forEach((node) => node.remove());
  }, SPARKLE_MS);
}

function renderBoard(data) {
  const empty = $("wb-empty");
  const dday = $("dday");
  renderTrash(data.trash_count);
  // 스프린트가 아직 없으면 화이트보드는 그냥 비어 있다
  if (!data.sprint) {
    $("columns").replaceChildren();
    dday.textContent = "";
    empty.hidden = true;
    return;
  }
  empty.hidden = true;
  dday.textContent = data.sprint.dday;
  dday.classList.toggle("past", data.sprint.dday.startsWith("D+"));
  renderColumns($("columns"), data, { expanded: state.expanded });
  markHiddenNotes();
}

// 쓰레기통은 개수를 적지 않고 모습으로 알린다: 많이 쌓이면 종이가 솟고, 더 쌓이면 넘친다
const TRASH_HEAPED = 4;
const TRASH_OVERFLOW = 8;

function renderTrash(count) {
  const trash = $("trash");
  const overflow = count >= TRASH_OVERFLOW;
  trash.classList.toggle("trash-heaped", count >= TRASH_HEAPED && !overflow);
  trash.classList.toggle("trash-overflow", overflow);
  trash.setAttribute("aria-label", count >= TRASH_HEAPED ? "쓰레기통 열기 · 많이 쌓였어요" : "쓰레기통 열기");
}

// 줄은 모두 같은 높이라 포스트잇이 넘칠 수 있다. 아래에 가려진 포스트잇이 남은 줄은 끝을 흐리게 해 알린다
function markHiddenNotes(lanes = document.querySelectorAll("#columns .lane")) {
  for (const lane of lanes) {
    lane.classList.toggle("more", lane.scrollHeight - lane.scrollTop - lane.clientHeight > 2);
  }
}

// 완료 포스트잇 펼치기·접기. 다시 그린 뒤에도 키보드 초점은 같은 포스트잇에 둔다.
function toggleDoneNote(taskId) {
  if (state.expanded.has(taskId)) state.expanded.delete(taskId);
  else state.expanded.add(taskId);
  renderBoard(state.data);
  document.querySelector(`#columns .note[data-task-id="${taskId}"]`)?.focus({ preventScroll: true });
}

function activateNote(note, target) {
  const taskId = Number(note.dataset.taskId);
  if (note.classList.contains("done") && !target.closest(".note-more")) toggleDoneNote(taskId);
  else detail.open(taskId);
}

const FIRE_TASKS = 3;  // 진행중 일이 이보다 많으면 불꽃 이펙트가 활활 (4차 F55)

const POSE_LABELS = {
  working: (member) => `${member.name}, 할 일 ${member.doing_count}개 진행 중`,
  standing: (member) => `${member.name}, 쉬면서 보드를 둘러보는 중`,
  front: (member) => `${member.name}, 교실에서 쉬는 중`,
  walking: (member) => `${member.name}, 교실을 걷는 중`,
  "walking-back": (member) => `${member.name}, 교실을 걷는 중`,
  "walking-side": (member) => `${member.name}, 교실을 걷는 중`,
  "standing-side": (member) => `${member.name}, 서서 이야기하는 중`,
  writing: (member) => (member.writing === "task" ? `${member.name}, 화이트보드를 보며 할 일을 쓰는 중`
    : `${member.name}, 메모를 쓰는 중`),
  cheer: (member) => `${member.name}, 할 일을 끝내고 만세하는 중`,
  lounging: (member) => `${member.name}, 쉼터에 앉아 쉬는 중`,
  sipping: (member) => `${member.name}, 커피를 마시는 중`,
  reading: (member) => `${member.name}, 책을 읽는 중`,
  warming: (member) => `${member.name}, 벽난로 앞에서 불을 쬐는 중`,
  "sitting-side": (member) => `${member.name}, 쉼터에 앉아 있는 중`,
  eating: (member) => `${member.name}, 간식을 먹는 중`,
  "eating-side": (member) => `${member.name}, 간식을 먹는 중`,
};

function personNode(member, pose) {
  const person = el("div", { class: "person", dataset: { memberId: member.id, pose } },
    drawCharacter(member.character, pose, POSE_LABELS[pose](member)));
  if (member.doing_count > FIRE_TASKS) person.classList.add("on-fire");  // 불꽃 이펙트 (F55)
  if (pose !== "working") {
    person.tabIndex = 0;
    person.append(nameBubble(member));
  }
  // 쓰는 중(메모판 앞·화이트보드 앞): 펜 든 손 위 말풍선에 점이 하나씩 찍힌다
  if (pose === "writing") person.append(el("span", { class: "write-bubble", "aria-hidden": "true" }));
  return person;
}

// 3초마다 다시 그려도 키보드 초점과 터치로 켠 이름이 사라지지 않게 기억했다가 되살린다
// 돌아다니는 사람(#wander)은 다시 그려도 노드가 그대로라 초점·이름이 저절로 남는다
const SCENE_HOLDERS = "#wander .person, #front-memo .person, #front-task .person, #floor .desk[data-member-id]";

function holderSelector(node) {
  const id = node.dataset.memberId;
  if (node.classList.contains("desk")) return `#floor .desk[data-member-id="${id}"]`;
  if (node.closest("#wander")) return `#wander .person[data-member-id="${id}"]`;
  const spot = node.closest("#front-task") ? "#front-task" : "#front-memo";
  return `${spot} .person[data-member-id="${id}"]`;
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

// 진행 중인 일이 둘 이상이면 책상 옆에 서류가 쌓인다. 지난번보다 늘어난 장만 위에서 툭 떨어진다
function paperStack(member) {
  const sheets = Math.min(MAX_SHEETS, Math.max(0, member.doing_count - 1) * SHEETS_PER_TASK);
  const before = stackSizes.get(member.id) ?? sheets;
  stackSizes.set(member.id, sheets);
  if (!sheets) return null;
  return el("div", { class: "paper-stack", "aria-hidden": "true" },
    ...Array.from({ length: sheets }, (_, index) => el("span", { class: index >= before ? "paper-sheet paper-sheet-new" : "paper-sheet" })));
}

// --- 책상에서 일하는 모습 -----------------------------------------------------------------------
// 일하는 사람은 몇 초마다 하는 일을 바꾼다: 타자·머리 싸매기·화이팅·생각·졸기.
// 맡은 일이 많을수록(1개 ~ 4개 이상) 머리를 싸매는 일이 잦아지고, 조는 일은 드물어진다.
// 책상에 놓은 것이 있으면(F38) 가끔 마시고(drink)·한입 먹고(eat)·두 모니터를 번갈아 보고(look2)·피규어가 까딱(figure).
// needs: 그 모션을 고를 수 있는 책상인지
const DESK_MOODS = {
  type: { weights: [5, 4, 3, 2], stay: [6000, 10000], bubble: "" },
  hold: { weights: [0.5, 1.5, 3, 5], stay: [3500, 6000], bubble: "ㅠㅠ" },
  fight: { weights: [2, 2, 1.5, 1], stay: [2500, 4000], bubble: "화이팅!" },
  think: { weights: [2, 2, 1.5, 1], stay: [4000, 7000], bubble: "?" },
  doze: { weights: [1.5, 1, 0.5, 0.2], stay: [5000, 8000], bubble: "Zzz" },
  cheer: { weights: [0, 0, 0, 0], stay: [3500, 3500], bubble: "만세!" },  // 일을 끝낸 순간에만 (celebrate)
  drink: { weights: [1.5, 1.2, 1, 0.8], stay: [2500, 4000], bubble: "", needs: (desk) => desk.drink !== "none" },
  eat: { weights: [1, 1, 0.8, 0.5], stay: [2500, 4000], bubble: "", needs: (desk) => desk.food !== "none" },
  look2: { weights: [1.5, 1.5, 1.5, 1.5], stay: [3000, 5000], bubble: "",
    needs: (desk) => desk.monitor === "monitor_two" },
  figure: { weights: [1, 1, 1, 1], stay: [2500, 3500], bubble: "", needs: (desk) => desk.figure !== "none" },
};

const MOOD_TICK_MS = 1000;
const deskMoods = new Map();  // 사람 → { mood, until } (3초마다 다시 그려도 하던 일을 이어 간다)
const memberDesks = new Map();  // 사람 → 책상 치장 (모션 고르기에 쓴다)

function pickMood(level, desk) {
  const entries = Object.entries(DESK_MOODS).filter(([, mood]) => !mood.needs || mood.needs(desk));
  let roll = Math.random() * entries.reduce((sum, [, mood]) => sum + mood.weights[level - 1], 0);
  for (const [name, mood] of entries) {
    roll -= mood.weights[level - 1];
    if (roll < 0) return name;
  }
  return "type";
}

// 막 앉은 사람은 타자부터. 움직임 줄이기 설정이면 늘 타자
function moodOf(memberId, level, now = performance.now()) {
  if (reducedMotion.matches) return "type";
  let entry = deskMoods.get(memberId);
  if (!entry || now >= entry.until) {
    const mood = entry ? pickMood(level, memberDesks.get(memberId) || NO_DESK) : "type";
    const [min, max] = DESK_MOODS[mood].stay;
    entry = { mood, until: now + min + Math.random() * (max - min) };
    deskMoods.set(memberId, entry);
  }
  return entry.mood;
}

function showMood(desk, mood) {
  for (const name of Object.keys(DESK_MOODS)) desk.classList.toggle(`mood-${name}`, name === mood && name !== "type");
  const bubble = desk.querySelector(".mood-bubble");
  if (bubble) bubble.textContent = DESK_MOODS[mood].bubble;
}

function tickMoods() {
  if (document.hidden) return;
  const now = performance.now();
  document.querySelectorAll("#floor .desk[data-member-id]").forEach((desk) => {
    showMood(desk, moodOf(Number(desk.dataset.memberId), Number(desk.dataset.level), now));
  });
}

// 참여자마다 컴퓨터 책상이 하나씩 있다(사람이 늘면 책상도 는다). 일하는 사람은 책상 너머 의자에 앉아
// 이쪽을 보고, 모니터는 그 사람 쪽을 봐서 우리에게는 모니터 뒷면과 그 뒤로 가려진 얼굴이 보인다.
// 일이 많을수록 서류가 쌓이고 타자가 빨라지며 땀을 흘린다(3개~). 아니면 빈 의자와 꺼진 모니터만
// 책상 상판: 색(F38, 나무는 기본)과 모니터·물건, 일이 많으면 서류 더미
function deskTop(member, working) {
  const desk = member.character?.desk || NO_DESK;
  memberDesks.set(member.id, desk);
  return deskTopNode(desk, working, working ? paperStack(member) : null);
}

function computerDesk(member) {
  const working = member.working && !member.writing;  // 쓰러 보드 앞에 나가 있으면 의자는 빈다
  const top = deskTop(member, working);
  if (!working) {
    if (!member.working) stackSizes.delete(member.id);
    deskMoods.delete(member.id);
    return el("div", { class: "desk desk-empty", "aria-hidden": "true", dataset: { seatOf: member.id } },
      el("div", { class: "seat" }, drawEmptySeat()), top, el("div", { class: "desk-legs" }));
  }
  const level = Math.max(1, Math.min(member.doing_count, MAX_BUSY_LEVEL));
  const person = personNode(member, "working");
  person.append(el("span", { class: "mood-bubble", "aria-hidden": "true" }));
  if (level >= 3) person.append(el("span", { class: "sweat", "aria-hidden": "true" }));
  const desk = el("div", { class: "desk", tabindex: 0, dataset: { memberId: member.id, level } },
    person, top, el("div", { class: "desk-legs" }),
    nameBubble(member, el("span", { class: "busy", text: `할 일 ${member.doing_count}개 진행 중` })));
  desk.classList.add(`busy-${level}`);
  showMood(desk, moodOf(member.id, level));
  return desk;
}

// 책상은 교실 앞(우리 쪽)을 보고 줄지어 앉는다. 사람 수에 따라 한 줄에 놓는 책상 수:
// 1명 하나, 2~4명 둘(2×2), 5~6명 셋(3×2), 7명부터 넷(8명이면 4×2). 좁은 화면에서는 CSS 가 줄인다(셋·둘)
function perRow(count) {
  if (count <= 1) return 1;
  if (count <= 4) return 2;
  if (count <= 6) return 3;
  return 4;
}

function deskGrid(members) {
  return el("div", { class: `desk-grid per-${perRow(members.length)}` }, ...members.map(computerDesk));
}

// 돌아다니는 층(#wander) 기준으로 잰 자리들. 사람은 발밑 가운데를 이 자리에 맞춰 선다
function layerBox(node, base) {
  const rect = node.getBoundingClientRect();
  return { left: rect.left - base.left, right: rect.right - base.left, top: rect.top - base.top,
    bottom: rect.bottom - base.top };
}

// 책상을 줄로 묶는다 (위쪽 끝이 같은 책상끼리)
function deskRows(desks) {
  const rows = [];
  for (const desk of [...desks].sort((a, b) => a.top - b.top || a.left - b.left)) {
    const row = rows.find((other) => Math.abs(other.top - desk.top) < 4);
    if (row) {
      row.desks.push(desk);
      row.bottom = Math.max(row.bottom, desk.bottom);
    } else {
      rows.push({ top: desk.top, bottom: desk.bottom, desks: [desk] });
    }
  }
  return rows;
}

// 세로 통로: 한 줄의 책상 사이(가운데 통로), 책상 무리 왼쪽·오른쪽, 넓은 화면이면 양쪽 빈 바닥
function aisles(rows, floorX, rem) {
  const lanes = [];
  const add = (x) => {
    if (x >= floorX[0] && x <= floorX[1] && lanes.every((other) => Math.abs(other - x) > rem * 3)) lanes.push(x);
  };
  const leftmost = floorX[0];
  if (!rows.length) {
    add(leftmost + rem);
    return lanes;
  }
  const desks = rows.flatMap((row) => row.desks);
  const left = Math.min(...desks.map((desk) => desk.left));
  const right = Math.max(...desks.map((desk) => desk.right));
  rows[0].desks.slice(1).forEach((desk, index) => add((rows[0].desks[index].right + desk.left) / 2));
  if (left - rem * 2.4 >= leftmost) add(left - rem * 2.4);
  add(right + rem * 2.4);
  if (floorX[1] - right > rem * 10) add((right + floorX[1]) / 2);
  if (left - leftmost > rem * 10) add((leftmost + left) / 2);
  if (!lanes.length) add((left + right) / 2);
  return lanes.sort((a, b) => a - b);
}

function wanderPlaces() {
  const base = $("wander").getBoundingClientRect();
  const rem = remPx();
  const box = (node) => layerBox(node, base);
  const front = box($("board-front"));
  const board = box(document.querySelector(".front-board"));
  const memo = box($("front-memo"));
  const floor = box($("floor"));
  const exit = box($("exit-room"));
  const trash = box($("trash"));
  const copier = box($("printer"));
  const writers = [...$("front-task").children].map(box);
  const rows = deskRows([...document.querySelectorAll("#floor .desk")].map(box));
  const standY = front.bottom - rem * 0.25;
  const floorX = [floor.left + rem * 2, floor.right - rem * 2];
  const boardRange = { x0: exit.right + rem * 2.5, x1: copier.left - rem * 2, y: standY };
  // 좁은 화면에서는 메모판이 화이트보드 아래로 내려가 보드 앞 통로 전체가 메모판 앞이 된다
  const memoWide = memo.right - memo.left > rem * 6;
  const between = rows.slice(1).map((row, index) => (rows[index].bottom + row.top) / 2);
  return {
    rem,
    board: boardRange,
    memo: memoWide ? { x0: memo.left + rem * 2, x1: memo.right - rem * 2, y: standY } : boardRange,
    front: { x0: exit.right + rem * 2.5, x1: front.right - rem * 2.5, y: standY },
    corridors: [standY, ...between, floor.bottom - rem * 0.6],
    lanes: aisles(rows, floorX, rem),
    floorX,
    exit: { x: (exit.left + exit.right) / 2, y: standY },
    // 복합기·쓰레기통 앞, 화이트보드 앞에서 할 일을 쓰는 사람 자리에는 서지 않는다
    avoid: [[copier.left - rem * 2, trash.right + rem * 2],
      ...writers.map((writer) => [writer.left - rem * 2.5, writer.right + rem * 2.5])],
    lounge: lounge.measure(base, rem),  // 쉼터 가구 자리 (3단계 F42, 없으면 null)
  };
}

// 고양이가 올라갈 책상 (F41): 지금 일하는 사람 책상의 모니터 가운데와 상판 윗선·책상 아래끝 (주인 고양이는 주인 책상, F54)
function workingDesks() {
  const base = $("wander").getBoundingClientRect();
  return [...document.querySelectorAll("#floor .desk[data-member-id] .desk-top")].map((top) => {
    const box = layerBox(top, base);
    const monitor = top.querySelector(".monitor");
    const center = monitor ? layerBox(monitor, base) : box;
    const desk = top.closest(".desk");
    return { memberId: Number(desk.dataset.memberId), x: (center.left + center.right) / 2, top: box.top,
      bottom: layerBox(desk, base).bottom };
  });
}

// 방금 일을 다 끝낸 사람은 자기 책상 앞(아래 통로)에서 일어나 돌아다니기 시작한다
function deskSpot(memberId) {
  const desk = document.querySelector(`#floor .desk[data-seat-of="${memberId}"]`);
  if (!desk) return null;
  const box = layerBox(desk, $("wander").getBoundingClientRect());
  return { x: (box.left + box.right) / 2, y: box.bottom };
}

let pets = null;
// 다른 사람이 가구를 옮기거나 넣어 두면 그 칸에 있던 사람·동물이 비켜 선다 (8차 F88)
const lounge = createLounge({ room: $("room"), lounge: $("lounge"),
  onLayout: (moved) => [wander, pets].forEach((target) => target?.refit(moved)) });
const wander = createWander({
  layer: $("wander"),
  places: wanderPlaces,
  makePerson: (member, pose) => personNode(member, pose),
  poseLabel: (member, pose) => POSE_LABELS[pose](member),
  reduced: () => reducedMotion.matches,
  onUse: (id, on) => lounge.setInUse(id, on),
  pets: () => pets,
});
// 동물 주인이 지금 그려진 곳 (4차 F54): 돌아다니거나 보드 앞에서 쓰거나 책상에서 일하는 캐릭터의 머리 옆·발밑.
// 앵무새가 그 머리 옆(어깨)에 앉는다
const SHOULDER_DROP = 0.45;  // 캐릭터 위에서 이만큼(키의 비율) 아래가 어깨
const SHOULDER_SIDE = 0.15;  // 캐릭터 오른쪽 끝에서 이만큼 안쪽

function ownerSpot(memberId) {
  const char = document.querySelector([`#wander .person[data-member-id="${memberId}"]:not(.leaving) > .char`,
    `:is(#front-memo, #front-task) .person[data-member-id="${memberId}"] > .char`,
    `#floor .desk[data-member-id="${memberId}"] .person > .char`].join(", "));
  if (!char) return null;
  const box = layerBox(char, $("wander").getBoundingClientRect());
  const width = box.right - box.left;
  return { head: { x: box.right - width * SHOULDER_SIDE, y: box.top + (box.bottom - box.top) * SHOULDER_DROP },
    feet: { x: (box.left + box.right) / 2, y: box.bottom } };
}

pets = createPets({ layer: $("pets"), places: wanderPlaces, lounge, desks: workingDesks,
  people: () => wander.positions(), reduced: () => reducedMotion.matches, owner: ownerSpot,
  ownerName: (memberId) => membersById().get(memberId)?.name || "", perch: $("wander") });

const janitor = createJanitor({ layer: $("wander"), places: wanderPlaces, trash: $("trash"),
  reduced: () => reducedMotion.matches });

// 쓰던 사람의 발밑 자리 (방금 쓰기를 마치고 돌아다니기 시작하는 사람은 거기서 출발한다)
function writerSpots() {
  const base = $("wander").getBoundingClientRect();
  return new Map([...document.querySelectorAll("#front-memo .person, #front-task .person")].map((node) => {
    const box = layerBox(node.querySelector(":scope > .char"), base);
    return [Number(node.dataset.memberId), { x: (box.left + box.right) / 2, y: box.bottom }];
  }));
}

// 4차(F54): 동물은 사람 것이라 decor 에 없다. 금붕어 어항과 케이지 속 햄스터는 쉼터(lounge.js)가 그리므로
// 참여자들의 동물 중 그 둘을 쉼터에 함께 건넨다 (같은 동물이 여럿이어도 어항·케이지는 하나)
const LOUNGE_PETS = new Set(["goldfish", "hamster"]);

function withPetFurniture(decor, pets = []) {
  const extra = new Map();
  pets.filter((pet) => LOUNGE_PETS.has(pet.item_id) && !extra.has(pet.item_id))
    .forEach((pet) => extra.set(pet.item_id, { item_id: pet.item_id, slot: "pet", variant: pet.variant }));
  return [...decor, ...extra.values()];
}

// 메모를 쓰는 사람은 메모판 앞, 할 일을 쓰는 사람은 화이트보드 앞(해야할일 칸 쪽)에서 보드를 보며 쓰고,
// 일하는 사람은 자기 컴퓨터 책상, 쉬는 사람은 교실을 돌아다닌다
function renderScene(data) {
  const saved = sceneState();
  const wasWriting = writerSpots();
  const writersAt = (spot) => data.members.filter((member) => member.writing === spot)
    .map((member) => personNode(member, "writing"));
  const idle = data.members.filter((member) => !member.working && !member.writing);
  $("front-memo").replaceChildren(...writersAt("memo"));
  $("front-task").replaceChildren(...writersAt("task"));
  lounge.render(withPetFurniture(data.decor, data.pets));
  $("floor").replaceChildren(...lounge.rugNodes(data.decor), ...(data.members.length ? [deskGrid(data.members)] : []));
  $("printer").disabled = !data.sprint;
  wander.sync(idle, (memberId) => wasWriting.get(memberId) ?? deskSpot(memberId));
  pets.sync(data.pets);
  if ($("front-task").children.length) wander.makeWay();  // 쓰는 사람 자리에 서 있던 사람은 비켜 선다
  restoreScene(saved);
}

// --- 로비로 나가기 --------------------------------------------------------------------------
// 내 캐릭터가 (앉아 있었으면 일어나서) 왼쪽 나가는 화살표까지 걸어가 사라진 뒤 복도로 간다.
// 새 탭으로 열기(Ctrl·가운데 단추)는 그대로 둔다.
let leaving = false;

function standUp(memberId) {
  const node = document.querySelector(
    `#floor .desk[data-member-id="${memberId}"] .person, :is(#front-memo, #front-task) .person[data-member-id="${memberId}"]`);
  if (!node) return null;
  const box = layerBox(node.querySelector(":scope > .char"), $("wander").getBoundingClientRect());
  if (node.closest(".desk")) node.replaceWith(el("div", { class: "seat" }, drawEmptySeat()));
  else node.classList.add("pickup-waiting");
  return { x: (box.left + box.right) / 2, y: box.bottom };
}

async function leaveRoom(event) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (leaving) return;
  leaving = true;
  const href = $("exit-room").href;
  const { data } = state;
  if (!data || reducedMotion.matches) {
    window.location.href = href;
    return;
  }
  state.switching = true;  // 나가는 동안에는 보드를 다시 그리지 않는다
  const member = data.members.find((person) => person.id === data.me.id)
    || { id: data.me.id, name: data.me.name, character: data.me.character };
  try {
    await wander.walkOut(member, wander.has(member.id) ? null : standUp(member.id));
  } finally {
    window.location.href = href;
  }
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

// 이전 보드에서 아직 완료가 아니던 일이 새 보드에서 완료가 된 것: 끝낸 사람마다 한 번 (같은 스프린트일 때만)
function completions(oldData, newData) {
  if (!oldData?.sprint || !newData?.sprint || oldData.sprint.id !== newData.sprint.id) return [];
  const before = statusById(oldData);
  const finishers = newData.columns.done
    .filter((task) => before.has(task.id) && before.get(task.id) !== "done" && task.completed_by)
    .map((task) => task.completed_by.id);
  return [...new Set(finishers)];
}

// 끝낸 사람이 만세한다: 책상에서 일하던 사람은 모니터 너머에서, 쉬는 사람은 서 있던 자리에서
function celebrate(memberId) {
  if (reducedMotion.matches || wander.cheer(memberId)) return;
  const desk = document.querySelector(`#floor .desk[data-member-id="${memberId}"]`);
  if (!desk) return;
  deskMoods.set(memberId, { mood: "cheer", until: performance.now() + DESK_MOODS.cheer.stay[0] });
  showMood(desk, "cheer");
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
  return { people: rectsBy("#wander .person, #front-memo .person, #front-task .person", "memberId", ".char"),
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
  const seat = document.querySelector(`#floor .desk[data-member-id="${item.assigneeId}"] .person > .char`);
  const member = state.data.members.find((person) => person.id === item.assigneeId);
  if (!seat || !member) return;
  // 앉은 그림과 걷는 그림은 크기(16×22칸)가 같아 그 자리에 그대로 겹친다
  const target = pageRect(seat);
  const note = positions.notes.get(item.taskId);
  // 설계: 서 있던 자리에서, 그 자리를 모르면(방금 들어온 사람) 포스트잇이 있던 칸에서 출발
  const start = positions.people.get(item.assigneeId) || note;
  if (!item.wasWorking && start) {
    // 옆으로 더 많이 가면 옆모습으로 포스트잇을 앞에 들고, 아니면 앞모습으로 머리 위에 들고 걷는다
    const facing = walkFacing(target.left - start.left, target.top - start.top);
    const walker = el("div", { class: "pickup-walker", "aria-hidden": "true" },
      drawCharacter(member.character, facing.view === "side" ? "carrying-side" : "carrying"));
    walker.classList.toggle("face-left", facing.left);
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

// --- 복합기 (F20): 쓰레기통 옆 바닥에 서 있다. 누르면 종이가 나오고, 스프린트 정리가 교실 위 창(팝업)에 뜬다 ----
// 창 안은 같은 사이트의 보고서 페이지(?embed=1, 위 막대 없이 종이만)라 인쇄·AI 총평도 그 안에서 한다.
const PRINT_ANIMATION_MS = 900;

function printReport() {
  if (!state.sprintId) return;
  const button = $("printer");
  button.classList.add("printing");
  setTimeout(() => button.classList.remove("printing"), PRINT_ANIMATION_MS);
  $("report-frame").src = `/p/${projectId}/sprints/${state.sprintId}/report?embed=1`;
  $("report-dialog").showModal();
}

// 회의록 스캔(4차 F49)은 지금 스프린트의 참여자만: 지난 스프린트·구경하는 관리자는 메뉴 항목이 꺼진다
function scanReason(data) {
  if (data.sprint && !data.sprint.editable) return "지난 스프린트에는 회의록을 스캔할 수 없어요.";
  return "이 교실 참여자만 회의록을 스캔할 수 있어요.";
}

const copierMenu = initCopierMenu({ button: $("printer"), menu: $("copier-menu"), toast,
  reduced: () => reducedMotion.matches, actions: { scan: () => minutes.open(), print: printReport } });
// 닫으면 창 안 페이지를 비워 다음에 열 때 지난 보고서가 잠깐 보이지 않게
$("report-dialog").addEventListener("close", () => {
  $("report-frame").src = "about:blank";
});

// --- 포스트잇 옮기기 ------------------------------------------------------------------------------
async function sendMove(task, body) {
  try {
    const { coins } = await api(`/api/tasks/${task.id}/move`, { method: "POST",
      body: { ...body, version: task.version } });
    setTopbarCoins(coins);  // 새로 완료했으면 내 코인이 1개 는다
    await loadBoard();
  } catch (error) {
    await reloadWithMessage(error);
  }
}

function askDone(task, body) {
  state.pending = { task, body };
  $("done-task-name").textContent = task.title;
  // 남이 하던 일을 대신 끝내면 하던 사람(담당자) 이름으로 완료되고 코인도 그 사람에게 간다 (F12)
  const credit = $("done-credit");
  const owner = task.assignee && task.assignee.id !== state.data.me.id ? task.assignee : null;
  credit.hidden = !owner;
  credit.textContent = owner ? `${owner.name} 님 이름으로 완료돼요.` : "";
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

// 남의 진행중 줄에 넣는 것(일을 맡기기)은 교실 담당자만. 내 줄로 가져오기와 이미 하던 사람 줄 안에서 옮기기는 누구나
function handsToOther(task, body) {
  if (body.to_status !== "doing" || !body.assignee_id) return false;
  return body.assignee_id !== state.data.me.id && body.assignee_id !== task.assignee?.id;
}

function onDrop(taskId, target) {
  const task = findTask(state.data, taskId);
  if (!task) return;
  if (target.drop === "trash") {
    askDiscard(task);
    return;
  }
  const body = moveBody(target);
  if (handsToOther(task, body) && !state.data.can_manage) {
    toast("다른 사람에게 일을 맡기는 건 교실 담당자만 할 수 있어요. 내 줄로 가져와 주세요.");
    return;
  }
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

// --- 포스트잇 상세 (task-detail.js) ------------------------------------------------------------
const detail = initTaskDetail({ getData: () => state.data, editable, reload: loadBoard, reloadWithMessage });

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

// 할 일 붙이기 창이 열린 동안 내 캐릭터는 화이트보드 앞에서 보드를 보며 쓰는 모습으로 보인다
const taskWriting = writingSignal(projectId, "task", loadBoard);
// 같은 창의 '막 적고 정리하기' 탭
const organizer = initTaskOrganize({ getState: () => state, onCreated: loadBoard });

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
    editable() ? el("button", { class: "restore-btn", type: "button", title: "되살리기",
      "aria-label": `${task.title} 되살리기`, onclick: () => restoreTask(task) },
    el("img", { src: $("trash-dialog").dataset.restoreIcon, alt: "", width: 24, height: 24, draggable: "false" })) : null);
}

// 쓰레기통 비우기는 교실 담당자(·관리자)만, 아직 쓰는 스프린트에서만. 참여자에게도 단추는 보이되 눌리지 않고
// '담당자만 비울 수 있어요' 안내가 붙는다 (2026-12-10 미정 21)
const canEmptyTrash = () => Boolean(state.data?.can_manage);

async function fillTrash() {
  const { tasks } = await api(`/api/sprints/${state.sprintId}/trash`);
  $("trash-list").replaceChildren(...(tasks.length ? tasks.map(trashItem)
    : [el("li", { text: "쓰레기통이 비어 있어요." })]));
  $("trash-actions").hidden = !(tasks.length && state.data?.sprint?.editable);
  $("trash-empty").disabled = !canEmptyTrash();
  $("trash-empty-hint").hidden = canEmptyTrash();
}

async function openTrash() {
  if (!state.sprintId) return;
  $("trash-error").textContent = "";
  $("trash-list").replaceChildren();
  $("trash-actions").hidden = true;
  $("trash-dialog").showModal();
  try {
    await fillTrash();
  } catch (error) {
    showError($("trash-error"), error);
  }
}

async function emptyTrash() {
  if (!state.sprintId) return;
  const yes = await askConfirm({ title: "쓰레기통 비우기", message: "쓰레기통을 비울까요?",
    hint: "비운 일은 다시 되살릴 수 없어요.", ok: "비우기", danger: true, icon: "/static/img/trash.svg" });
  if (!yes) return;
  $("trash-error").textContent = "";
  try {
    await api(`/api/sprints/${state.sprintId}/trash/empty`, { method: "POST", body: {} });
    toast("쓰레기통을 비웠어요.");
    await loadBoard();
    await fillTrash();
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

// --- 연결 -----------------------------------------------------------------------------------
function wireDialogs() {
  wireDialogCloses();
  $("done-form").addEventListener("submit", submitDone);
  $("discard-form").addEventListener("submit", submitDiscard);
  $("new-task-form").addEventListener("submit", submitNewTask);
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
    if (note && !note.dataset.justDragged) activateNote(note, event.target);
  });
  $("columns").addEventListener("keydown", (event) => {
    const note = event.target.closest(".note");
    // 포스트잇 안의 단추('자세히 보기')는 단추 스스로 Enter·Space 를 받는다.
    if (!note || event.target.closest("button")) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      activateNote(note, event.target);
    }
  });
  $("trash").addEventListener("click", openTrash);
  $("trash-empty").addEventListener("click", emptyTrash);
  $("exit-room").addEventListener("click", leaveRoom);
  document.querySelector(".topbar .logo")?.addEventListener("click", leaveRoom);
  $("new-task").addEventListener("click", () => {
    $("new-task-form").reset();
    $("new-task-error").textContent = "";
    organizer.reset();
    $("new-task-dialog").showModal();
    taskWriting.start();
  });
  // 붙였든 취소했든 창이 닫히면 화이트보드 앞에서 내려온다 (붙이면 서버가 먼저 거둔다)
  $("new-task-dialog").addEventListener("close", async () => {
    await taskWriting.stop();
    await loadBoard().catch(() => {});  // 못 받으면 다음 폴링이 그린다
  });
  $("sprint-select").addEventListener("change", async (event) => {
    state.sprintId = Number(event.target.value);
    state.followLatest = event.target.selectedIndex === 0;
    await switchSprint();
  });
}

// 다른 스프린트를 고르면 화이트보드를 지우개로 지우고(받아 오기와 함께), 새 글을 마커로 써 내려간다
async function switchSprint() {
  if (reducedMotion.matches) {
    await loadBoard();
    return;
  }
  const select = $("sprint-select");
  const surface = $("wb-surface");
  const extras = [$("dday")];
  state.switching = true;
  select.disabled = true;
  try {
    const [data, erased] = await Promise.all([fetchBoard(), eraseBoard($("whiteboard"), surface, extras)]);
    applyBoard(data);
    await writeBoard($("whiteboard"), surface, extras, erased, $("whiteboard").dataset.marker);
  } catch (error) {
    surface.getAnimations().forEach((animation) => animation.cancel());
    await reloadWithMessage(error);
  } finally {
    state.switching = false;
    select.disabled = false;
  }
}

initTopbar();
wireNameBubbles();
wireDialogs();
wireBoard();
const minutes = initMinutes({ getState: () => state, onCommitted: loadBoard });
$("columns").addEventListener("scroll", (event) => {
  if (event.target.classList?.contains("lane")) markHiddenNotes([event.target]);
}, true);
window.addEventListener("resize", () => markHiddenNotes());

const memoBoard = initMemoBoard({ projectId, getData: () => state.data, reload: loadBoard });
const ideaBoard = initIdeaBoard({ projectId });
initBoardFlip({ onShow: ideaBoard.show, onHide: ideaBoard.hide, reducedMotion });
const loungeEdit = createLoungeEdit({ room: $("room"), lounge, projectId, pausers: [wander, pets], reload: loadBoard });
const decor = initDecor({ projectId, onChanged: loadBoard,
  mover: { packed: () => lounge.layout().packed, start: loungeEdit.start } });
loadBoard().then(decor.openFromUrl).catch((error) => toast(error.message));
setInterval(poll, POLL_MS);
setInterval(tickMoods, MOOD_TICK_MS);
// 로비로 나간 뒤 뒤로 가기로 돌아오면(페이지 캐시) 나가던 모습 그대로 멈춰 있으므로 새로 불러온다
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});
