// 담당자 관리: 초대 코드(만들기·복사·끄기), 참여자 내보내기, 스프린트 만들기·종료일 바꾸기, 교실 없애기.
// 참여는 담당자가 만든 초대 코드로만 한다 (예전의 참여 요청·승인은 없앴다). 코드는 담당자·관리자만 본다.

import { act, api, askConfirm, byId, el, initTopbar, showError, toast } from "./api.js";

const projectId = Number(document.body.dataset.projectId);
const $ = byId;
const errorBox = () => $("manage-error");

function nextDay(isoDate) {
  const date = new Date(`${isoDate}T00:00:00`);
  date.setDate(date.getDate() + 1);
  return date.toLocaleDateString("sv-SE");
}

function run(action, message) {
  return act(action, { message, errorTarget: errorBox(), reload: load });
}

// --- 초대 코드 --------------------------------------------------------------------------------
const inviteUrl = `/api/projects/${projectId}/invite`;
let inviteCode = null;

function renderInvite(code) {
  inviteCode = code;
  $("invite-code").textContent = code || "코드 없음";
  $("invite-code").classList.toggle("is-off", !code);
  $("invite-hint").textContent = code
    ? "이 코드를 받은 사람은 복도의 '프로젝트 참여'에 넣으면 바로 이 교실 참여자가 돼요."
    : "지금은 코드로 들어올 수 없어요. '새 코드 만들기'를 눌러 코드를 만드세요.";
  $("invite-copy").hidden = !code;
  $("invite-link-copy").hidden = !code;
  $("invite-off").hidden = !code;
}

async function newInvite() {
  if (inviteCode) {
    const yes = await askConfirm({ title: "새 코드 만들기", message: "새 초대 코드를 만들까요?",
      hint: `지금 코드 ${inviteCode} 는 더 쓸 수 없어요. 이미 참여한 사람은 그대로예요.`, ok: "새로 만들기" });
    if (!yes) return;
  }
  run(async () => renderInvite((await api(inviteUrl, { method: "POST", body: {} })).code),
    "새 초대 코드를 만들었어요.");
}

function clearInvite() {
  run(async () => renderInvite((await api(inviteUrl, { method: "DELETE", body: {} })).code),
    "초대 코드를 껐어요. 이제 코드로 들어올 수 없어요.");
}

// 복사는 HTTPS(터널)·localhost 에서만 된다. 안 되면 코드를 직접 적게 알린다
async function copyText(text, done) {
  try {
    await navigator.clipboard.writeText(text);
    toast(done);
  } catch {
    toast("복사하지 못했어요. 코드를 직접 적어 주세요.");
  }
}

const copyInvite = () => copyText(inviteCode, "초대 코드를 복사했어요.");
// 초대 링크 (F33): 연 사람은 확인 화면에서 '참여하기'를 눌러야 참여한다
const copyInviteLink = () => copyText(`${window.location.origin}/join/${inviteCode}`,
  "초대 링크를 복사했어요. 받은 사람이 열면 참여할지 물어봐요.");

function removeMember(member) {
  return run(() => api(`/api/projects/${projectId}/members/${member.id}/remove`, { method: "POST", body: {} }),
    "내보냈어요.");
}

function memberItem(member) {
  return el("li", {},
    el("strong", { text: member.name }),
    member.role === "owner" ? el("span", { class: "badge", text: "담당자" }) : null,
    el("span", { class: "spacer" }),
    member.role === "owner" ? null : el("button", { class: "btn btn-small btn-danger", type: "button",
      text: "내보내기", onclick: async () => {
        const yes = await askConfirm({ title: "내보내기", message: `${member.name} 님을 이 교실에서 내보낼까요?`,
          hint: "초대 코드를 다시 받으면 또 들어올 수 있어요.", ok: "내보내기", danger: true });
        if (yes) removeMember(member);
      } }));
}

// 종료일은 마지막 스프린트만 바꾼다 (서버와 같은 규칙 end_editable, 9차 F98). 다음 스프린트를 미리 만든
// 앞 스프린트에는 칸 대신 까닭을 쓰고, 저장 실패 글은 그 줄 바로 아래에 띄운다
const END_LOCKED_HINT = "다음 스프린트가 있어 날짜를 바꿀 수 없어요.";

function sprintItem(sprint) {
  const item = el("li", {}, el("strong", { text: `스프린트 ${sprint.number}` }),
    el("span", { text: `${sprint.start_date} ~ ${sprint.end_date}` }),
    el("span", { class: "badge", text: sprint.dday }));
  if (!sprint.end_editable) {
    item.append(el("span", { class: "hint", text: END_LOCKED_HINT }));
    return item;
  }
  const input = el("input", { type: "date", value: sprint.end_date, "aria-label": "종료일 바꾸기",
    min: sprint.start_date });
  const error = el("p", { class: "error-text", role: "alert" });
  item.append(input, el("button", { class: "btn btn-small", type: "button", text: "종료일 저장",
    onclick: () => act(() => api(`/api/sprints/${sprint.id}`, { method: "PATCH",
      body: { end_date: input.value } }), { message: "종료일을 바꿨어요.", errorTarget: error, reload: load }) }),
  error);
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
  const [invite, members, board] = await Promise.all([
    api(inviteUrl),
    api(`/api/projects/${projectId}/members`),
    api(`/api/projects/${projectId}/board`),
  ]);
  renderInvite(invite.code);
  $("member-list").replaceChildren(...members.members.map(memberItem));
  $("sprint-list").replaceChildren(...(board.sprints.length ? board.sprints.map(sprintItem)
    : [el("li", { class: "hint", text: "아직 스프린트가 없어요." })]));
  renderSprintForm(board.sprints);
}

$("sprint-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const body = { end_date: $("sprint-end").value, carry_over: $("sprint-carry").checked };
  if (!$("start-field").hidden) body.start_date = $("sprint-start").value;
  run(() => api(`/api/projects/${projectId}/sprints`, { method: "POST", body }), "새 스프린트를 만들었어요.");
});

// 실수로 지우지 않게 교실 이름을 그대로 적어야 한다 (서버도 같은지 다시 본다)
async function deleteRoom(event) {
  const { name } = event.currentTarget.dataset;
  const typed = window.prompt(`없애려면 교실 이름 '${name}' 을(를) 그대로 적어 주세요. 되돌릴 수 없어요.`);
  if (typed === null) return;
  try {
    await api(`/api/projects/${projectId}`, { method: "DELETE", body: { confirm_name: typed } });
    window.location.href = "/";
  } catch (error) {
    showError(errorBox(), error);
  }
}

$("delete-room").addEventListener("click", deleteRoom);
$("invite-new").addEventListener("click", newInvite);
$("invite-off").addEventListener("click", clearInvite);
$("invite-copy").addEventListener("click", copyInvite);
$("invite-link-copy").addEventListener("click", copyInviteLink);
initTopbar();
load().catch((error) => showError(errorBox(), error));
