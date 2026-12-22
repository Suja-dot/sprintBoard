// 컴퓨터 책상 상판 (F38): 책상 색, 가운데 모니터(뒷면), 왼쪽 끝(스탠드·장식)과 오른쪽 끝(먹을 것·마실 것·피규어).
// 교실(office.js)·꾸미기 미리보기(me.js)·매점 확인 창(shop.js)이 같은 모습으로 그린다.

import { el } from "./api.js";
import { drawCharacter, drawDeskItem, drawMonitor } from "./character.js";
import { MONITORS } from "./look-art.js";

// 서버 default_desk() 와 같다 (Block 시험이 한 줄을 읽어 맞춰 본다)
export const NO_DESK = { color: "wood", monitor: "laptop", figure: "none", drink: "none", food: "none", deco: "none", lamp: "none", topper: "none", side: "none" };
// 스탠드·탁상 화분(4차 lamp 칸)은 왼쪽 맨 끝에 선다. 6차(F66)에 스탠드가 모니터만큼 커져 왼쪽이 붐비므로
// 먹을 것은 오른쪽(모니터 쪽부터 먹을 것 · 마실 것 · 피규어)으로 옮겼다
const DESK_SIDES = { left: ["lamp", "deco"], right: ["food", "drink", "figure"] };
// 모니터 위(5차 F62) 칸은 상판 양 끝이 아니라 모니터 윗변에 얹는다
const ON_MONITOR = ["topper"];
// 모니터 위 장식이 붙는 자리(6차 F70 · 8차 F84). sit: 덮개 윗변 오른쪽 안쪽에 앉음 · side: 오른쪽 옆 테두리에
// 반쯤 비어져 붙음(포스트잇) · span: 윗변 전체를 따라 늘어짐(꼬마전구, 모니터 너비만큼 그림) ·
// cap: 덮개 오른쪽 위 모서리에 씌움(산타 모자)
const TOPPER_PLACES = {
  topper_duck: "sit", topper_cat: "sit", topper_cactus: "sit", topper_bear: "sit", topper_frog: "sit",
  topper_wreath: "sit", topper_notes: "side", topper_lights: "span", topper_santa: "cap",
  topper_calendar: "sit",  // 10차 F102 탁상 달력
};

function deskItems(desk, side) {
  const items = DESK_SIDES[side].map((key) => {
    const art = drawDeskItem(desk[key]);
    art?.classList.add(`desk-${key}`);
    return art;
  }).filter(Boolean);
  return items.length ? el("div", { class: `desk-items desk-items-${side}`, "aria-hidden": "true" }, ...items) : null;
}

// 모니터 윗줄에서 실제로 칠해진 칸(덮개)의 범위. 노트북·곡면은 윗줄 양 끝이 비어 있어 그림 너비와 다르다
function lidOf(monitor) {
  const top = (MONITORS[monitor] || MONITORS.laptop).rows[0];
  const start = top.search(/[^.]/);
  const end = top.length - [...top].reverse().join("").search(/[^.]/);
  return { start, end: top.length - end, width: end - start };
}

// 모니터와 그 윗변의 작은 장식. 가로 자리는 모니터 종류 클래스(.monitor-slot-<종류>)와 덮개 범위
// (--lid-start·--lid-end: 그림 왼쪽·오른쪽 끝에서 덮개까지 빈 칸 수)로 CSS 가 정한다
function monitorSlot(desk, working) {
  const lid = lidOf(desk.monitor);
  const toppers = ON_MONITOR.map((key) => {
    const art = drawDeskItem(desk[key], { span: lid.width });
    art?.classList.add("desk-topper", `topper-${TOPPER_PLACES[desk[key]] || "sit"}`);
    return art;
  }).filter(Boolean);
  const slot = el("div", { class: `monitor-slot monitor-slot-${desk.monitor}` }, drawMonitor(working, desk.monitor),
    ...toppers);
  slot.style.setProperty("--lid-start", lid.start);
  slot.style.setProperty("--lid-end", lid.end);
  return slot;
}

// 책상 옆 가구(8차 F85): 상판 오른쪽 끝 바깥, 바닥선에 선다
function sideFurniture(desk) {
  const art = drawDeskItem(desk.side);
  art?.classList.add("desk-side");
  return art;
}

// extra: 상판 위에 더 놓을 것(교실의 서류 더미)
export function deskTopNode(desk, working, extra = null) {
  const top = el("div", { class: "desk-top" }, deskItems(desk, "left"), monitorSlot(desk, working),
    deskItems(desk, "right"), extra, sideFurniture(desk));
  if (desk.color !== NO_DESK.color) top.classList.add(`desk-color-${desk.color}`);
  return top;
}

// 미리보기용 책상 한 벌: 책상 너머에 앉아 일하는 캐릭터와 상판·다리 (교실 책상과 같은 CSS)
export function deskPreview(character, desk) {
  const side = desk.side && desk.side !== NO_DESK.side ? " desk-with-side" : "";
  return el("div", { class: `desk desk-preview${side}`, "aria-hidden": "true" },
    el("div", { class: "person" }, drawCharacter(character, "working")), deskTopNode(desk, true),
    el("div", { class: "desk-legs" }));
}
