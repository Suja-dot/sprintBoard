// 관리자: 사용자 관리(관리자 지정·사용 중지·비밀번호 초기화), 프로젝트 방 만들기·담당자 지정.

import { api, el, initTopbar, showError, toast } from "./api.js";

const $ = (id) => document.getElementById(id);
const state = { users: [], projects: [], editing: null, resetting: null };

async function act(action, message, errorTarget = $("admin-error")) {
  errorTarget.textContent = "";
  try {
    await action();
    if (message) toast(message);
    await load();
    return true;
  } catch (error) {
    showError(errorTarget, error);
    return false;
  }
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
    onchange: (event) => act(() => api(`/api/admin/users/${user.id}`, { method: "PATCH",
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

function projectItem(project) {
  const theme = project.room_theme === "classroom" ? "교실" : "사무실";
  return el("li", {},
    el("strong", { text: project.name }),
    el("span", { class: "hint", text: `${theme} · 담당 ${project.owners.map((owner) => owner.name).join(", ")}` }),
    el("span", { class: "spacer" }),
    el("button", { class: "btn btn-small", type: "button", text: "설정", onclick: () => openOwners(project) }));
}

function openOwners(project) {
  state.editing = project;
  $("edit-name").value = project.name;
  $("edit-theme").value = project.room_theme;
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
    : [el("li", { class: "hint", text: "아직 방이 없어요." })]));
  const owners = $("project-owners");
  const keep = selectedIds(owners);
  owners.replaceChildren(...userOptions(keep));
}

function wire() {
  document.querySelectorAll("dialog [data-close]").forEach((button) =>
    button.addEventListener("click", () => button.closest("dialog").close()));
  $("project-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const done = await act(() => api("/api/admin/projects", { method: "POST", body: {
      name: $("project-name").value, room_theme: $("project-theme").value,
      owner_ids: selectedIds($("project-owners")) } }), "방을 만들었어요.");
    if (done) event.target.reset();
  });
  $("owner-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const done = await act(() => api(`/api/admin/projects/${state.editing.id}`, { method: "PATCH", body: {
      name: $("edit-name").value, room_theme: $("edit-theme").value,
      owner_ids: selectedIds($("edit-owners")) } }), "저장했어요.", $("owner-error"));
    if (done) $("owner-dialog").close();
  });
  $("reset-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const done = await act(() => api(`/api/admin/users/${state.resetting.id}`, { method: "PATCH",
      body: { new_password: $("reset-password").value } }), "비밀번호를 바꿨어요.", $("reset-error"));
    if (done) $("reset-dialog").close();
  });
}

initTopbar();
wire();
load().catch((error) => showError($("admin-error"), error));
