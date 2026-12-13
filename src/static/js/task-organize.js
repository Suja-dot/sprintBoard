// 할 일 붙이기 창의 '막 적고 정리하기': 생각나는 대로 적은 글을 할 일 목록(제목·설명·우선순위)으로 정리하고,
// 사람이 고르고 고친 뒤 한꺼번에 붙인다(요청한 사람은 나).
// 예전에 내 정보에 등록한 AI API 키나 서버 키가 있으면 AI 가 정리하고, 없으면 한 줄을 할 일 하나로 나눈다.

import { api, byId, el, showError, toast } from "./api.js";
import { PRIORITY_LABELS } from "./board.js";

const $ = byId;

export function initTaskOrganize({ getState, onCreated }) {
  const tabs = { form: $("new-task-tab-form"), ai: $("new-task-tab-ai") };
  const panels = { form: $("new-task-form"), ai: $("new-task-ai") };

  function aiReady() {
    return Boolean(getState().data?.llm_available);
  }

  function showStep(review) {
    $("organize-step-input").hidden = review;
    $("organize-step-review").hidden = !review;
    $("organize-go").hidden = review;
    $("organize-back").hidden = !review;
    $("organize-commit").hidden = !review;
  }

  function showMode(mode) {
    for (const name of Object.keys(tabs)) {
      tabs[name].setAttribute("aria-selected", String(name === mode));
      tabs[name].tabIndex = name === mode ? 0 : -1;
      panels[name].hidden = name !== mode;
    }
    if (mode === "ai") {
      const ready = aiReady();
      $("organize-ai-note").hidden = !ready;
      $("organize-key-hint").hidden = ready;
      $("organize-go").textContent = ready ? "AI로 정리하기" : "줄마다 나누기";
    }
  }

  function candidateRow(candidate, index) {
    return el("li", { dataset: { index } },
      el("input", { type: "checkbox", checked: true, "aria-label": "붙이기", dataset: { field: "include" } }),
      el("div", { class: "organize-fields" },
        el("div", { class: "organize-line" },
          el("input", { type: "text", value: candidate.title, maxlength: 100, "aria-label": "제목",
            dataset: { field: "title" } }),
          el("select", { "aria-label": "우선순위", dataset: { field: "priority" } },
            ...[1, 2, 3].map((value) => el("option", { value, text: PRIORITY_LABELS[value],
              selected: value === candidate.priority })))),
        el("textarea", { rows: 2, maxlength: 1000, "aria-label": "설명", placeholder: "설명 (선택)",
          dataset: { field: "description" } }, candidate.description || "")));
  }

  function renderCandidates(result) {
    const how = result.used === "llm" ? "AI가 정리해서" : "한 줄씩 나눠서";
    const summary = [`${how} ${result.candidates.length}개를 찾았어요. 고치거나 빼고 붙여 주세요.`];
    if (result.reason && aiReady()) summary.push(result.reason);
    $("organize-summary").textContent = summary.join(" ");
    $("organize-candidates").replaceChildren(...result.candidates.map(candidateRow));
    $("organize-commit").disabled = result.candidates.length === 0;
  }

  async function organize() {
    const text = $("organize-text").value.trim();
    if (!text) {
      $("organize-error").textContent = "정리할 글을 적어 주세요.";
      return;
    }
    const button = $("organize-go");
    button.disabled = true;
    button.classList.add("busy");
    try {
      const result = await api(`/api/sprints/${getState().sprintId}/tasks/organize`, { method: "POST", body: { text } });
      renderCandidates(result);
      showStep(true);
    } finally {
      button.disabled = false;
      button.classList.remove("busy");
    }
  }

  function chosenItems() {
    return [...$("organize-candidates").children].flatMap((row) => {
      const field = (name) => row.querySelector(`[data-field=${name}]`);
      if (!field("include").checked) return [];
      return [{ title: field("title").value, description: field("description").value,
        priority: Number(field("priority").value) }];
    });
  }

  async function commit() {
    const items = chosenItems();
    if (items.length === 0) {
      $("organize-error").textContent = "붙일 할 일을 하나 이상 골라 주세요.";
      return;
    }
    const { tasks } = await api(`/api/sprints/${getState().sprintId}/tasks/bulk`, { method: "POST", body: { items } });
    $("new-task-dialog").close();
    toast(`할 일 ${tasks.length}개를 붙였어요.`);
    await onCreated();
  }

  const guard = (action) => async () => {
    $("organize-error").textContent = "";
    try {
      await action();
    } catch (error) {
      showError($("organize-error"), error);
    }
  };

  tabs.form.addEventListener("click", () => showMode("form"));
  tabs.ai.addEventListener("click", () => {
    showMode("ai");
    $("organize-text").focus();
  });
  // 탭 사이는 ← → 로도 옮긴다
  $("new-task-dialog").querySelector(".mode-tabs").addEventListener("keydown", (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    const next = tabs.form.getAttribute("aria-selected") === "true" ? "ai" : "form";
    showMode(next);
    tabs[next].focus();
  });
  $("organize-go").addEventListener("click", guard(organize));
  $("organize-back").addEventListener("click", () => showStep(false));
  $("organize-commit").addEventListener("click", guard(commit));

  // 창을 열 때마다 '하나씩 쓰기'부터, 적어 둔 글은 비운다
  return {
    reset() {
      $("organize-text").value = "";
      $("organize-candidates").replaceChildren();
      $("organize-error").textContent = "";
      showStep(false);
      showMode("form");
    },
  };
}
