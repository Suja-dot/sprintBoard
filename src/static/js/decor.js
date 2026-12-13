// 교실 꾸미기 창 (2026-12-10 3단계, F40): 교실 머리줄 '교실 꾸미기' → 이 교실 물건(넣어 둔 것 포함) 목록을
// 소제목(가구·바닥과 벽·장식)으로 나눠 그림·이름·산 사람·날짜·놓임/넣어 둠으로 보인다.
// 산 사람과 담당자·관리자는 넣어 두기·꺼내 놓기를 한다(바뀌면 보드를 다시 받는다). 사기는 매점에서.
// 주소에 ?decor=1 이 있으면 첫 보드를 받은 뒤 창을 연다(6차 F71, office.js 가 openFromUrl 을 부른다).
// 애완동물은 4차(F54)부터 사람 것이라 여기 없다 (털색은 꾸미기 화면의 애완동물 칸에서).
// 8차 F87: 교실 참여자에게 '가구 옮기기' 단추 → 창을 닫고 쉼터 옮기기 모드(lounge-edit.js). 쉼터가 접힌
// 좁은 화면에서는 막고 '넓은 화면에서 옮길 수 있어요'.

import { api, byId, el, showError } from "./api.js";
import { decorSection, ROOM_SECTIONS, roomSection, runRoomToggle } from "./room-view.js";

const $ = byId;

const PACKED_HINT = "넓은 화면에서 옮길 수 있어요.";
const MOVE_HINT = "쉼터 바닥에서 끌어서 옮겨요.";

// mover: { packed() → 쉼터가 접혔는지, start(names) → 옮기기 모드 }
export function initDecor({ projectId, onChanged, mover }) {
  let items = [];
  let canMove = false;

  async function load() {
    const room = await api(`/api/projects/${projectId}/room`);
    items = room.items;
    canMove = room.can_buy;
    render();
  }

  // 놓인 가구가 있고 교실 참여자면 보인다. 접힌 쉼터에서는 막는다
  function renderMove() {
    const placed = items.some((item) => item.placed && item.slot === "furniture");
    const packed = mover.packed();
    $("decor-move-row").hidden = !(canMove && placed);
    $("decor-move").disabled = packed;
    $("decor-move-hint").textContent = packed ? PACKED_HINT : MOVE_HINT;
  }

  function startMove() {
    $("decor-dialog").close();
    mover.start(new Map(items.map((item) => [item.item_id, item.label])));
  }

  const reload = async () => {
    await load();
    await onChanged();
  };
  const toggle = (item) => runRoomToggle(projectId, item, { errorBox: $("decor-error"), reload });

  function render() {
    $("decor-hint").textContent = items.length
      ? "산 사람과 담당자가 넣어 두거나 꺼내 놓을 수 있어요. 가구는 12개까지 놓여요."
      : "아직 교실 물건이 없어요. 매점의 '교실' 칸에서 이 교실을 골라 살 수 있어요.";
    $("decor-list").replaceChildren(...ROOM_SECTIONS.filter(([key]) => key !== "pet").map(([key, title]) => {
      const mine = items.filter((item) => roomSection(item) === key);
      if (!mine.length) return null;
      return decorSection(title, el("h3", { text: title }), mine, toggle);
    }).filter(Boolean));
    renderMove();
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

  // 내 캐릭터 '교실' 탭의 '교실 꾸미기에서 모두 보기'(6차 F71)는 ?decor=1 로 온다. 새로고침에 다시 열리지 않게
  // 연 뒤 주소에서 지운다
  function openFromUrl() {
    const url = new URL(window.location.href);
    if (url.searchParams.get("decor") !== "1") return;
    url.searchParams.delete("decor");
    window.history.replaceState(null, "", url);
    open();
  }

  $("open-decor").addEventListener("click", open);
  $("decor-move").addEventListener("click", startMove);
  return { openFromUrl };
}
