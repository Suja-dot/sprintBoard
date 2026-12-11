// 교실 꾸미기 창 (2026-12-10 3단계, F40): 교실 머리줄 '교실 꾸미기' → 이 교실 물건(넣어 둔 것 포함) 목록을
// 소제목(애완동물·가구·바닥과 벽·장식)으로 나눠 그림·이름·산 사람·날짜·놓임/넣어 둠으로 보인다.
// 산 사람과 담당자·관리자는 넣어 두기·꺼내 놓기, 털색 바꾸기를 한다(바뀌면 보드를 다시 받는다). 사기는 매점에서.

import { api, byId, el, formatTime, showError, toast } from "./api.js";
import { coatChip, drawRoomItem, ROOM_SECTIONS, roomSection } from "./room-view.js";

const $ = byId;

export function initDecor({ projectId, onChanged }) {
  let items = [];

  async function load() {
    items = (await api(`/api/projects/${projectId}/room`)).items;
    render();
  }

  async function change(item, body, message) {
    $("decor-error").textContent = "";
    try {
      await api(`/api/projects/${projectId}/room/${encodeURIComponent(item.item_id)}`, { method: "PATCH", body });
      toast(message);
      await load();
      onChanged();
    } catch (error) {
      showError($("decor-error"), error);
    }
  }

  function coatButtons(item) {
    if (!item.variants.length) return null;
    return el("div", { class: "coat-row", role: "group", "aria-label": `${item.label} 털색` },
      ...item.variants.map((choice) => el("button", {
        class: "coat-btn", type: "button", "aria-pressed": String(choice.id === item.variant),
        disabled: !item.can_manage, title: choice.label,
        onclick: () => change(item, { variant: choice.id }, `털색을 ${choice.label}(으)로 바꿨어요.`),
      }, coatChip(item.item_id, choice.id), el("span", { class: "sr-only", text: choice.label }))));
  }

  function placeButton(item) {
    if (!item.can_manage) return null;
    const label = item.placed ? "넣어 두기" : "꺼내 놓기";
    return el("button", { class: "btn btn-small", type: "button",
      onclick: () => change(item, { placed: !item.placed }, `${item.label}을(를) ${item.placed ? "넣어 뒀어요" : "꺼내 놓았어요"}.`) },
    label);
  }

  function row(item) {
    return el("li", { class: `decor-item${item.placed ? "" : " stored"}` },
      el("span", { class: "decor-art" }, drawRoomItem(item.item_id, item.slot, item.variant)),
      el("span", { class: "decor-text" },
        el("strong", { text: item.label }),
        el("span", { class: "hint", text: `${item.bought_by.name} · ${formatTime(item.bought_at)}` }),
        el("span", { class: `decor-state${item.placed ? " on" : ""}`, text: item.placed ? "놓임" : "넣어 둠" })),
      el("span", { class: "decor-actions" }, coatButtons(item), placeButton(item)));
  }

  function render() {
    $("decor-hint").textContent = items.length
      ? "산 사람과 담당자가 넣어 두거나 꺼내 놓을 수 있어요. 가구는 8개, 애완동물은 4마리까지 놓여요."
      : "아직 교실 물건이 없어요. 매점의 '교실' 칸에서 이 교실을 골라 살 수 있어요.";
    $("decor-list").replaceChildren(...ROOM_SECTIONS.map(([key, title]) => {
      const mine = items.filter((item) => roomSection(item) === key);
      if (!mine.length) return null;
      return el("section", { class: "decor-section", "aria-label": title },
        el("h3", { text: title }), el("ul", { class: "decor-items" }, ...mine.map(row)));
    }).filter(Boolean));
  }

  async function open() {
    $("decor-error").textContent = "";
    try {
      await load();
    } catch (error) {
      showError($("decor-error"), error);
    }
    $("decor-dialog").showModal();
  }

  $("open-decor").addEventListener("click", open);
}
