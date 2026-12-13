// 회의록 대화상자: 올리기(파일·붙여넣기) → 후보 미리보기(고치기·빼기) → 보드에 붙이기(요청자 ALL).
// 'AI로 뽑기'는 내 정보에 등록한 내 AI API 키(없으면 서버 키)로 한다. 둘 다 없으면 단추를 끄고 규칙으로 뽑는다고 알린다(6차 F69: 키 입력 칸은 화면에서 뺐다).

import { api, byId, el, showError, toast } from "./api.js";
import { PRIORITY_LABELS } from "./board.js";

const $ = byId;
let parsed = null;

function showStep(review) {
  $("minutes-step-input").hidden = review;
  $("minutes-step-review").hidden = !review;
  $("minutes-parse").hidden = review;
  $("minutes-ai").hidden = review;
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
  const summary = [`${result.parser_used === "llm" ? "AI" : "규칙"}으로 ${result.candidates.length}개를 찾았어요.`];
  if (result.fallback_reason) summary.push(result.fallback_reason);
  if (result.candidates.length === 0) summary.push("'- [ ] 할 일', 'TODO: …' 같은 형식이면 규칙으로 찾을 수 있어요.");
  $("minutes-summary").textContent = summary.join(" ");
  $("minutes-candidates").replaceChildren(...result.candidates.map(candidateRow));
  $("minutes-commit").disabled = result.candidates.length === 0;
}

// useLlm: AI 로 뽑기 (키는 서버가 내 정보에서 찾는다)
async function parse(sprintId, useLlm = false) {
  const file = $("minutes-file").files[0];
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
  $("minutes-ai").disabled = true;
  try {
    parsed = await api(`/api/sprints/${sprintId}/minutes/parse`, request);
    renderCandidates(parsed);
    showStep(true);
  } finally {
    $("minutes-parse").disabled = false;
    $("minutes-ai").disabled = !aiReady;
  }
}

let aiReady = false;  // 내 키나 서버 키가 있어 AI 로 뽑을 수 있는지 (창을 열 때 보드에서 읽는다)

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
  // 4차(F49): 머리줄 단추 대신 복합기 메뉴의 '회의록 스캔'이 연다
  const open = () => {
    aiReady = Boolean(getState().data?.llm_available);
    $("minutes-file").value = "";
    $("minutes-text").value = "";
    $("minutes-error").textContent = "";
    $("minutes-ai").disabled = !aiReady;
    $("minutes-ai-note").hidden = !aiReady;
    $("minutes-key-hint").hidden = aiReady;
    showStep(false);
    $("minutes-dialog").showModal();
  };
  $("minutes-parse").addEventListener("click", guard((sprintId) => parse(sprintId)));
  $("minutes-ai").addEventListener("click", guard((sprintId) => parse(sprintId, true)));
  $("minutes-back").addEventListener("click", () => showStep(false));
  $("minutes-commit").addEventListener("click", guard((sprintId) => commit(sprintId, onCommitted)));
  return { open };
}
