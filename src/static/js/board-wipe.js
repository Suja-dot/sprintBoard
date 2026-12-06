// 스프린트를 바꿀 때 화이트보드 연출: 위에서 내려다본 지우개가 비스듬한 선(／)을 따라 대각선으로 쓱쓱 오가며
// 왼쪽부터 지우고(eraseBoard), 새 스프린트 글은 비스듬히 든 마커가 반대로 기운 선(＼)을 따라 빗금 치듯 끄적이며
// 왼쪽부터 써 내려간다(writeBoard). 지운 자리·쓴 자리의 경계도 그 비스듬한 선이라 지나간 자리만 바뀐다.
// 한 번 오갈 때마다 천천히 출발해 천천히 멈추고(ease-in-out), 처음과 끝에는 스르륵 나타났다 사라진다.

import { el } from "./api.js";

const ERASE_MS = 2600;
const WRITE_MS = 2800;
const ERASE_STROKES = 8;   // 지우개가 선을 따라 오가는 번
const WRITE_STROKES = 14;  // 마커가 끄적이는 번
const SLANT = 0.75;        // 경계선 기울기: 높이 1 에 가로 0.75
const ENTER = 0.08;        // 전체 시간 중 나타나기·사라지기에 쓰는 몫
const MARKER_TIP = { x: 2.5 / 18, y: 17 / 18 };  // marker-write.svg 안 촉 자리 (그림 크기에 대한 비율)
const STROKE_EASE = "cubic-bezier(0.45, 0, 0.55, 1)";

function sprite(className, src) {
  return el("div", { class: `wb-sprite ${className}`, "aria-hidden": "true" }, el("img", { src, alt: "" }));
}

// 화이트보드 안에서 글이 있는 칸(surface)의 자리와 크기
function area(whiteboard, surface) {
  const board = whiteboard.getBoundingClientRect();
  const box = surface.getBoundingClientRect();
  return { left: box.left - board.left, top: box.top - board.top, width: box.width, height: box.height };
}

// 경계선 두 끝의 x. edge 는 앞서가는 끝의 x 다. ／ 는 위 끝이, ＼ 는 아래 끝이 앞선다
function edgeEnds(edge, slant, lean) {
  return lean === "/" ? { top: edge, bottom: edge - slant } : { top: edge - slant, bottom: edge };
}

// along 은 경계선 위 0(아래 끝)~1(위 끝) 사이 자리
function pointOnEdge(box, slant, lean, edge, along) {
  const ends = edgeEnds(edge, slant, lean);
  return { x: box.left + ends.bottom + (ends.top - ends.bottom) * along, y: box.top + box.height * (1 - along) };
}

// 경계선이 왼쪽 밖(0)에서 오른쪽 밖(width + slant)까지 가는 동안 strokes 번 선을 따라 오간다.
// 지점마다 offset 을 주어 처음 ENTER 몫은 나타나기, 마지막 ENTER 몫은 사라지기에 쓴다
function strokePath(box, slant, lean, strokes, low, high, place) {
  const travel = box.width + slant;
  const span = 1 - ENTER * 2;
  const frames = Array.from({ length: strokes + 1 }, (_, index) => {
    const progress = index / strokes;
    const along = index % 2 ? high : low;
    const point = pointOnEdge(box, slant, lean, travel * progress, along);
    return { transform: place(point, index), offset: ENTER + span * progress, opacity: 1, easing: STROKE_EASE };
  });
  const first = frames[0];
  const last = frames[frames.length - 1];
  return [{ ...first, offset: 0, opacity: 0, easing: "ease-out" }, ...frames.slice(0, -1),
    { ...last, easing: "ease-in" }, { ...last, offset: 1, opacity: 0 }];
}

// 경계선 왼쪽을 잘라 내는(지우기) 또는 왼쪽만 보이는(쓰기) 다각형. 경계선은 ENTER 몫 동안은 가만히 있다
function edgeClip(box, slant, lean, keepRight) {
  const shape = (edge) => {
    const ends = edgeEnds(edge, slant, lean);
    return keepRight
      ? `polygon(${ends.top}px 0, 100% 0, 100% 100%, ${ends.bottom}px 100%)`
      : `polygon(0 0, ${ends.top}px 0, ${ends.bottom}px 100%, 0 100%)`;
  };
  const start = shape(0);
  const end = shape(box.width + slant);
  return [{ clipPath: start, offset: 0 }, { clipPath: start, offset: ENTER },
    { clipPath: end, offset: 1 - ENTER }, { clipPath: end, offset: 1 }];
}

function fade(nodes, from, to, duration) {
  return nodes.map((node) => node.animate([{ opacity: from }, { opacity: to }],
    { duration, easing: "ease-in-out", fill: "forwards" }));
}

const slantOf = (box) => Math.min(box.height * SLANT, box.width * 0.5);

// 지우기: 다 지운 상태(글 칸 잘라 냄)로 멈춰 두고, writeBoard 에 넘길 손잡이를 돌려준다
export async function eraseBoard(whiteboard, surface, extras) {
  const eraser = sprite("wb-eraser", whiteboard.dataset.eraser);
  whiteboard.append(eraser);
  const box = area(whiteboard, surface);
  const slant = slantOf(box);
  // 손잡이를 쥐고 긴 쪽을 앞세워 미는 것처럼, 지우개 긴 쪽이 오가는 방향(／)과 직각(＼)이 되게 돌린다
  const tilt = 90 - (Math.atan2(box.height, slant) * 180) / Math.PI;
  const half = { x: eraser.offsetWidth / 2, y: eraser.offsetHeight / 2 };
  const place = (point, index) => `translate(${point.x - half.x}px, ${point.y - half.y}px) rotate(${tilt + (index % 2 ? 4 : -4)}deg)`;
  const timing = { duration: ERASE_MS, fill: "forwards" };
  const moves = eraser.animate(strokePath(box, slant, "/", ERASE_STROKES, 0.08, 0.92, place), timing);
  const clip = surface.animate(edgeClip(box, slant, "/", true), timing);
  const fades = fade(extras, 1, 0, ERASE_MS * 0.6);
  await Promise.all([moves.finished, clip.finished]);
  eraser.remove();
  return { clip, fades };
}

// 쓰기: 새 글을 그린 뒤 부른다. 마커 촉이 지나간 왼쪽부터 글이 드러난다
export async function writeBoard(whiteboard, surface, extras, erased, markerSrc) {
  const marker = sprite("wb-marker", markerSrc);
  whiteboard.append(marker);
  const box = area(whiteboard, surface);
  const slant = slantOf(box);
  const tip = { x: marker.offsetWidth * MARKER_TIP.x, y: marker.offsetHeight * MARKER_TIP.y };
  const place = (point, index) => `translate(${point.x - tip.x}px, ${point.y - tip.y}px) rotate(${index % 2 ? 3 : -3}deg)`;
  const timing = { duration: WRITE_MS };
  const moves = marker.animate(strokePath(box, slant, "\\", WRITE_STROKES, 0.12, 0.88, place), timing);
  const reveal = surface.animate(edgeClip(box, slant, "\\", false), timing);
  erased.clip.cancel();
  erased.fades.forEach((animation) => animation.cancel());
  const fades = fade(extras, 0, 1, WRITE_MS);
  await Promise.all([moves.finished, reveal.finished]);
  fades.forEach((animation) => animation.cancel());
  marker.remove();
}
