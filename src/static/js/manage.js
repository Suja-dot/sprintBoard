// 담당자 관리: 참여 요청 승인·거절, 참여자 내보내기, 스프린트 만들기·종료일 바꾸기.

import { api, el, initTopbar, showError, toast } from "./api.js";

const projectId = Number(document.body.dataset.projectId);
const $ = (id) => document.getElementById(id);
const errorBox = () => $("manage-error");

function nextDay(isoDate) {
  const date = new Date(`${isoDate}T00:00:00`);
  date.setDate(date.getDate() + 1);
  return date.toLocaleDateString("sv-SE");
}

async function act(action, message) {
  errorBox().textContent = "";
  try {
    await action();
    if (message) toast(message);
    await load();
  } catch (error) {
    showError(errorBox(), error);
  }
}

function decide(member, decision, message) {
  return act(() => api(`/api/projects/${projectId}/members`, { method: "POST",
    body: { user_id: member.id, decision } }), message);
}

function pendingItem(member) {
  return el("li", {},
    el("strong", { text: member.name }),
    el("span", { class: "spacer" }),
    el("button", { class: "btn btn-small btn-mint", type: "button", text: "승인",
      onclick: () => decide(member, "approve", `${member.name} 님을 들였어요.`) }),
    el("button", { class: "btn btn-small", type: "button", text: "거절",
      onclick: () => decide(member, "reject", "거절했어요.") }));
}

function memberItem(member) {
  return el("li", {},
    el("strong", { text: member.name }),
    member.role === "owner" ? el("span", { class: "badge", text: "담당자" }) : null,
    el("span", { class: "spacer" }),
    member.role === "owner" ? null : el("button", { class: "btn btn-small btn-danger", type: "button",
      text: "내보내기", onclick: () => {
        if (window.confirm(`${member.name} 님을 이 방에서 내보낼까요?`)) decide(member, "remove", "내보냈어요.");
      } }));
}

function sprintItem(sprint) {
  const item = el("li", {}, el("strong", { text: `스프린트 ${sprint.number}` }),
    el("span", { text: `${sprint.start_date} ~ ${sprint.end_date}` }),
    el("span", { class: "badge", text: sprint.dday }));
  if (sprint.editable) {
    const input = el("input", { type: "date", value: sprint.end_date, "aria-label": "종료일 바꾸기",
      min: sprint.start_date });
    item.append(input, el("button", { class: "btn btn-small", type: "button", text: "종료일 저장",
      onclick: () => act(() => api(`/api/sprints/${sprint.id}`, { method: "PATCH",
        body: { end_date: input.value } }), "종료일을 바꿨어요.") }));
  }
  return item;
}

function renderSprintForm(sprints) {
  const last = sprints[sprints.length - 1];
  $("start-field").hidden = Boolean(last);
  $("carry-field").hidden = !last;
  $("start-auto").hidden = !last;
  if (last) {
    const start = nextDay(last.end_date);
    $("start-auto").textContent = `시작일은 이전 스프린트 다음날인 ${start} 로 정해져요.`;
    $("sprint-end").min = start;
  }
}

async function load() {
  const [pending, members, board] = await Promise.all([
    api(`/api/projects/${projectId}/members?status=pending`),
    api(`/api/projects/${projectId}/members`),
    api(`/api/projects/${projectId}/board`),
  ]);
  $("pending-list").replaceChildren(...(pending.members.length ? pending.members.map(pendingItem)
    : [el("li", { class: "hint", text: "기다리는 요청이 없어요." })]));
  $("member-list").replaceChildren(...members.members.map(memberItem));
  $("sprint-list").replaceChildren(...(board.sprints.length ? board.sprints.map(sprintItem)
    : [el("li", { class: "hint", text: "아직 스프린트가 없어요." })]));
  renderSprintForm(board.sprints);
}

$("sprint-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const body = { end_date: $("sprint-end").value, carry_over: $("sprint-carry").checked };
  if (!$("start-field").hidden) body.start_date = $("sprint-start").value;
  act(() => api(`/api/projects/${projectId}/sprints`, { method: "POST", body }), "새 스프린트를 만들었어요.");
});

initTopbar();
load().catch((error) => showError(errorBox(), error));
