// 위 막대의 쪽지(F27)·공지사항(F31) 단추와 창. 15초마다(탭이 보일 때만) 안 읽은 쪽지 수와 새 공지를 묻는다.
// 쪽지 글은 사람이 쓴 글이라 언제나 textContent 로 넣는다.

import { api, askConfirm, byId, el, formatTime, showError, toast } from "./api.js";

const $ = byId;
const POLL_MS = 15000;
const MAX_NOTE = 200;
const PAGE_SIZE = 30;  // notes.PAGE_SIZE 와 같게: 이만큼 왔으면 더 있을 수 있다
const BOX_LABELS = { inbox: "받은 쪽지가 없어요.", sent: "보낸 쪽지가 없어요." };
const state = { box: "inbox", notes: [], lastId: null, unread: null, faces: new Map(), people: [], to: null };

// --- 위 막대 단추 ------------------------------------------------------------------------------
function showUnread(unread) {
  const badge = $("notes-count");
  badge.textContent = unread > 99 ? "99+" : String(unread);
  badge.hidden = unread === 0;
  $("notes-sr").textContent = unread ? ` 안 읽은 쪽지 ${unread}개` : "";
  // 처음 받은 수보다 늘었을 때만 알린다 (페이지를 열 때마다 알리지 않게)
  if (state.unread !== null && unread > state.unread) {
    const button = $("notes-btn");
    button.classList.remove("ringing");
    void button.offsetWidth;  // 이어서 또 와도 처음부터 다시 흔들리게
    button.classList.add("ringing");
    toast("쪽지가 왔어요");
  }
  state.unread = unread;
}

function showNoticeDot(hasNew) {
  $("notices-dot").hidden = !hasNew;
  $("notices-sr").textContent = hasNew ? " 새 공지 있음" : "";
}

async function checkUnread() {
  if (document.hidden) return;
  try {
    const { unread, notices } = await api("/api/notes/unread");
    showUnread(unread);
    showNoticeDot(notices);
  } catch {
    // 잠깐 끊긴 것은 다음 차례에 다시 묻는다 (로그인 풀림은 api() 가 로그인 화면으로 보낸다)
  }
}

// --- 쪽지 목록 ---------------------------------------------------------------------------------
function face(userId) {
  const character = state.faces.get(userId);
  if (!character) return el("span", { class: "note-face blank", "aria-hidden": "true" });
  const slot = el("span", { class: "note-face", "aria-hidden": "true" });
  import("./character.js").then(({ miniAvatar }) => slot.replaceChildren(miniAvatar(character)));
  return slot;
}

// 보낸 사람이 지금 쪽지를 쓸 수 있는 사람일 때만 답장 단추를 단다
// (관리자나 반을 떠난 사람에게 답장하면 서버가 막는다)
function canReply(note) {
  return !note.mine && state.people.some((person) => person.id === note.from.id);
}

function noteCard(note) {
  const other = note.mine ? note.to : note.from;
  const unread = !note.mine && !note.read;
  const actions = [
    !canReply(note) ? null : el("button", { class: "btn btn-small", type: "button", text: "답장",
      onclick: () => openWrite(note.from.id) }),
    el("button", { class: "btn btn-small", type: "button", text: "지우기", onclick: () => hideNote(note) }),
  ];
  return el("li", { class: `note-card${unread ? " unread" : ""}`, dataset: { noteId: note.id } },
    el("button", { class: "note-open", type: "button", "aria-label": `${unread ? "안 읽은 쪽지, " : ""}${note.mine ? "받는 사람" : "보낸 사람"} ${other.name}`,
      onclick: () => markRead(note) },
    face(other.id),
    el("span", { class: "note-who", text: `${note.mine ? "→ " : ""}${other.name}` }),
    el("time", { class: "note-time", datetime: note.created_at, text: formatTime(note.created_at) }),
    unread ? el("span", { class: "note-new", text: "새" }) : null),
    el("p", { class: "note-body", text: note.body }),
    el("div", { class: "note-actions" }, ...actions));
}

function renderNotes() {
  $("notes-list").replaceChildren(...state.notes.map(noteCard));
  const empty = $("notes-empty");
  empty.hidden = state.notes.length > 0;
  empty.textContent = BOX_LABELS[state.box];
}

async function loadNotes(more = false) {
  const box = state.box;
  const before = more && state.lastId ? `&before=${state.lastId}` : "";
  try {
    const { notes } = await api(`/api/notes?box=${box}${before}`);
    if (box !== state.box) return;  // 응답을 기다리는 사이 다른 탭으로 옮겼으면 버린다
    state.notes = more ? state.notes.concat(notes) : notes;
    state.lastId = notes.length ? notes[notes.length - 1].id : state.lastId;
    $("notes-more").hidden = notes.length < PAGE_SIZE;
    renderNotes();
  } catch (error) {
    toast(error.message || "쪽지를 불러오지 못했어요.");
  }
}

async function markRead(note) {
  if (note.mine || note.read) return;
  try {
    const { note: updated } = await api(`/api/notes/${note.id}/read`, { method: "POST" });
    Object.assign(note, updated);
    renderNotes();
    checkUnread();
  } catch (error) {
    toast(error.message || "쪽지를 읽음으로 바꾸지 못했어요.");
  }
}

async function hideNote(note) {
  const yes = await askConfirm({ title: "쪽지 지우기", message: "이 쪽지를 내 쪽지함에서 지울까요?",
    hint: "상대 쪽지함에서는 지워지지 않아요.", ok: "지우기", danger: true });
  if (!yes) return;
  try {
    await api(`/api/notes/${note.id}`, { method: "DELETE" });
    state.notes = state.notes.filter((item) => item.id !== note.id);
    renderNotes();
    checkUnread();
  } catch (error) {
    toast(error.message || "쪽지를 지우지 못했어요.");
  }
}

// --- 쓰기 --------------------------------------------------------------------------------------
function renderPeople() {
  $("note-people-empty").hidden = state.people.length > 0;
  $("note-people").replaceChildren(...state.people.map((person) => el("button", {
    class: "note-person", type: "button", "aria-pressed": person.id === state.to ? "true" : "false",
    onclick: () => {
      state.to = person.id;
      renderPeople();
    },
  }, face(person.id), el("span", { text: person.name }))));
}

function showLeft() {
  $("note-left").textContent = `${MAX_NOTE - $("note-body").value.length}자 남았어요`;
}

async function loadPeople() {
  const { recipients } = await api("/api/notes/recipients");
  state.people = recipients;
  for (const person of recipients) state.faces.set(person.id, person.character);
}

function openWrite(toId = null) {
  state.to = toId;
  selectTab("write");
  $("note-error").textContent = "";
  renderPeople();
  $("note-body").focus();
}

async function sendNote(event) {
  event.preventDefault();
  $("note-error").textContent = "";
  if (!state.to) {
    $("note-error").textContent = "받는 사람을 골라 주세요.";
    return;
  }
  try {
    await api("/api/notes", { method: "POST", body: { to: state.to, body: $("note-body").value } });
    $("note-body").value = "";
    showLeft();
    toast("쪽지를 보냈어요.");
    selectTab("sent");
  } catch (error) {
    showError($("note-error"), error);
  }
}

// --- 창과 탭 -----------------------------------------------------------------------------------
function selectTab(box) {
  document.querySelectorAll("#notes-dialog [data-box]").forEach((tab) =>
    tab.setAttribute("aria-selected", tab.dataset.box === box ? "true" : "false"));
  const writing = box === "write";
  $("notes-panel").hidden = writing;
  $("note-form").hidden = !writing;
  if (writing) return;
  state.box = box;
  state.lastId = null;
  loadNotes();
}

async function openNotes() {
  $("notes-dialog").showModal();
  selectTab("inbox");
  try {
    await loadPeople();
    renderNotes();  // 얼굴을 받은 뒤 한 번 더 그린다
  } catch {
    // 받는 사람 목록이 없어도 쪽지는 읽을 수 있다
  }
}

// --- 공지사항 ----------------------------------------------------------------------------------
function noticeItem(notice) {
  const bodyId = `notice-body-${notice.id}`;
  const body = el("p", { class: "notice-body", id: bodyId, text: notice.body, hidden: true });
  const toggle = el("button", { class: "notice-head", type: "button", "aria-expanded": "false", "aria-controls": bodyId,
    onclick: () => {
      const open = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      body.hidden = !open;
    } },
  el("span", { class: "notice-title", text: notice.title }),
  el("time", { class: "notice-date", datetime: notice.created_at, text: formatTime(notice.created_at) }));
  return el("li", { class: "notice-item" }, toggle, body);
}

async function openNotices() {
  $("notices-dialog").showModal();
  try {
    const { notices } = await api("/api/notices");
    $("notices-list").replaceChildren(...notices.map(noticeItem));
    $("notices-empty").hidden = notices.length > 0;
    const first = $("notices-list").querySelector(".notice-head");
    first?.click();  // 가장 새 공지는 펼쳐 둔다
    showNoticeDot(false);
  } catch (error) {
    toast(error.message || "공지를 불러오지 못했어요.");
  }
}

export function initNotes() {
  $("notes-btn").addEventListener("click", openNotes);
  $("notices-btn").addEventListener("click", openNotices);
  $("notes-btn").addEventListener("animationend", () => $("notes-btn").classList.remove("ringing"));
  document.querySelectorAll("#notes-dialog [data-box]").forEach((tab) =>
    tab.addEventListener("click", () => (tab.dataset.box === "write" ? openWrite(state.to) : selectTab(tab.dataset.box))));
  $("notes-more").addEventListener("click", () => loadNotes(true));
  $("note-form").addEventListener("submit", sendNote);
  $("note-body").addEventListener("input", showLeft);
  for (const id of ["notes-dialog", "notices-dialog"]) {
    $(id).querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click", () => $(id).close()));
  }
  checkUnread();
  setInterval(checkUnread, POLL_MS);
  document.addEventListener("visibilitychange", checkUnread);
}
