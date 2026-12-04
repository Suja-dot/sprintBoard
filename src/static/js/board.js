// 화이트보드 그리기: 네 칸, 해야할일 우선순위 줄, 진행중 참여자 줄, 포스트잇.

import { el } from "./api.js";
import { miniAvatar } from "./character.js";

export const STATUS_LABELS = { todo: "해야할일", doing: "진행중", review: "검증중", done: "완료" };
export const PRIORITY_LABELS = { 1: "높음", 2: "보통", 3: "낮음" };
const LEFT_LANE_NAME = "(나간 참여자)";

function personChip(person, membersById, prefix) {
  if (!person) return null;
  const member = membersById.get(person.id);
  return el("span", { class: "chip" },
    member ? miniAvatar(member.character, person.name) : null,
    `${prefix}${person.name}`);
}

export function noteElement(task, membersById) {
  const classes = ["note", `prio-${task.priority}`];
  if (task.status === "done") classes.push("done");
  if (task.carried_to) classes.push("carried");
  const requester = task.requester.kind === "all" ? "ALL" : task.requester.name;
  const note = el("article", {
    class: classes.join(" "),
    tabindex: 0,
    role: "button",
    "aria-label": `${task.title}, ${STATUS_LABELS[task.status]}`,
    dataset: { taskId: task.id },
  },
  el("div", { class: "note-title", text: task.title }),
  el("div", { class: "note-meta" },
    el("span", { class: "chip", text: `요청 ${requester}` }),
    task.status !== "todo" ? personChip(task.assignee, membersById, "") : null,
    task.from_minutes ? el("span", { class: "chip", text: "회의록" }) : null,
    task.carried_from ? el("span", { class: "chip", text: "이월" }) : null,
    task.carried_to ? el("span", { class: "chip", text: "→ 다음 스프린트" }) : null));
  if (task.status === "done") {
    note.append(el("div", { class: "note-result" },
      el("div", { text: task.result || "" }),
      el("div", { class: "note-meta" }, personChip(task.completed_by, membersById, "✔ "))));
  }
  return note;
}

function lane(drop, label, tasks, membersById) {
  const node = el("div", { class: "lane", dataset: drop }, label);
  if (tasks.length === 0) node.append(el("span", { class: "lane-empty", text: "비어 있어요" }));
  for (const task of tasks) node.append(noteElement(task, membersById));
  return node;
}

function column(status, count, ...lanes) {
  return el("section", { class: "col", dataset: { status } },
    el("h2", {}, STATUS_LABELS[status], " ", el("span", { class: "col-count", text: `${count}` })),
    ...lanes);
}

function todoColumn(columns, membersById) {
  const lanes = [1, 2, 3].map((priority) => lane(
    { drop: "todo", priority },
    el("span", { class: "lane-label", text: PRIORITY_LABELS[priority] }),
    columns.todo[String(priority)] || [], membersById));
  const count = Object.values(columns.todo).reduce((sum, list) => sum + list.length, 0);
  return column("todo", count, ...lanes);
}

function doingColumn(columns, members, membersById) {
  const lanes = [];
  let count = 0;
  for (const [assigneeId, tasks] of Object.entries(columns.doing)) {
    const member = membersById.get(Number(assigneeId));
    count += tasks.length;
    if (!member && tasks.length === 0) continue;
    const label = el("span", { class: "lane-label" },
      member ? miniAvatar(member.character, member.name) : null,
      member ? member.name : LEFT_LANE_NAME);
    lanes.push(lane({ drop: "doing", assignee: assigneeId }, label, tasks, membersById));
  }
  if (members.length === 0) lanes.push(el("p", { class: "lane-empty", text: "참여자가 없어요" }));
  return column("doing", count, ...lanes);
}

export function renderColumns(container, data) {
  const membersById = new Map(data.members.map((member) => [member.id, member]));
  const { columns } = data;
  container.replaceChildren(
    todoColumn(columns, membersById),
    doingColumn(columns, data.members, membersById),
    column("review", columns.review.length,
      lane({ drop: "review" }, null, columns.review, membersById)),
    column("done", columns.done.length,
      lane({ drop: "done" }, null, columns.done, membersById)));
}

export function findTask(data, taskId) {
  const { columns } = data;
  const all = [
    ...Object.values(columns.todo).flat(),
    ...Object.values(columns.doing).flat(),
    ...columns.review,
    ...columns.done,
  ];
  return all.find((task) => task.id === taskId) || null;
}
