// 관리자: 사용자 관리(관리자 지정·사용 중지·비밀번호 초기화), 교실 이름·담당자 바꾸기·없애기, 공지사항(F31).
// (새 교실은 로비의 프로젝트 추가로 만든다)

import { act, api, askConfirm, byId, el, formatTime, initTopbar, showError, wireDialogCloses } from "./api.js";

const $ = byId;
const state = { users: [], projects: [], editing: null, resetting: null, notice: null };

function run(action, message, errorTarget = $("admin-error")) {
  return act(action, { message, errorTarget, reload: load });
}

function userOptions(selectedIds) {
  return state.users.filter((user) => user.is_active).map((user) => el("option", {
    value: user.id, text: `${user.name} (${user.login_id})`, selected: selectedIds.includes(user.id) }));
}

function selectedIds(select) {
  return [...select.selectedOptions].map((option) => Number(option.value));
}

function toggle(user, field, label) {
  return el("label", { class: "check" }, el("input", { type: "checkbox", checked: user[field],
    "aria-label": `${user.name} ${label}`,
    onchange: (event) => run(() => api(`/api/admin/users/${user.id}`, { method: "PATCH",
      body: { [field]: event.target.checked } }), "바꿨어요.") }));
}

function userRow(user) {
  return el("tr", {},
    el("td", { text: user.name }), el("td", { text: user.login_id }),
    el("td", {}, toggle(user, "is_admin", "관리자")),
    el("td", {}, toggle(user, "is_active", "사용")),
    el("td", {}, el("button", { class: "btn btn-small", type: "button", text: "초기화",
      onclick: () => openReset(user) })));
}

function deleteProject(project) {
  const typed = window.prompt(`없애려면 교실 이름 '${project.name}' 을(를) 그대로 적어 주세요. 되돌릴 수 없어요.`);
  if (typed === null) return;
  run(() => api(`/api/projects/${project.id}`, { method: "DELETE", body: { confirm_name: typed } }),
    "교실을 없앴어요.");
}

function projectItem(project) {
  return el("li", {},
    el("strong", { text: project.name }),
    el("span", { class: "hint", text: `담당 ${project.owners.map((owner) => owner.name).join(", ")}` }),
    el("span", { class: "spacer" }),
    el("button", { class: "btn btn-small", type: "button", text: "설정", onclick: () => openOwners(project) }),
    el("button", { class: "btn btn-small btn-danger", type: "button", text: "없애기",
      onclick: () => deleteProject(project) }));
}

function openOwners(project) {
  state.editing = project;
  $("edit-name").value = project.name;
  $("edit-owners").replaceChildren(...userOptions(project.owners.map((owner) => owner.id)));
  $("owner-error").textContent = "";
  $("owner-dialog").showModal();
}

function openReset(user) {
  state.resetting = user;
  $("reset-who").textContent = `${user.name} (${user.login_id})`;
  $("reset-password").value = "";
  $("reset-error").textContent = "";
  $("reset-dialog").showModal();
}

// --- 공지사항 (F31) -----------------------------------------------------------------------------
function editNotice(notice) {
  state.notice = notice;
  $("notice-title-input").value = notice ? notice.title : "";
  $("notice-body-input").value = notice ? notice.body : "";
  $("notice-submit").textContent = notice ? "고친 내용 저장" : "공지 쓰기";
  $("notice-cancel").hidden = !notice;
  $("notice-error").textContent = "";
  if (notice) $("notice-title-input").focus();
}

async function removeNotice(notice) {
  const yes = await askConfirm({ title: "공지 내리기", message: `'${notice.title}' 공지를 내릴까요?`,
    hint: "모두의 공지 목록에서 빠져요.", ok: "내리기", danger: true });
  if (yes) run(() => api(`/api/admin/notices/${notice.id}`, { method: "DELETE" }), "공지를 내렸어요.");
}

function noticeRow(notice) {
  return el("li", {},
    el("strong", { text: notice.title }),
    el("span", { class: "hint", text: formatTime(notice.created_at) }),
    el("span", { class: "spacer" }),
    el("button", { class: "btn btn-small", type: "button", text: "고치기", onclick: () => editNotice(notice) }),
    el("button", { class: "btn btn-small btn-danger", type: "button", text: "내리기",
      onclick: () => removeNotice(notice) }));
}

async function saveNotice(event) {
  event.preventDefault();
  const body = { title: $("notice-title-input").value, body: $("notice-body-input").value };
  const editing = state.notice;
  const done = await run(() => (editing
    ? api(`/api/admin/notices/${editing.id}`, { method: "PATCH", body })
    : api("/api/admin/notices", { method: "POST", body })), editing ? "공지를 고쳤어요." : "공지를 올렸어요.",
  $("notice-error"));
  if (done) editNotice(null);
}

async function load() {
  const [{ users }, { projects }, { notices }] = await Promise.all([
    api("/api/admin/users"), api("/api/admin/projects"), api("/api/notices")]);
  $("notice-admin-list").replaceChildren(...(notices.length ? notices.map(noticeRow)
    : [el("li", { class: "hint", text: "아직 공지가 없어요." })]));
  state.users = users;
  state.projects = projects;
  $("user-rows").replaceChildren(...users.map(userRow));
  $("project-list").replaceChildren(...(projects.length ? projects.map(projectItem)
    : [el("li", { class: "hint", text: "아직 교실이 없어요." })]));
}

function wire() {
  wireDialogCloses();
  $("notice-form").addEventListener("submit", saveNotice);
  $("notice-cancel").addEventListener("click", () => editNotice(null));
  $("owner-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const done = await run(() => api(`/api/admin/projects/${state.editing.id}`, { method: "PATCH", body: {
      name: $("edit-name").value, owner_ids: selectedIds($("edit-owners")) } }), "저장했어요.", $("owner-error"));
    if (done) $("owner-dialog").close();
  });
  $("reset-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const done = await run(() => api(`/api/admin/users/${state.resetting.id}`, { method: "PATCH",
      body: { new_password: $("reset-password").value } }), "비밀번호를 바꿨어요.", $("reset-error"));
    if (done) $("reset-dialog").close();
  });
}

initTopbar();
wire();
load().catch((error) => showError($("admin-error"), error));
