// 상품 그림 (F35·F37·F38): 꾸미기 옷장·책상 칸과 매점 진열대 카드가 같은 그림을 쓴다.
// 입는 것은 내 캐릭터가 입은 모습, 걸음 자국은 자국 셋, 책상 것은 그 물건(책상 색은 상판 조각).

import { el } from "./api.js";
import { drawCharacter, drawDeskItem, drawMonitor, NONE } from "./character.js";
import { EFFECTS } from "./look-art.js";

const TRAIL_SAMPLE = 3;

const noArt = () => el("span", { class: "art-none", text: "—" });

export function trailSample(kind) {
  if (kind === NONE) return noArt();
  return el("span", { class: "trail-sample", "aria-hidden": "true" },
    ...Array.from({ length: TRAIL_SAMPLE }, () => el("span", { class: `trail-mark trail-${kind}` })));
}

// 입는 것: 모자는 얼굴, 일할 때만 보이는 이펙트(음표)는 앉아서 일하는 모습, 나머지는 서 있는 앞모습
export function wearArt(slot, value, character) {
  if (slot === "trail") return trailSample(value);
  const pose = slot === "hat" ? "face" : (EFFECTS[value]?.workingOnly ? "sitting" : "front");
  return drawCharacter({ ...character, look: { ...character.look, [slot]: value } }, pose);
}

export function deskArt(slot, value) {
  if (slot === "desk_color") return el("span", { class: `desk-swatch desk-top desk-color-${value}`, "aria-hidden": "true" });
  if (slot === "monitor") return drawMonitor(true, value);
  return drawDeskItem(value) || noArt();
}
