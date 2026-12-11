// 청소부 (4차 F47): 누군가 쓰레기통을 비우면, 그 교실을 보고 있는 모든 화면에 청소부가 나가기 화살표 쪽에서
// 걸어 들어와 쓰레기통 앞에서 종이 뭉치를 봉투에 담고, 봉투를 메고 다시 나간다(약 6초).
// 보드 응답의 trash_emptied_at 이 더 새 값으로 바뀐 것을 보고 온다 — 처음 그리기·스프린트 바꿈에는 오지 않는다.
// 움직임 줄이기면 오지 않는다. 오는 중에 또 비우면 처음부터 하지 않고 지금 것을 끝까지.

import { drawCharacter, mapRects, pixelSvg } from "./character.js";
import { NPC_LOOKS } from "./npc.js";
import { placeAt, WALK_POSES, walkPath } from "./walk.js";

const LEG_MS = 2200;        // 들어오기·나가기 한 번에 걸리는 시간 (넓은 화면에서도 6초 안팎)
const DUMP_MS = 1000;       // 뚜껑 열고 종이 뭉치를 봉투로
const LEAVE_FADE_MS = 500;  // 화살표 자리에서 흐려지며 사라진다 (office.css 의 .leaving 과 같다)
const MIN_SPEED_REM = 3.2;  // 좁은 화면에서는 보통 걸음
const TRASH_GAP_REM = 1;  // 쓰레기통 왼쪽 이만큼 떨어진 곳에 선다 (몸 반쪽이 통에 닿게)

const BAG_ROWS = [
  "...OO...",
  "..OwwO..",
  ".OwwwwO.",
  "OwwmwwwO",
  "OwwwwmwO",
  "OwmwwwwO",
  ".OwwwwO.",
  "..OOOO..",
];
const BAG_COLORS = { O: "#3b2f3a", w: "#9aa8b8", m: "#6b7686" };

// 같은 스프린트에서 쓰레기통을 비운 때가 더 새로워졌을 때만 온다
export function janitorDue(oldBoard, newBoard) {
  if (!oldBoard || !newBoard) return false;
  if ((oldBoard.sprint?.id ?? null) !== (newBoard.sprint?.id ?? null)) return false;
  const emptied = newBoard.trash_emptied_at;
  if (!emptied) return false;
  return !oldBoard.trash_emptied_at || emptied > oldBoard.trash_emptied_at;
}

const wait = (ms) => new Promise((resolve) => {
  setTimeout(resolve, ms);
});

function legSpeed(from, to, rem) {
  const distanceRem = Math.abs(to.x - from.x) / rem;
  return Math.max(MIN_SPEED_REM, distanceRem / (LEG_MS / 1000));
}

// layer: 돌아다니는 사람 층(#wander), places(): wander 와 같은 자리 표(exit·rem), trash: 쓰레기통 단추
export function createJanitor({ layer, places, trash, reduced }) {
  let visiting = false;

  function makeNode() {
    const node = document.createElement("div");
    node.className = "person janitor";
    node.setAttribute("aria-hidden", "true");
    node.append(drawCharacter(NPC_LOOKS.janitor, "walking-side"));
    return node;
  }

  function setPose(walker, pose, left) {
    walker.node.classList.toggle("face-left", left);
    walker.node.querySelector(":scope > svg.char").replaceWith(drawCharacter(NPC_LOOKS.janitor, pose));
  }

  function trashSpot(rem) {
    const base = layer.getBoundingClientRect();
    const box = trash.getBoundingClientRect();
    return box.left - base.left - TRASH_GAP_REM * rem;
  }

  async function dump(walker) {
    setPose(walker, "standing-side", false);
    trash.classList.add("trash-dumping");
    await wait(DUMP_MS);
    trash.classList.remove("trash-dumping");
    const bag = pixelSvg(BAG_ROWS, "janitor-bag");
    bag.append(...mapRects(BAG_ROWS, BAG_COLORS));
    walker.node.append(bag);
  }

  async function walkTo(walker, x, rem) {
    const target = { x, y: walker.y };
    const speed = legSpeed(walker, target, rem);
    return walkPath(walker, [target], speed, ({ view, left }) => setPose(walker, WALK_POSES[view], left));
  }

  async function visit() {
    if (visiting || reduced()) return;
    visiting = true;
    const spot = places();
    const walker = { member: { id: "janitor" }, node: makeNode(), x: spot.exit.x, y: spot.exit.y, plan: 0,
      gone: false };
    placeAt(walker.node, walker.x, walker.y);
    layer.append(walker.node);
    try {
      if (await walkTo(walker, trashSpot(spot.rem), spot.rem)) {
        await dump(walker);
        await walkTo(walker, places().exit.x, spot.rem);
      }
      walker.node.classList.add("leaving");
      await wait(LEAVE_FADE_MS);
    } finally {
      walker.gone = true;
      walker.node.remove();
      trash.classList.remove("trash-dumping");
      visiting = false;
    }
  }

  return { visit };
}
