// 관리자: 사용자 관리(관리자 지정·사용 중지·비밀번호 초기화), 교실 이름·담당자 바꾸기·없애기.
// (새 교실은 로비의 프로젝트 추가로 만든다)

import { act, api, byId, el, initTopbar, showError, wireDialogCloses } from "./api.js";

const $ = byId;
const state = { users: [], projects: [], editing: null, resetting: null };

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

async function load() {
  const [{ users }, { projects }] = await Promise.all([api("/api/admin/users"), api("/api/admin/projects")]);
  state.users = users;
  state.projects = projects;
  $("user-rows").replaceChildren(...users.map(userRow));
  $("project-list").replaceChildren(...(projects.length ? projects.map(projectItem)
    : [el("li", { class: "hint", text: "아직 교실이 없어요." })]));
}

function wire() {
  wireDialogCloses();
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
