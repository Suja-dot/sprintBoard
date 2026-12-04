// 로비(복도): 프로젝트 방 문 목록, 참여 요청.

import { api, el, initTopbar, toast } from "./api.js";

const STATUS_TEXT = {
  pending: "담당자 승인을 기다리는 중",
  rejected: "참여가 거절됐어요. 다시 요청할 수 있어요.",
  none: "아직 참여하지 않은 방",
};

async function join(room) {
  try {
    await api(`/api/projects/${room.id}/join`, { method: "POST", body: {} });
    toast(`'${room.name}' 담당자에게 참여를 요청했어요.`);
    await load();
  } catch (error) {
    toast(error.message);
  }
}

function action(room) {
  if (room.can_enter) {
    return el("a", { class: "btn btn-primary", href: `/p/${room.id}`, text: "들어가기" });
  }
  if (room.my_status === "pending") {
    return el("span", { class: "badge", text: "승인 대기" });
  }
  return el("button", { class: "btn btn-mint", type: "button", text: "참여 요청", onclick: () => join(room) });
}

function door(room) {
  const theme = room.room_theme === "classroom" ? "교실" : "사무실";
  return el("li", { class: `door theme-${room.room_theme}` },
    el("div", { class: "door-frame", "aria-hidden": "true" },
      el("img", { src: `/static/img/${room.room_theme}.svg`, alt: "" }),
      el("span", { class: "door-knob" })),
    el("div", { class: "door-body" },
      el("h2", { text: room.name }),
      el("p", { class: "hint", text: `${theme} · 참여 ${room.member_count}명 · 담당 ${room.owner_names || "없음"}` }),
      room.can_enter ? null : el("p", { class: "hint", text: STATUS_TEXT[room.my_status] || "" }),
      action(room)));
}

async function load() {
  const { rooms } = await api("/api/lobby");
  const list = document.getElementById("doors");
  list.replaceChildren(...(rooms.length ? rooms.map(door)
    : [el("li", { class: "hint", text: "아직 방이 없어요. 관리자가 프로젝트를 만들면 여기에 문이 생겨요." })]));
}

function showDenied() {
  const denied = new URLSearchParams(window.location.search).get("denied");
  if (denied) {
    document.getElementById("lobby-message").textContent = "그 방은 담당자 승인을 받은 뒤에 들어갈 수 있어요.";
  }
}

initTopbar();
showDenied();
load().catch((error) => toast(error.message));
