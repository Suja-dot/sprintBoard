// 포스트잇 자세히 보기: 정보(붙인 뒤 며칠째인지 +N Day), 교실 담당자가 담당자 지정하기, 댓글.
// 제목·설명은 그 글자를 눌러 그 자리에서 고친다(Enter·바깥 누르기로 저장, Esc 는 그만두기).
// 이력은 X 옆 시계 단추로 따로 연다. 상태는 보드에서 끌어서만 바꾸고(이 창에는 상태 단추가 없다),
// 버리기도 쓰레기통으로 끌어서 한다. 이력에는 옮김(칸 이동)을 싣지 않는다 — 붙임·고침·버림·되살림·이월만.

import { api, byId, el, formatTime, showError, toast } from "./api.js";
import { findTask, PRIORITY_LABELS, STATUS_LABELS } from "./board.js";
import { miniAvatar } from "./character.js";

const $ = byId;
const ACTION_LABELS = { create: "붙임", edit: "고침", discard: "버림", restore: "되살림", carry: "이월" };
const DAY_MS = 24 * 60 * 60 * 1000;
const EDIT_HINT = "눌러서 고치기";

// 붙인 날부터 오늘까지 지난 날 수. 달력 날짜로 센다(어제 밤에 붙였어도 오늘은 +1 Day)
export function daysSince(iso, now = new Date()) {
  const start = new Date(iso);
  const day = (date) => Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
  return Math.max(0, Math.round((day(now) - day(start)) / DAY_MS));
}

function metaRow(term, value) {
  const empty = value === null || value === undefined || value === "";
  return [el("dt", { text: term }), el("dd", {}, empty ? "—" : value)];
}

function historyLine(entry) {
  const parts = [`${entry.actor} · ${ACTION_LABELS[entry.action] || entry.action}`];
  if (entry.detail) parts.push(`“${entry.detail}”`);
  return el("li", {}, el("time", { text: formatTime(entry.at) }), parts.join(" · "));
}

export function initTaskDetail({ getData, editable, reload, reloadWithMessage }) {
  const shown = { taskId: null, comments: 0 };  // 열어 둔 할 일과 그때 그린 댓글 수
  const editing = { field: null, input: null };  // 지금 고치는 칸 ("title" | "description")

  const currentTask = () => findTask(getData(), shown.taskId);
  const member = (id) => getData().members.find((person) => person.id === id);
  const canEditText = (task) => editable() && !task.carried_to;

  // 고칠 수 있으면 글자를 단추로 감싼다. 누르면 그 자리에 입력칸이 열린다
  function editableText(task, field, text, empty) {
    if (!canEditText(task)) return text || empty;
    return el("button", { class: text ? "inline-edit" : "inline-edit is-empty", type: "button", title: EDIT_HINT,
      text: text || empty, onclick: () => startEdit(field) });
  }

  function fillTitle(task) {
    if (editing.field === "title") return;
    $("task-dialog-title").replaceChildren(editableText(task, "title", task.title, ""));
  }

  function fillMeta(task) {
    fillTitle(task);
    if (editing.field === "description") return;  // 설명을 고치는 동안은 그대로 둔다
    const days = daysSince(task.created_at);
    $("task-meta").replaceChildren(
      ...metaRow("상태", STATUS_LABELS[task.status]),
      ...metaRow("요청", task.requester.kind === "all" ? "ALL (회의록)" : task.requester.name),
      ...metaRow("우선순위", PRIORITY_LABELS[task.priority]),
      ...metaRow(task.status === "done" ? "담당" : "하는 사람", task.assignee?.name),
      el("dt", { text: "설명" }),
      el("dd", { class: "detail-desc", id: "task-desc" }, editableText(task, "description", task.description, "—")),
      ...(task.status === "done" ? [...metaRow("결과", task.result), ...metaRow("완료한 사람", task.completed_by?.name)] : []),
      ...metaRow("붙인 사람", el("span", {},
        `${task.created_by?.name || ""} · ${formatTime(task.created_at)} `,
        el("span", { class: "age-tag", title: `붙인 지 ${days}일째`, text: `+${days} Day` }))));
  }

  function startEdit(field) {
    const task = currentTask();
    if (!task || editing.field || !canEditText(task)) return;
    const isTitle = field === "title";
    const input = isTitle
      ? el("input", { class: "inline-input", type: "text", maxlength: 100, "aria-label": "제목" })
      : el("textarea", { class: "inline-input", maxlength: 1000, rows: 4, "aria-label": "설명" });
    input.value = isTitle ? task.title : task.description;
    editing.field = field;
    editing.input = input;
    $("task-error").textContent = "";
    $(isTitle ? "task-dialog-title" : "task-desc").replaceChildren(input);
    input.addEventListener("keydown", (event) => {
      if (event.isComposing) return;  // 한글 조합 중 Enter 는 글자 확정
      if (event.key === "Escape") {
        event.preventDefault();  // 창은 닫지 않고 고치기만 그만둔다
        event.stopPropagation();
        finishEdit(input, false, true);
      } else if (event.key === "Enter" && (isTitle || event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        finishEdit(input, true, true);
      }
    });
    input.addEventListener("blur", () => finishEdit(input, true, false));
    input.focus();
    input.select();
  }

  async function finishEdit(input, save, keyboard) {
    if (editing.input !== input) return;  // 이미 끝냈다 (Enter 뒤 blur 등)
    const field = editing.field;
    editing.field = null;
    editing.input = null;
    const task = currentTask();
    if (!task) return;
    const value = field === "title" ? input.value.trim() : input.value;
    const before = field === "title" ? task.title : task.description;
    if (save && value !== before) {
      try {
        await api(`/api/tasks/${task.id}`, { method: "PATCH", body: {
          title: field === "title" ? value : task.title,
          description: field === "description" ? value : task.description,
          version: task.version } });
        await reload();
      } catch (error) {
        showError($("task-error"), error);
      }
    }
    const latest = currentTask();
    if (!latest) return;
    fillMeta(latest);
    if (keyboard) $(field === "title" ? "task-dialog-title" : "task-desc")?.querySelector("button")?.focus();
  }

  // 교실 담당자는 해야할일·진행중인 일의 담당자를 지정한다 (그 사람 진행중 줄로 옮겨진다)
  function fillAssign(task) {
    const data = getData();
    const canAssign = editable() && data.can_manage && !task.carried_to && task.status !== "done";
    $("task-assign-fields").hidden = !canAssign;
    if (!canAssign) return;
    const current = task.status === "doing" ? task.assignee?.id : null;
    $("task-assign").replaceChildren(...data.members.map((person) => el("button", {
      class: "assign-pick", type: "button", "aria-pressed": person.id === current ? "true" : "false",
      onclick: () => assign(person.id) },
    miniAvatar(person.character, person.name), el("span", { text: person.name }))));
  }

  function commentItem(comment, canWrite) {
    const person = member(comment.author.id);
    return el("li", { class: comment.mine ? "comment mine" : "comment" },
      el("div", { class: "comment-head" },
        person ? miniAvatar(person.character, comment.author.name) : null,
        el("strong", { text: comment.author.name }),
        el("time", { text: formatTime(comment.created_at) }),
        canWrite && comment.removable ? el("button", { class: "comment-remove", type: "button", text: "지우기",
          "aria-label": `${comment.author.name} 님 댓글 지우기`, onclick: () => removeComment(comment) }) : null),
      el("p", { class: "comment-body", text: comment.body }));
  }

  // 댓글을 쓸 수 없고 달린 댓글도 없으면 댓글 칸을 통째로 숨긴다
  function showComments(task, count) {
    const canWrite = editable() && !task.carried_to && !task.discarded_at;
    $("comment-form").hidden = !canWrite;
    $("task-comments-box").hidden = !canWrite && count === 0;
    $("task-comments").hidden = count === 0;
    return canWrite;
  }

  async function loadComments(task) {
    const { comments } = await api(`/api/tasks/${task.id}/comments`);
    if (shown.taskId !== task.id) return;  // 기다리는 사이 다른 할 일을 열었다
    shown.comments = comments.length;
    const canWrite = showComments(task, comments.length);
    $("task-comments").replaceChildren(...comments.map((comment) => commentItem(comment, canWrite)));
  }

  async function openHistory() {
    const task = currentTask();
    if (!task) return;
    $("history-error").textContent = "";
    $("task-history").replaceChildren();
    $("history-dialog").showModal();
    try {
      const { history } = await api(`/api/tasks/${task.id}/history`);
      if (shown.taskId !== task.id) return;
      $("task-history").replaceChildren(...history.filter((entry) => entry.action !== "move").reverse().map(historyLine));
    } catch (error) {
      showError($("history-error"), error);
    }
  }

  async function open(taskId) {
    const task = findTask(getData(), taskId);
    if (!task) return;
    shown.taskId = taskId;
    shown.comments = task.comment_count;
    editing.field = null;
    editing.input = null;
    fillMeta(task);
    fillAssign(task);
    $("task-error").textContent = "";
    $("comment-body").value = "";
    $("task-comments").replaceChildren();
    showComments(task, task.comment_count);
    $("task-dialog").showModal();
    try {
      await loadComments(task);
    } catch (error) {
      showError($("task-error"), error);
    }
  }

  // 보드를 새로 받았을 때: 열어 둔 할 일의 정보를 고치고, 누가 댓글을 달거나 지웠으면 댓글도 다시 받는다
  async function refresh() {
    if (!$("task-dialog").open) return;
    const task = currentTask();
    if (!task) return;
    fillMeta(task);
    fillAssign(task);
    if (task.comment_count !== shown.comments) await loadComments(task).catch(() => {});
  }

  async function assign(assigneeId) {
    const task = currentTask();
    if (!task) return;
    $("task-error").textContent = "";
    if (task.status === "doing" && task.assignee?.id === assigneeId) return;  // 이미 그 사람이 하고 있다
    try {
      await api(`/api/tasks/${task.id}/move`, { method: "POST",
        body: { to_status: "doing", assignee_id: assigneeId, priority: task.priority, version: task.version } });
      toast(`${member(assigneeId)?.name || ""} 님을 담당자로 지정했어요.`);
      await reload();
    } catch (error) {
      $("task-dialog").close();
      await reloadWithMessage(error);
    }
  }

  async function addComment(event) {
    event.preventDefault();
    const task = currentTask();
    const body = $("comment-body").value.trim();
    $("task-error").textContent = "";
    if (!task || !body) {
      $("task-error").textContent = "댓글 내용을 적어 주세요.";
      return;
    }
    const button = $("comment-form").querySelector("button[type=submit]");
    button.disabled = true;
    try {
      await api(`/api/tasks/${task.id}/comments`, { method: "POST", body: { body } });
      $("comment-body").value = "";
      await loadComments(task);
      await reload();
    } catch (error) {
      showError($("task-error"), error);
    } finally {
      button.disabled = false;
    }
  }

  async function removeComment(comment) {
    const task = currentTask();
    $("task-error").textContent = "";
    try {
      await api(`/api/comments/${comment.id}`, { method: "DELETE" });
      if (task) await loadComments(task);
      await reload();
    } catch (error) {
      showError($("task-error"), error);
    }
  }

  $("task-history-open").addEventListener("click", openHistory);
  $("comment-form").addEventListener("submit", addComment);
  // Ctrl+Enter 로도 남긴다
  $("comment-body").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) $("comment-form").requestSubmit();
  });
  $("task-dialog").addEventListener("close", () => {
    shown.taskId = null;
    editing.field = null;
    editing.input = null;
    if ($("history-dialog").open) $("history-dialog").close();
  });
  return { open, refresh };
}
