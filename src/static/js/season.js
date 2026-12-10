// 시즌 (F39): 시즌 동안 매점·복도에 작은 눈이 내린다. 움직임 줄이기면 그 자리에 멈춘 눈.
// 시즌인지는 매점 진열대 응답(GET /api/shop 의 season)으로 안다.

import { api, el } from "./api.js";

const FLAKES = 18;
const FALL_S = 8;
const GOLDEN = 0.618034;  // 송이를 고르게 흩는다 (무작위 대신 늘 같은 무늬)
const PERCENT = 100;

function snowLayer() {
  return el("div", { class: "snow", "aria-hidden": "true" }, ...Array.from({ length: FLAKES }, (_, index) => {
    const x = ((index * GOLDEN) % 1) * PERCENT;
    const y = ((index * GOLDEN * GOLDEN) % 1) * PERCENT;
    const flake = el("span", { class: "snowflake" });
    // CSP 가 style 속성 글자를 막으므로 CSSOM 으로. 떨어지는 움직임을 y 만큼 앞당겨 처음부터 흩어져 보이게
    flake.style.left = `${x.toFixed(1)}%`;
    flake.style.top = `${y.toFixed(1)}%`;
    flake.style.animationDelay = `-${((y / PERCENT) * FALL_S).toFixed(2)}s`;
    return flake;
  }));
}

// container 에 눈을 뿌린다. 시즌이면 그 시즌({id, label})을, 아니면 null 을 돌려준다
export function showSeasonSnow(container, season) {
  if (season) container.append(snowLayer());
  return season;
}

export async function seasonSnow(container) {
  const { season } = await api("/api/shop");
  return showSeasonSnow(container, season);
}
