// 회의록 대화상자: 올리기(파일·붙여넣기) → 후보 미리보기(고치기·빼기) → 보드에 붙이기(요청자 ALL).

import { api, el, showError, toast } from "./api.js";
import { PRIORITY_LABELS } from "./board.js";

const $ = (id) => document.getElementById(id);
let parsed = null;

function showStep(review) {
  $("minutes-step-input").hidden = review;
  $("minutes-step-review").hidden = !review;
  $("minutes-parse").hidden = review;
  $("minutes-back").hidden = !review;
  $("minutes-commit").hidden = !review;
}

function candidateRow(candidate, index) {
  const priority = el("select", { "aria-label": "우선순위", dataset: { field: "priority" } },
    ...[1, 2, 3].map((value) => el("option", { value, text: PRIORITY_LABELS[value],
      selected: value === candidate.priority })));
  return el("li", { dataset: { index } },
    el("input", { type: "checkbox", checked: true, "aria-label": "포함", dataset: { field: "include" } }),
    el("input", { type: "text", value: candidate.title, maxlength: 100, "aria-label": "제목",
      dataset: { field: "title" } }),
    priority);
}

function renderCandidates(result) {
  const summary = [`${result.parser_used === "llm" ? "LLM" : "규칙"}으로 ${result.candidates.length}개를 찾았어요.`];
  if (result.fallback_reason) summary.push(result.fallback_reason);
  if (result.candidates.length === 0) summary.push("'- [ ] 할 일', 'TODO: …' 같은 형식이면 규칙으로 찾을 수 있어요.");
  $("minutes-summary").textContent = summary.join(" ");
  $("minutes-candidates").replaceChildren(...result.candidates.map(candidateRow));
  $("minutes-commit").disabled = result.candidates.length === 0;
}

async function parse(sprintId) {
  const file = $("minutes-file").files[0];
  const useLlm = $("minutes-llm").checked;
  let request;
  if (file) {
    const form = new FormData();
    form.append("file", file);
    form.append("use_llm", useLlm ? "true" : "false");
    request = { method: "POST", form };
  } else {
    request = { method: "POST", body: { text: $("minutes-text").value, use_llm: useLlm } };
  }
  $("minutes-parse").disabled = true;
  try {
    parsed = await api(`/api/sprints/${sprintId}/minutes/parse`, request);
    renderCandidates(parsed);
    showStep(true);
  } finally {
    $("minutes-parse").disabled = false;
  }
}

function chosenItems() {
  return [...$("minutes-candidates").children].flatMap((row) => {
    const field = (name) => row.querySelector(`[data-field=${name}]`);
    if (!field("include").checked) return [];
    return [{ title: field("title").value, priority: Number(field("priority").value) }];
  });
}

async function commit(sprintId, onCommitted) {
  const items = chosenItems();
  if (items.length === 0) {
    $("minutes-error").textContent = "붙일 할 일을 하나 이상 골라 주세요.";
    return;
  }
  const { tasks } = await api(`/api/sprints/${sprintId}/minutes/commit`, { method: "POST", body: {
    filename: parsed.filename, text: parsed.text, parser: parsed.parser_used, items } });
  $("minutes-dialog").close();
  toast(`회의록에서 ${tasks.length}개를 붙였어요.`);
  await onCommitted();
}

export function initMinutes({ getState, onCommitted }) {
  const guard = (action) => async () => {
    $("minutes-error").textContent = "";
    try {
      await action(getState().sprintId);
    } catch (error) {
      showError($("minutes-error"), error);
    }
  };
  $("open-minutes").addEventListener("click", () => {
    const llm = Boolean(getState().data?.llm_available);
    $("minutes-file").value = "";
    $("minutes-text").value = "";
    $("minutes-llm").checked = false;
    $("minutes-llm").disabled = !llm;
    $("minutes-llm-hint").textContent = llm
      ? "LLM 을 쓰면 회의록 내용이 외부 AI 서비스(Anthropic)로 보내져요."
      : "LLM 키가 설정되지 않아 규칙으로만 뽑아요.";
    $("minutes-error").textContent = "";
    showStep(false);
    $("minutes-dialog").showModal();
  });
  $("minutes-parse").addEventListener("click", guard(parse));
  $("minutes-back").addEventListener("click", () => showStep(false));
  $("minutes-commit").addEventListener("click", guard((sprintId) => commit(sprintId, onCommitted)));
}
