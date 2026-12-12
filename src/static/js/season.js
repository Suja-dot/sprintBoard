// 시즌 장식 (F39, 4차 F45): 실내라 눈은 내리지 않고, 크리스마스 시즌 동안 복도·매점에 장식을 단다.
// 복도: 창문마다 위·양옆 테두리를 따라 깜박이는 전구 줄, 교실 문 사이 벽마다 양말(색을 번갈아),
//   한 쪽 복도에 산타·루돌프 오림 하나씩(창턱 아래 벽, 쪽마다 자리를 번갈아), 첫 쪽 계단 옆에 눈사람.
// 매점: 가게 오른쪽 바닥에 트리와 눈사람, 차양 아래 가랜드 (간판 리스는 shop.js 가 그대로 켠다).
// 시즌인지는 매점 진열대 응답(GET /api/shop 의 season)으로 안다. 장식은 누를 수 없고 화면 읽기 도구도 읽지 않는다.
// 움직임 줄이기면 전구·트리 불빛이 멈춘다(room.css 의 프레임 규칙).

import { api, el } from "./api.js";
import { group, mapRects, pixelSvg } from "./character.js";
import { drawFurniture } from "./room-view.js";
import {
  GARLAND_TILE, GARLAND_TILES, lightRows, RUDOLPH, SANTA, SEASON_COLORS, standing, STOCKING, STOCKING_COLORS,
} from "./season-art.js";

const CHRISTMAS = "christmas";
const TOP_BULBS = 8;   // 창문 위 전구 수
const SIDE_BULBS = 4;  // 창문 양옆 전구 수
const DECOR = "season-decor";
const SEASON_HALL = "season-christmas";  // 복도에 다는 시즌 클래스 (눈사람 자리, 5차 F57)

function art(rows, className, swap = {}) {
  const svg = pixelSvg(rows, `season-art ${className}`);
  svg.append(...mapRects(rows, { ...SEASON_COLORS, ...swap }));
  return svg;
}

// 전구 줄: 두 프레임(짝수 알·홀수 알이 켜짐)을 번갈아 보인다. 세로 줄은 창틀 쪽에 전선이 온다
function lights(count, side) {
  const frame = (lit) => (side ? standing(lightRows(count, lit)) : lightRows(count, lit));
  const svg = pixelSvg(frame(0), `season-art xmas-lights lights-${side || "top"}`);
  svg.append(group("room-frame-a", mapRects(frame(0), SEASON_COLORS)),
    group("room-frame-b", mapRects(frame(1), SEASON_COLORS)));
  return svg;
}

function windowLights() {
  return el("span", { class: `${DECOR} window-lights`, "aria-hidden": "true" },
    lights(TOP_BULBS, null), lights(SIDE_BULBS, "left"), lights(SIDE_BULBS, "right"));
}

function stocking(index) {
  return el("span", { class: `${DECOR} xmas-stocking`, "aria-hidden": "true" },
    art(STOCKING, "stocking-art", STOCKING_COLORS[index % STOCKING_COLORS.length]));
}

function cutout(kind) {
  return el("span", { class: `${DECOR} xmas-cutout cutout-${kind}`, "aria-hidden": "true" },
    art(kind === "santa" ? SANTA : RUDOLPH, `cutout-art`));
}

function snowman(className) {
  return el("span", { class: `${DECOR} xmas-snowman ${className}`, "aria-hidden": "true" }, drawFurniture("snowman"));
}

// 복도 한 쪽(list: 문 목록 ul)에 단다. 같은 문에 두 번 달지 않는다(다시 그린 쪽만 새로 단다)
function decorateHall(list, page) {
  const rooms = [...list.querySelectorAll(":scope > .classroom")].filter((item) => !item.querySelector(`.${DECOR}`));
  rooms.forEach((item, index) => {
    item.querySelector(".hall-window")?.append(windowLights());
    item.append(stocking(index + page));
  });
  // 산타·루돌프: 쪽의 첫 교실과 마지막 교실 창턱 아래 벽에(창문 위는 좁다). 쪽마다 둘의 자리를 바꾼다
  const [first, second] = page % 2 ? ["rudolph", "santa"] : ["santa", "rudolph"];
  rooms[0]?.querySelector(".hall-window")?.append(cutout(first));
  if (rooms.length > 1) rooms[rooms.length - 1].querySelector(".hall-window")?.append(cutout(second));
  // 눈사람(5차 F57): 시즌이면 복도 첫머리가 넓어지고(CSS .season-christmas) 계단 오른쪽 자기 자리에 선다
  list.closest(".hallway")?.classList.add(SEASON_HALL);
  const stairs = list.querySelector(":scope > .hall-start");
  if (stairs && !stairs.querySelector(`.${DECOR}`)) stairs.append(snowman("by-stairs"));
}

function decorateShop(container) {
  if (container.querySelector(`.${DECOR}`)) return;
  const garland = art(GARLAND_TILE.map((row) => row.repeat(GARLAND_TILES)), "garland-art");
  container.querySelector(".shop-front")?.append(el("span", { class: `${DECOR} xmas-garland`, "aria-hidden": "true" },
    garland));
  container.append(el("span", { class: `${DECOR} shop-xmas`, "aria-hidden": "true" },
    el("span", { class: "xmas-tree" }, drawFurniture("xmas_tree")), snowman("by-tree")));
}

// 시즌 복도 클래스(5차 F57): 문 자리를 재기 전에 달아야 첫머리가 넓어진 값으로 잰다
export function markSeasonHall(hallway, season) {
  hallway?.classList.toggle(SEASON_HALL, season?.id === CHRISTMAS);
}

// scene: "hall" | "shop". 복도는 container 가 문 목록(ul), page 는 그 쪽 번호. 시즌({id, label})이 아니면 아무것도 넣지 않는다
export function seasonDecor(scene, container, season, page = 0) {
  if (season?.id !== CHRISTMAS || !container) return;
  if (scene === "hall") decorateHall(container, page);
  else decorateShop(container);
}

export async function loadSeason() {
  const { season } = await api("/api/shop");
  return season;
}
