// 화이트보드 그리기: 세 칸(해야할일·진행중·완료), 해야할일 우선순위 줄, 진행중 참여자 줄, 포스트잇.
// 한 스프린트에 할 일이 수십 개라 포스트잇은 작게: 제목(두 줄까지)과 사람 한 줄. 줄 안에 여러 장씩 나란히 붙는다.
// 사람 줄은 얼굴만 (마우스를 올리면 누구인지): 해야할일 요청한 사람, 진행중 요청한 사람 → 하는 사람,
// 완료 요청한 사람 → 완료한 사람. 댓글 수·회의록·이월 표시는 사람 줄 끝의 작은 딱지.
// 포스트잇은 손으로 붙인 듯 조금씩 기울어 있다(할 일마다 늘 같은 기울기). 완료 포스트잇은 누르면 줄 너비로 펼쳐진다.

import { el, formatTime } from "./api.js";
import { miniAvatar } from "./character.js";

export const STATUS_LABELS = { todo: "해야할일", doing: "진행중", done: "완료" };
export const PRIORITY_LABELS = { 1: "급해요!", 2: "곧 해요", 3: "여유 있어요" };
const LEFT_LANE_NAME = "(나간 참여자)";
const TILTS = 5;  // 기울기 가짓수 (board.css 의 .tilt-0 ~ .tilt-4)

function personChip(person, membersById, prefix) {
  if (!person) return null;
  const member = membersById.get(person.id);
  return el("span", { class: "chip" },
    member ? miniAvatar(member.character, person.name) : null,
    `${prefix}${person.name}`);
}

function requesterName(task) {
  return task.requester.kind === "all" ? "ALL" : task.requester.name;
}

function sourceChips(task) {
  return [
    task.from_minutes ? el("span", { class: "chip", text: "회의록" }) : null,
    task.carried_from ? el("span", { class: "chip", text: "이월" }) : null,
    task.carried_to ? el("span", { class: "chip", text: "→ 다음 스프린트" }) : null,
  ];
}

// 접힌 포스트잇 사람 줄 끝의 작은 딱지 (회의록에서 옴 · 지난 스프린트에서 넘어옴 · 다음 스프린트로 넘김)
function sourceTags(task) {
  const tags = [
    task.from_minutes ? "회의록" : null,
    task.carried_from ? "이월" : null,
    task.carried_to ? "→다음" : null,
  ].filter(Boolean);
  return tags.length ? el("span", { class: "note-tags", "aria-hidden": "true", text: tags.join("·") }) : null;
}

// 댓글이 있으면 사람 줄 끝에 말풍선과 수
function commentBadge(task) {
  if (!task.comment_count) return null;
  return el("span", { class: "note-comments", title: `댓글 ${task.comment_count}개`, "aria-hidden": "true",
    text: String(task.comment_count) });
}

function noteLabel(task) {
  const parts = [task.title, STATUS_LABELS[task.status], `요청 ${requesterName(task)}`];
  if (task.status === "doing" && task.assignee) parts.push(`하는 사람 ${task.assignee.name}`);
  if (task.status === "done" && task.completed_by) parts.push(`완료 ${task.completed_by.name}`);
  if (task.comment_count) parts.push(`댓글 ${task.comment_count}개`);
  return parts.join(", ");
}

function noteShell(task, extraClasses, attrs, ...children) {
  const classes = ["note", `prio-${task.priority}`, `tilt-${task.id % TILTS}`, ...extraClasses];
  if (task.carried_to) classes.push("carried");
  return el("article", {
    class: classes.join(" "),
    tabindex: 0,
    role: "button",
    "aria-label": noteLabel(task),
    title: task.title,
    dataset: { taskId: task.id },
    ...attrs,
  }, ...children);
}

// 얼굴만 (누구인지는 마우스를 올리면 '요청: 이름'처럼). 방을 나간 사람은 얼굴 대신 이름
function personFace(person, membersById, role) {
  if (!person) return el("span", { class: "chip", text: "?" });
  const member = membersById.get(person.id);
  const tip = `${role}: ${person.name}`;
  if (!member) return el("span", { class: "chip", title: tip, text: person.name });
  return el("span", { class: "face-chip", title: tip }, miniAvatar(member.character, person.name));
}

function requesterFace(task, membersById) {
  return task.requester.kind === "all" ? el("span", { class: "chip", title: "요청: ALL (회의록)", text: "ALL" })
    : personFace(task.requester, membersById, "요청");
}

// 사람 줄: 요청한 사람 얼굴 (→ 하는·완료한 사람 얼굴), 댓글 수, 회의록·이월 딱지. 화면 읽기는 포스트잇 라벨이 맡는다
function noteMeta(task, membersById, to = null, role = "") {
  return el("div", { class: to ? "note-meta note-handoff" : "note-meta", "aria-hidden": "true" },
    requesterFace(task, membersById),
    to ? el("span", { class: "handoff-arrow", text: "→" }) : null,
    to ? personFace(to, membersById, role) : null,
    commentBadge(task),
    sourceTags(task));
}

// 완료: 접으면 무슨 일인지와 요청한 사람 → 완료한 사람만, 펼치면 결과·담당·완료 시각과 '자세히' 단추
function doneNote(task, membersById, expanded) {
  const summary = noteMeta(task, membersById, task.completed_by, "완료");
  const note = noteShell(task, ["done", expanded ? "expanded" : "folded"],
    { "aria-expanded": String(expanded) },
    el("div", { class: "note-title", text: task.title }), summary);
  if (!expanded) return note;
  note.append(el("div", { class: "note-result" },
    el("div", { class: "note-result-text", text: task.result || "" }),
    el("div", { class: "note-meta" },
      personChip(task.assignee, membersById, "담당 "),
      task.completed_at ? el("span", { class: "chip", text: formatTime(task.completed_at) }) : null,
      ...sourceChips(task)),
    el("button", { class: "note-more", type: "button", text: "자세히 보기" })));
  return note;
}

export function noteElement(task, membersById, options = {}) {
  if (task.status === "done") {
    return doneNote(task, membersById, Boolean(options.expanded?.has(task.id)));
  }
  const meta = task.status === "doing" ? noteMeta(task, membersById, task.assignee, "하는 사람")
    : noteMeta(task, membersById);
  return noteShell(task, [], {}, el("div", { class: "note-title", text: task.title }), meta);
}

function lane(drop, label, tasks, membersById, options) {
  const node = el("div", { class: label ? "lane" : "lane unlabeled", dataset: drop }, label);
  for (const task of tasks) node.append(noteElement(task, membersById, options));
  return node;
}

function column(status, count, ...lanes) {
  return el("section", { class: "col", dataset: { status } },
    el("h2", {}, STATUS_LABELS[status], " ", el("span", { class: "col-count", text: `${count}` })),
    ...lanes);
}

function todoColumn(columns, membersById, options) {
  const lanes = [1, 2, 3].map((priority) => lane(
    { drop: "todo", priority },
    el("span", { class: `lane-label prio-tag prio-tag-${priority}`, text: PRIORITY_LABELS[priority] }),
    columns.todo[String(priority)] || [], membersById, options));
  const count = Object.values(columns.todo).reduce((sum, list) => sum + list.length, 0);
  return column("todo", count, ...lanes);
}

function doingColumn(data, membersById, options) {
  const { columns } = data;
  const lanes = [];
  let count = 0;
  for (const [assigneeId, tasks] of Object.entries(columns.doing)) {
    const member = membersById.get(Number(assigneeId));
    count += tasks.length;
    if (!member && tasks.length === 0) continue;
    const label = el("span", { class: "lane-label" },
      member ? miniAvatar(member.character, member.name) : null,
      member ? member.name : LEFT_LANE_NAME);
    lanes.push(lane({ drop: "doing", assignee: assigneeId }, label, tasks, membersById, options));
  }
  return column("doing", count, ...lanes);
}

// --- 완료 칸 주차 (10차 F101) ---------------------------------------------------------------------
const WEEK_DAYS = 7;
const DAY_MS = 24 * 60 * 60 * 1000;

// 'YYYY-MM-DD' 또는 Date → 그 날짜의 UTC 자정 시각 (여름 시간 없이 날짜 차이만 세려고)
function dayNumber(value) {
  if (typeof value === "string") {
    const [year, month, day] = value.split("-").map(Number);
    return Date.UTC(year, month - 1, day) / DAY_MS;
  }
  return Date.UTC(value.getFullYear(), value.getMonth(), value.getDate()) / DAY_MS;
}

const monthDay = (number) => new Date(number * DAY_MS).toISOString().slice(5, 10);

// 완료한 일을 스프린트 주차로 묶는다: 1주차 = 시작일~+6일. 완료 시각은 이 화면 날짜로 센다.
// 시작 전·시각 없음은 1주차, 마지막 주차(종료일이 든 주) 뒤는 마지막 주차. 최근 주차 먼저, 빈 주차는 없다
export function doneWeeks(done, startDate, endDate) {
  const start = dayNumber(startDate);
  const end = dayNumber(endDate);
  const lastWeek = Math.floor((end - start) / WEEK_DAYS) + 1;
  const weekOf = (task) => {
    if (!task.completed_at) return 1;
    const week = Math.floor((dayNumber(new Date(task.completed_at)) - start) / WEEK_DAYS) + 1;
    return Math.min(Math.max(week, 1), lastWeek);
  };
  const groups = new Map();
  for (const task of done) {
    const week = weekOf(task);
    if (!groups.has(week)) groups.set(week, []);
    groups.get(week).push(task);
  }
  return [...groups.keys()].sort((a, b) => b - a).map((week) => {
    const from = start + (week - 1) * WEEK_DAYS;
    const to = Math.min(from + WEEK_DAYS - 1, end);
    return { week, from: monthDay(from), to: monthDay(to), tasks: groups.get(week) };
  });
}

// 완료 칸: 주차마다 진행중 칸의 사람 줄처럼 선으로 나눈 줄. 어느 줄에 놓아도 완료.
// 완료한 일이 없거나 스프린트 정보가 없으면 지금처럼 이름 없는 줄 하나
function doneColumn(data, membersById, options) {
  const { columns, sprint } = data;
  const weeks = sprint && columns.done.length ? doneWeeks(columns.done, sprint.start_date, sprint.end_date) : [];
  const lanes = weeks.length
    ? weeks.map(({ week, from, to, tasks }) => lane({ drop: "done" },
      el("span", { class: "lane-label", text: `${week}주차 · ${from}~${to}` }), tasks, membersById, options))
    : [lane({ drop: "done" }, null, columns.done, membersById, options)];
  return column("done", columns.done.length, ...lanes);
}

// options.expanded: 펼쳐 둔 완료 포스트잇 id 묶음
export function renderColumns(container, data, options = {}) {
  const membersById = new Map(data.members.map((member) => [member.id, member]));
  const { columns } = data;
  container.replaceChildren(
    todoColumn(columns, membersById, options),
    doingColumn(data, membersById, options),
    doneColumn(data, membersById, options));
}

export function findTask(data, taskId) {
  const { columns } = data;
  const all = [
    ...Object.values(columns.todo).flat(),
    ...Object.values(columns.doing).flat(),
    ...columns.done,
  ];
  return all.find((task) => task.id === taskId) || null;
}
