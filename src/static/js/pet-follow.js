// 애완동물 따라다니기 (4차 F54): 복도·매점에서 동물이 주인 캐릭터를 따라다닌다.
// 주인이 걸으면 동물마다 한 칸(약 1.5rem)씩 뒤에서 주인이 지나간 길을 따라 걷고, 주인이 서면(앉으면) 옆에 자리 잡고
// 그 동물의 쉬는 자세(앉기·식빵·꼬리 흔들기·볼 부풀리기)를 한다. 앵무새는 늘 주인 머리 옆에 붙어 다닌다.
// 주인이 계단·교실 문으로 사라지면(흐려지면) 같이 흐려지고, 화면에서 빠지면 같이 빠진다.
// 한 화면에 8마리까지: 내 동물 먼저, 그다음 사람마다 돌아가며 하나씩 (서버 room.round_robin 과 같은 규칙).
// 주인이 어디 있는지는 주인 노드의 지금 그려진 자리(걷는 애니메이션 중간 포함)를 잰다. 동물 걸음은 CSS transition 이
// 칸 단위로 끊어 옮긴다. 움직임 줄이기면 걷지 않고 주인 옆에 앉은 모습으로 바로 놓인다.
// 금붕어 어항처럼 걷지 못하는 것은 따라오지 않는다(그림이 있는 동물만, room-view.js 의 PET_OF_ITEM).

import { el } from "./api.js";
import { drawPet, PET_OF_ITEM, petPoses } from "./room-view.js";
import { clamp, placeAt, remPx } from "./walk.js";

export const MAX_PETS = 8;
const TICK_MS = 250;
const HISTORY = 40;            // 주인이 지나간 자리 (TICK_MS 마다 하나)
const LAG_TICKS = 2;           // 동물 하나마다 이만큼 늦게 주인 길을 밟는다
const MOVE_EPS_PX = 1;
const STILL_MS = 500;          // 주인이 이만큼 멈춰 있으면 옆에 자리 잡는다
const REST_GAP_REM = 2.4;      // 주인 옆 첫 자리까지 (주인 몸 반 폭 + 동물 반 폭)
const REST_STEP_REM = 1.9;     // 그다음 동물마다
const REST_DEPTH_REM = 0.3;    // 앞뒤로 조금씩 엇갈려 앉는다
const EDGE_REM = 0.75;
const SHOULDER_X_REM = 0.9;    // 앵무새: 주인 머리 옆
const SHOULDER_Y = 0.6;        // 주인 키의 이 비율 높이
const HIDDEN_OPACITY = 0.5;
const FLYER = "parrot";
// 쉬는 자세 (그림에 없는 자세는 drawPet 이 앉기·서기로 바꿔 그린다)
const REST_POSES = { cat: ["sit", "loaf"], dog: ["sit", "wag"], hamster: ["sit", "puff"], reindeer: ["stand"],
  rabbit: ["sit"], parrot: ["sit"], lamb: ["sit"], turtle: ["sit"], hedgehog: ["sit"] };
const REDUCED_POSE = "sit";

// groups: 주인마다 [동물...] (주인 순서: 나 먼저). 돌아가며 하나씩 limit 마리까지
export function choosePets(groups, limit = MAX_PETS) {
  const chosen = [];
  for (let depth = 0; chosen.length < limit && groups.some((group) => depth < group.length); depth += 1) {
    for (const group of groups) {
      if (depth < group.length && chosen.length < limit) chosen.push(group[depth]);
    }
  }
  return chosen;
}

// 주인 옆 쉬는 자리: side 는 주인이 걸어온 반대쪽(-1 왼쪽, 1 오른쪽), index 는 그 주인의 몇째 동물인지
export function restSpot(owner, index, side, rem) {
  return {
    x: owner.x + side * rem * (REST_GAP_REM + index * REST_STEP_REM),
    y: owner.y + rem * REST_DEPTH_REM * (index % 2 ? 1 : -1),
  };
}


function kindOf(pet) {
  const kind = PET_OF_ITEM[pet.item_id] || pet.item_id;
  return Object.keys(petPoses(kind)).length ? kind : null;
}

// layer: 동물을 놓을 층(주인들과 같은 좌표), reduced(): 움직임 줄이기
export function createPetFollow({ layer, reduced }) {
  const herd = new Map();     // `${주인}:${상품}` → 동물
  const owners = new Map();   // 주인 key → { node, history, stillSince, side }

  function makePet(key, owner, pet, index) {
    const node = el("div", { class: "follow-pet pet", "aria-hidden": "true" });
    layer.append(node);
    return { key, owner, item: pet.item_id, kind: kindOf(pet), variant: pet.variant, index, node, x: null, y: null,
      pose: "", left: false, rest: "" };
  }

  function setPose(pet, pose, left) {
    pet.left = left;
    pet.node.classList.toggle("face-left", left);
    if (pet.pose === pose) return;
    pet.pose = pose;
    pet.node.replaceChildren(drawPet(pet.kind, pet.variant, pose));
    pet.node.dataset.pose = pose;
  }

  // 주인들 [{key, node, pets: [{item_id, variant}]}] (나 먼저, 그다음 들어온 순서). 화면의 동물을 맞춘다
  function sync(list) {
    const live = list.filter((owner) => owner?.node?.isConnected);
    const groups = live.map((owner) => (owner.pets || []).filter(kindOf).map((pet) => ({ owner: owner.key, pet })));
    const chosen = choosePets(groups);
    const wanted = new Map();
    for (const { owner, pet } of chosen) {
      const index = [...wanted.values()].filter((entry) => entry.owner === owner && kindOf(entry.pet) !== FLYER)
        .length;
      wanted.set(`${owner}:${pet.item_id}`, { owner, pet, index });
    }
    for (const owner of live) {
      const known = owners.get(owner.key);
      if (known && known.node === owner.node) continue;
      owners.set(owner.key, { node: owner.node, history: [], stillSince: performance.now(), side: -1 });
    }
    for (const key of [...owners.keys()]) if (!live.some((owner) => owner.key === key)) owners.delete(key);
    for (const [key, pet] of [...herd]) {
      const want = wanted.get(key);
      if (!want || want.pet.variant !== pet.variant) {
        pet.node.remove();
        herd.delete(key);
      }
    }
    for (const [key, { owner, pet, index }] of wanted) {
      const known = herd.get(key);
      if (known) known.index = index;
      else herd.set(key, makePet(key, owner, pet, index));
    }
    tick();
  }

  // 주인 발밑 가운데(layer 기준 px)와 키
  function ownerAt(owner, base) {
    const svg = owner.node.querySelector(":scope > svg.char") || owner.node;
    const rect = svg.getBoundingClientRect();
    return { x: rect.left + rect.width / 2 - base.left, y: rect.bottom - base.top, height: rect.height };
  }

  function track(owner, now, at) {
    const last = owner.history[owner.history.length - 1];
    const moved = !last || Math.hypot(at.x - last.x, at.y - last.y) > MOVE_EPS_PX;
    if (!last) {
      owner.stillSince = now - STILL_MS;  // 처음 보일 때는 이미 옆에 앉아 있다
    } else if (moved) {
      if (Math.abs(at.x - last.x) > MOVE_EPS_PX) owner.side = at.x > last.x ? -1 : 1;
      owner.stillSince = now;
    }
    if (moved) {
      owner.history.push({ x: at.x, y: at.y });
      if (owner.history.length > HISTORY) owner.history.shift();
    }
    return reduced() || now - owner.stillSince >= STILL_MS;
  }

  function moveTo(pet, spot) {
    if (pet.x === spot.x && pet.y === spot.y) return;
    pet.x = spot.x;
    pet.y = spot.y;
    placeAt(pet.node, spot.x, spot.y);
  }

  function shoulder(pet, at, owner, rem) {
    const side = -owner.side;
    setPose(pet, REST_POSES.parrot[0], side < 0);
    moveTo(pet, { x: at.x + side * rem * SHOULDER_X_REM, y: at.y - at.height * SHOULDER_Y });
  }

  // 쉬는 쪽: 의자에 앉은 주인(매점 .seated)은 등 쪽, 아니면 걸어온 쪽
  function restSide(owner) {
    if (!owner.node.classList.contains("seated")) return owner.side;
    return owner.node.classList.contains("face-left") ? 1 : -1;
  }

  // 주인이 서 있으면 옆에서 쉬고, 걷고 있으면 지나간 길을 늦게 밟는다
  function follow(pet, at, owner, still, rem) {
    if (still) {
      const spot = restSpot(at, pet.index, restSide(owner), rem);
      spot.x = clamp(spot.x, rem * EDGE_REM, layer.clientWidth - rem * EDGE_REM);
      if (!pet.rest || reduced()) {
        const choices = REST_POSES[pet.kind] || [REDUCED_POSE];
        pet.rest = reduced() ? REDUCED_POSE : choices[Math.floor(Math.random() * choices.length)];
      }
      setPose(pet, pet.rest, spot.x > at.x);
      moveTo(pet, spot);
      return;
    }
    pet.rest = "";
    const back = owner.history.length - 1 - (pet.index + 1) * LAG_TICKS;
    const spot = owner.history[Math.max(0, back)];
    setPose(pet, "walk", pet.x !== null && spot.x !== pet.x ? spot.x < pet.x : pet.left);
    moveTo(pet, spot);
  }

  function tick() {
    if (!herd.size) return;
    const now = performance.now();
    const base = layer.getBoundingClientRect();
    const rem = remPx();
    const states = new Map();
    for (const [key, owner] of owners) {
      if (!owner.node.isConnected) continue;
      const at = ownerAt(owner, base);
      const away = Number(getComputedStyle(owner.node).opacity) < HIDDEN_OPACITY;
      states.set(key, { at, still: track(owner, now, at), away });
    }
    for (const [key, pet] of [...herd]) {
      const state = states.get(pet.owner);
      if (!state) {
        pet.node.remove();
        herd.delete(key);
        continue;
      }
      pet.node.classList.toggle("pet-away", state.away);
      const owner = owners.get(pet.owner);
      if (pet.kind === FLYER) shoulder(pet, state.at, owner, rem);
      else follow(pet, state.at, owner, state.still, rem);
    }
  }

  setInterval(() => {
    if (!document.hidden) tick();
  }, TICK_MS);
  return { sync };
}
