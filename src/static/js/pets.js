// 애완동물 (2026-12-10 3단계, F41): 교실에 놓인 고양이·강아지·햄스터·순록이 사람과 같은 바닥 길(책상 사이 통로·
// 쉼터 칸 바닥에서 가구를 피하는 길 — 8차 F88, wander.js routeAll)로 다니며, 동물마다 행동 목록 BEHAVIORS 의 [행동, 무게, 조건] 에서 무작위로 고른다.
//   고양이: 걷기·식빵·꾹꾹이·하품, 소파가 있으면 올라가 자기, 캣타워가 있으면 올라가기, 일하는 사람 책상(노트북 위)에 눕기
//   강아지: 걷기·꼬리 흔들기·돌아다니는 사람 따라가기·엎드려 자기(강아지 집이 있으면 그 앞에서)
//   햄스터: 케이지가 있으면 케이지 안에서 쳇바퀴·볼 부풀리기(케이지 그림의 ham-* 클래스), 없으면 바닥을 종종걸음
//   순록: 걷기·서 있기 (코가 반짝 — CSS)
//   고양이·강아지가 함께 있으면 가끔 마주 보고(meet), 가끔 나란히 잔다(cuddle)
// 쉬는 사람이 쓰다듬으러 오면(wander.js pet) 그동안 가만히 있는다(hold). 자리·행동은 화면마다 따로 정한다.
// 움직임 줄이기면 각자 집(소파·강아지 집·바닥)에서 자는 모습으로 가만히 있다.
// 4차(F54): 동물은 사람 것이다. 보드 응답의 pets([{owner_id, item_id, variant}], 서버가 참여자 것만 8마리까지)로
// 만들고, 주인 행동을 더한다: 강아지는 돌아다니는 주인을 따라가고(follow-owner), 고양이는 일하는 주인의 책상에
// 올라가며(owner-desk), 앵무새는 주인 머리 옆(어깨)에 앉아 있다가 가끔 한 바퀴 날고 온다(shoulder).
// 토끼는 바닥을 깡충깡충. 금붕어 어항·케이지 안 햄스터는 쉼터(lounge.js)가 그린다.
// 10차(F102·F103): 아기 양·거북이(느림)·고슴도치는 바닥을 걷고 앉고 잔다.

import { el } from "./api.js";
import { cellKey } from "./lounge-grid.js";
import { drawPet, PET_OF_ITEM } from "./room-view.js";
import { between, LANE_EPS_PX, pathLength, pick, placeAt, stepTo, walkPath, watchResize, weightedChoice }
  from "./walk.js";
import { routeAll } from "./wander.js";

const TICK_MS = 900;
const FIRST_WAIT_MS = [1500, 6000];
const SPEED_REM = { cat: 2.4, dog: 3, hamster: 1.6, reindeer: 2, rabbit: 2.6, parrot: 5, lamb: 2.2, turtle: 0.9,
  hedgehog: 1.4 };
const DEFAULT_SPEED_REM = 2.4;
const HOP_SPEED_REM = 6;
const FLY_SPEED_REM = 9;
const LABELS = { cat: "고양이", dog: "강아지", hamster: "햄스터", reindeer: "순록", rabbit: "토끼", parrot: "앵무새",
  lamb: "아기 양", turtle: "거북이", hedgehog: "고슴도치" };
const STAY_MS = { short: [2500, 4000], rest: [5000, 9000], perch: [10000, 18000], nap: [14000, 26000],
  meet: [6000, 10000] };
const REST_POSE = { cat: "sit", dog: "sit", hamster: "sit", reindeer: "stand", rabbit: "sit", parrot: "sit", lamb: "sit",
  turtle: "sit", hedgehog: "sit" };
// 고슴도치는 쓰다듬으면 가시 공처럼 몸을 만다(sleep 그림)
const PETTED_POSE = { cat: "loaf", dog: "wag", hamster: "puff", reindeer: "stand", rabbit: "sit", parrot: "sit",
  lamb: "sit", turtle: "sit", hedgehog: "sleep" };
const MEET_GAP_REM = 1.6;    // 마주 볼 때 가운데에서 각자 떨어진 거리
const CUDDLE_GAP_REM = 0.9;  // 나란히 잘 때
const FOLLOW_GAP_REM = 2;    // 따라간 사람 옆 이만큼
const TRIP_REM = 22;         // 걷기는 이 거리 안쪽 자리를 먼저 고른다
const SPOT_TRIES = 6;
// 올라가 쉬는 자리(pet.at) → 그 자리가 있는 쉼터 가구
const PERCH_PIECES = { sofa: ["sofa"], armchair: ["armchair"], tower: ["cat_tower"], house: ["dog_house"] };
const LOUNGE_SHARE = 0.4;  // 바닥 자리를 고를 때 쉼터 칸 바닥을 고르는 몫 (8차 F88)
const DESK_LIE_REM = 0.35;   // 책상 상판 윗선에서 이만큼 아래가 고양이 밑선 (노트북 위에 엎드림)
const SHOULDER_EPS_REM = 0.5;  // 주인 어깨에서 이만큼 넘게 벗어나면 다시 날아가 앉는다
const LOOP_REM = 2;            // 앵무새가 한 바퀴 날 때 어깨에서 벗어나는 거리

// 동물마다 [행동, 무게, 조건(ctx)] — 조건이 없으면 늘 고를 수 있다
const BEHAVIORS = {
  cat: [["walk", 4], ["loaf", 2], ["knead", 1], ["yawn", 1], ["nap", 1],
    ["sofa", 3, (ctx) => ctx.has("sofa")], ["tower", 3, (ctx) => ctx.has("cat_tower")],
    ["desk", 1, (ctx) => ctx.desks().length > 0], ["ownerDesk", 5, (ctx) => Boolean(ctx.ownerDesk())],
    ["meet", 1, (ctx) => ctx.other("dog")], ["cuddle", 1, (ctx) => ctx.other("dog")]],
  dog: [["walk", 4], ["wag", 2], ["nap", 1], ["follow", 2, (ctx) => ctx.people().length > 0],
    ["followOwner", 6, (ctx) => Boolean(ctx.ownerWalking())],
    ["house", 3, (ctx) => ctx.has("dog_house")], ["meet", 1, (ctx) => ctx.other("cat")]],
  hamster: [["walk", 4], ["sit", 2], ["puff", 1], ["nap", 1]],
  reindeer: [["walk", 3], ["stand", 3], ["nap", 1]],
  rabbit: [["walk", 4], ["sit", 2], ["nap", 1]],
  lamb: [["walk", 4], ["sit", 2], ["nap", 1]],
  turtle: [["walk", 2], ["sit", 3], ["nap", 2]],  // 느리고 오래 쉰다
  hedgehog: [["walk", 4], ["sit", 2], ["nap", 1]],
  parrot: [["shoulder", 8, (ctx) => Boolean(ctx.ownerHead())], ["loop", 1, (ctx) => Boolean(ctx.ownerHead())],
    ["sit", 1]],
};
const FALLBACK_BEHAVIORS = [["walk", 4], ["sit", 2], ["nap", 1]];  // 그림만 더해진 새 동물
const STILL = { loaf: "rest", knead: "short", yawn: "short", wag: "short", sit: "rest", puff: "short",
  stand: "rest", nap: "nap" };
const POSE_OF = { nap: "sleep" };
// 케이지 안 햄스터: 쳇바퀴 달리기·볼 부풀리기·앉기·자기
const CAGE_MODES = [["run", 4], ["puff", 1], ["sit", 2], ["sleep", 2]];
const CAGE_STAY_MS = [5000, 12000];
const PARTNER = { cat: "dog", dog: "cat" };

// 교실 바닥에 다니는 동물인지 (금붕어 어항은 쉼터 가구, 케이지가 있으면 햄스터는 케이지 안)
export function roamingPets(pets, hamsterInCage) {
  return pets.filter((pet) => PET_OF_ITEM[pet.item_id] && !(pet.item_id === "hamster" && hamsterInCage));
}

export const petKey = (pet) => `${pet.owner_id}:${pet.item_id}`;

// layer: #pets, places(): wander 와 같은 자리, lounge: lounge.js, desks(): 일하는 사람 책상 [{memberId, x, top, bottom}],
// people(): 돌아다니는 사람들의 가는 곳 (wander.positions, [{id, x, y, busy}]),
// owner(id): 주인이 지금 그려진 곳 {head: {x, y}, feet: {x, y}} 또는 null, ownerName(id): 이름표용,
// perch: 앵무새가 어깨에 앉을 때 올라가는 층(#wander, 주인보다 앞에 보이게)
export function createPets({ layer, places, lounge, desks, people, reduced, owner, ownerName, perch }) {
  const herd = new Map();  // "주인:상품 id" → 동물
  const cage = { mode: "", until: 0 };
  let paused = false;  // 쉼터 가구 옮기기 모드(8차 F87) 동안

  function setPose(pet, pose, left = pet.left) {
    pet.left = left;
    pet.node.classList.toggle("face-left", left);
    if (pet.pose === pose) return;
    pet.pose = pose;
    pet.node.replaceChildren(drawPet(pet.kind, pet.variant, pose));
    pet.node.dataset.pose = pose;
  }

  function put(pet, spot) {
    pet.x = spot.x;
    pet.y = spot.y;
    placeAt(pet.node, spot.x, spot.y);
  }

  function walk(pet, points) {
    return walkPath(pet, points, SPEED_REM[pet.kind] || DEFAULT_SPEED_REM, (facing) => {
      setPose(pet, "walk", facing.view === "side" ? facing.left : pet.left);
    });
  }

  // 높은 곳(소파·캣타워·책상)이나 강아지 집 앞으로 폴짝
  async function hop(pet, to) {
    const from = { x: pet.x, y: pet.y };
    pet.x = to.x;
    pet.y = to.y;
    return stepTo(pet.node, from, to, HOP_SPEED_REM);
  }

  // 길을 따라 걸어간다. 올라가 있었으면 먼저 내려온다
  async function travel(pet, target, geo) {
    if (pet.ground) {
      const ground = pet.ground;
      pet.ground = null;
      pet.at = "";
      if (!(await hop(pet, ground))) return false;
    }
    return walk(pet, routeAll(pet, target, geo));
  }

  // 바닥 통로(책상 줄 사이·맨 뒤) 위의 자리, 또는 쉼터 칸 바닥의 갈 수 있는 빈 칸. 가까운 곳을 먼저 고른다
  function floorSpot(pet, geo) {
    const ways = geo.corridors.slice(1).map((y) => ({ y, x0: geo.floorX[0], x1: geo.floorX[1] }));
    const somewhere = () => {
      const inLounge = geo.lounge && Math.random() < LOUNGE_SHARE ? geo.lounge.randomSpot() : null;
      if (inLounge) return inLounge;
      const way = pick(ways);
      return { x: between(way.x0, way.x1), y: way.y };
    };
    let best = null;
    for (let tries = 0; tries < SPOT_TRIES; tries += 1) {
      const spot = somewhere();
      const length = pathLength(pet, routeAll(pet, spot, geo));
      if (length <= geo.rem * TRIP_REM) return spot;
      if (!best || length < best.length) best = { ...spot, length };
    }
    return best;
  }

  function stay(pet, pose, kind) {
    setPose(pet, pose);
    pet.until = performance.now() + between(...STAY_MS[kind]);
  }

  function taken(place, self) {
    return [...herd.values()].some((other) => other !== self && other.at === place);
  }

  // 올라가 쉬기: 가구 앞 통로까지 걸어가 폴짝 올라간다 (소파·캣타워·강아지 집·책상)
  async function climb(pet, geo, { place, perch, ground, pose, kind }) {
    if (taken(place, pet) || !(await travel(pet, ground, geo))) return;
    pet.at = place;
    if (!(await hop(pet, perch))) return;
    pet.ground = ground;
    stay(pet, pose, kind);
  }

  function deskSpot(geo, desk = pick(desks())) {
    const ground = { x: desk.x, y: geo.corridors.find((y) => y >= desk.bottom - geo.rem) ?? geo.corridors.at(-1) };
    return { place: `desk-${desk.x}`, perch: { x: desk.x, y: desk.top + geo.rem * DESK_LIE_REM }, ground,
      pose: "loaf", kind: "perch" };
  }

  // 고양이·강아지가 바닥 한곳에서 만나 마주 보거나(meet) 나란히 잔다(cuddle)
  async function together(pet, geo, cuddle) {
    const partner = [...herd.values()].find((other) => other.kind === PARTNER[pet.kind] && !other.busy
      && !other.ground && performance.now() >= other.heldUntil);
    if (!partner) return;
    const spot = floorSpot(pet, geo);
    const gap = geo.rem * (cuddle ? CUDDLE_GAP_REM : MEET_GAP_REM);
    const [first, second] = pet.x <= partner.x ? [pet, partner] : [partner, pet];
    const until = performance.now() + between(...STAY_MS[cuddle ? "nap" : "meet"]);
    partner.busy = true;
    const arrive = async (who, x, left) => {
      if (!(await travel(who, { x, y: spot.y }, geo))) return;
      setPose(who, cuddle ? "sleep" : "sit", cuddle ? false : left);
      who.until = until;
    };
    try {
      await Promise.all([arrive(first, spot.x - gap, false), arrive(second, spot.x + gap, true)]);
    } finally {
      partner.busy = false;
    }
  }

  const ACTIONS = {
    async walk(pet, geo) {
      if (await travel(pet, floorSpot(pet, geo), geo)) stay(pet, REST_POSE[pet.kind], "rest");
    },
    sofa(pet, geo) {
      // 8차(F89): 안락의자에서도 잔다 — 둘 다 있으면 비어 있는 쪽
      const seats = ["sofa", "armchair"].filter((id) => perchOf(geo, id));
      const place = seats.find((id) => !taken(id, pet)) || seats[0];
      const perch = perchOf(geo, place);
      return climb(pet, geo, { place, perch, ground: perch.ground, pose: "sleep", kind: "nap" });
    },
    tower(pet, geo) {
      const perch = pick(geo.lounge.pieces.get("cat_tower").perches);
      return climb(pet, geo, { place: "tower", perch, ground: perch.ground, pose: "loaf", kind: "perch" });
    },
    desk(pet, geo) {
      return climb(pet, geo, deskSpot(geo));
    },
    house(pet, geo) {
      const { den } = geo.lounge.pieces.get("dog_house");
      return climb(pet, geo, { place: "house", perch: den, ground: den.ground, pose: "sleep", kind: "nap" });
    },
    async follow(pet, geo) {
      const person = pick(people());
      const onWay = geo.corridors.some((y) => Math.abs(y - person.y) < LANE_EPS_PX);
      if (!onWay) return;
      const x = Math.max(geo.floorX[0], person.x - geo.rem * FOLLOW_GAP_REM);
      if (await travel(pet, { x, y: person.y }, geo)) stay(pet, "wag", "short");
    },
    meet: (pet, geo) => together(pet, geo, false),
    cuddle: (pet, geo) => together(pet, geo, true),
    // 강아지: 돌아다니는 주인 뒤를 따라가 옆에서 꼬리 흔들기 (follow-owner)
    async followOwner(pet, geo) {
      const person = ownerWalker(pet, geo);
      if (!person) return;
      const x = Math.max(geo.floorX[0], person.x - geo.rem * FOLLOW_GAP_REM);
      if (await travel(pet, { x, y: person.y }, geo)) stay(pet, "wag", "short");
    },
    // 고양이: 일하는 주인 책상 노트북 위에 엎드린다 (owner-desk)
    ownerDesk(pet, geo) {
      const desk = desks().find((one) => one.memberId === pet.ownerId);
      return desk ? climb(pet, geo, deskSpot(geo, desk)) : undefined;
    },
    shoulder: (pet) => toShoulder(pet),
    loop: (pet) => flyLoop(pet),
  };

  function ownerWalker(pet, geo) {
    return people().find((person) => person.id === pet.ownerId
      && geo.corridors.some((y) => Math.abs(y - person.y) < LANE_EPS_PX));
  }

  // --- 앵무새 (shoulder): 주인 머리 옆에 앉아 있다. 주인이 움직이면 날아서 따라가 다시 앉는다 ---------------
  function onPerchLayer(pet, feetY) {
    if (pet.node.parentNode !== perch) perch.append(pet.node);
    pet.node.style.setProperty("--z", String(Math.round(feetY) + 1));  // 주인보다 앞에
  }

  function ownerMoved(pet) {
    const spot = owner(pet.ownerId);
    return Boolean(spot) && Math.hypot(spot.head.x - pet.x, spot.head.y - pet.y) > places().rem * SHOULDER_EPS_REM;
  }

  async function flyTo(pet, to) {
    const from = { x: pet.x, y: pet.y };
    pet.x = to.x;
    pet.y = to.y;
    setPose(pet, "fly", to.x < from.x);
    return stepTo(pet.node, from, to, FLY_SPEED_REM);
  }

  async function toShoulder(pet) {
    const spot = owner(pet.ownerId);
    if (!spot) return;
    pet.at = "shoulder";
    if (ownerMoved(pet) && !(await flyTo(pet, spot.head))) return;
    onPerchLayer(pet, spot.feet.y);
    stay(pet, "sit", "short");
  }

  async function flyLoop(pet) {
    const spot = owner(pet.ownerId);
    if (!spot) return;
    const rem = places().rem;
    const { x, y } = spot.head;
    for (const point of [{ x: x + rem * LOOP_REM, y: y - rem * LOOP_REM }, { x: x - rem * LOOP_REM, y: y - rem }]) {
      if (!(await flyTo(pet, point))) return;
    }
    await toShoulder(pet);
  }

  async function act(pet, action, geo) {
    pet.busy = true;
    try {
      if (ACTIONS[action]) await ACTIONS[action](pet, geo);
      else stay(pet, POSE_OF[action] || action, STILL[action] || "rest");
    } finally {
      pet.busy = false;
      if (pet.until < performance.now()) pet.until = performance.now() + between(...STAY_MS.short);
    }
  }

  // 올라갈 자리(가구에 막혀 갈 수 없는 자리는 lounge.js 가 빼 둔다): 소파·안락의자 첫 자리, 캣타워 아무 자리, 강아지 집
  function perchOf(geo, id) {
    const piece = geo.lounge?.pieces.get(id);
    return piece ? piece.den || piece.perches[0] || null : null;
  }

  function choose(pet, geo) {
    const ctx = {
      has: (id) => Boolean(perchOf(geo, id) || (id === "sofa" && perchOf(geo, "armchair"))),
      desks,
      people: () => people().filter((person) => geo.corridors.some((y) => Math.abs(y - person.y) < LANE_EPS_PX)),
      other: (kind) => [...herd.values()].some((other) => other.kind === kind),
      ownerWalking: () => ownerWalker(pet, geo),
      ownerDesk: () => desks().find((desk) => desk.memberId === pet.ownerId),
      ownerHead: () => owner(pet.ownerId),
    };
    const choices = (BEHAVIORS[pet.kind] || FALLBACK_BEHAVIORS).filter(([, , allowed]) => !allowed || allowed(ctx));
    return weightedChoice(choices.map(([action, weight]) => [action, weight]));
  }

  // 케이지 안 햄스터: 몇 초마다 쳇바퀴·볼 부풀리기·앉기·자기 중 하나 (케이지 그림의 클래스만 바꾼다)
  function tickCage(now) {
    const node = lounge.pieceNode("hamster_cage");
    if (!node || !lounge.hamsterInCage() || now < cage.until) return;
    cage.mode = reduced() ? "sleep" : weightedChoice(CAGE_MODES);
    cage.until = now + between(...CAGE_STAY_MS);
    CAGE_MODES.forEach(([mode]) => node.classList.toggle(`ham-${mode}-on`, mode === cage.mode));
  }

  function tick() {
    if (paused || document.hidden) return;
    const now = performance.now();
    tickCage(now);
    if (reduced()) {
      herd.forEach((pet) => {
        if (pet.kind === "parrot") perchStill(pet);
      });
      return;
    }
    let geo = null;
    for (const pet of herd.values()) {
      if (pet.at === "shoulder" && !pet.busy && ownerMoved(pet)) pet.until = 0;  // 주인이 움직이면 바로 따라 난다
      if (pet.busy || now < pet.until) continue;
      geo ??= places();
      act(pet, choose(pet, geo), geo);
    }
  }

  // 움직임 줄이기: 각자 집에서 자는 모습 (고양이는 소파, 강아지는 강아지 집 앞, 나머지는 바닥)
  function home(pet, geo) {
    if (pet.kind === "cat" && perchOf(geo, "sofa") && !taken("sofa", pet)) {
      pet.at = "sofa";
      return perchOf(geo, "sofa");
    }
    if (pet.kind === "dog" && perchOf(geo, "dog_house")) {
      pet.at = "house";
      return perchOf(geo, "dog_house");
    }
    return floorSpot(pet, geo);
  }

  // 앵무새를 주인 어깨에 바로 앉힌다 (처음 나타날 때, 움직임 줄이기면 주인이 움직일 때마다)
  function perchStill(pet) {
    const spot = owner(pet.ownerId);
    if (!spot) return false;
    pet.at = "shoulder";
    put(pet, spot.head);
    onPerchLayer(pet, spot.feet.y);
    setPose(pet, "sit");
    return true;
  }

  function settle(pet, geo) {
    pet.plan += 1;
    pet.node.getAnimations().forEach((animation) => animation.cancel());
    pet.ground = null;
    pet.at = "";
    pet.busy = false;
    if (pet.kind === "parrot" && perchStill(pet)) {  // 앵무새는 처음부터 주인 어깨에
      pet.until = performance.now() + between(...FIRST_WAIT_MS);
      return;
    }
    if (pet.node.parentNode !== layer) layer.append(pet.node);
    if (reduced()) {
      put(pet, home(pet, geo));
      setPose(pet, "sleep");
      return;
    }
    put(pet, floorSpot(pet, geo));
    setPose(pet, REST_POSE[pet.kind]);
    pet.until = performance.now() + between(...FIRST_WAIT_MS);
  }

  function add(item, geo) {
    const kind = PET_OF_ITEM[item.item_id];
    const name = ownerName(item.owner_id);
    const node = el("div", { class: `pet pet-${kind}`, role: "img",
      "aria-label": name ? `${name}의 ${LABELS[kind] || "동물"}` : LABELS[kind] || "동물" });
    const pet = { key: petKey(item), ownerId: item.owner_id, kind, variant: item.variant, node, x: 0, y: 0, pose: "",
      left: false, plan: 0, gone: false, busy: false, until: 0, heldUntil: 0, ground: null, at: "" };
    herd.set(pet.key, pet);
    layer.append(node);
    settle(pet, geo);
  }

  function remove(pet) {
    pet.gone = true;
    pet.node.getAnimations().forEach((animation) => animation.cancel());
    pet.node.remove();
    herd.delete(pet.key);
  }

  // 보드 응답의 pets 로 맞춘다 (4차 F54): 새로 온 동물은 바닥에 나타나고, 주인이 나갔거나 고르지 않은 동물은
  // 사라지고, 털색이 바뀌면 다시 그린다. 케이지가 있으면 햄스터는 케이지 안에(lounge.js) 있어 바닥에는 없다
  function sync(pets = []) {
    const wanted = roamingPets(pets, lounge.hamsterInCage());
    const keys = new Set(wanted.map(petKey));
    [...herd.values()].filter((pet) => !keys.has(pet.key)).forEach(remove);
    let geo = null;
    for (const item of wanted) {
      const pet = herd.get(petKey(item));
      if (!pet) {
        geo ??= places();
        add(item, geo);
      } else if (pet.variant !== item.variant) {
        pet.variant = item.variant;
        const pose = pet.pose;
        pet.pose = "";
        setPose(pet, pose);
      }
    }
    cage.until = 0;
    tickCage(performance.now());
  }

  // wander.js 가 쓰다듬을 동물: 바닥 통로에 쉬고 있는(걷지도, 올라가 있지도 않은) 동물
  function restingOnFloor() {
    const geo = places();
    const now = performance.now();
    const onFloor = (pet) => geo.corridors.some((y) => Math.abs(y - pet.y) < LANE_EPS_PX) || geo.lounge?.onFloor(pet);
    return [...herd.values()].filter((pet) => !pet.busy && !pet.ground && !pet.at && now >= pet.heldUntil
      && onFloor(pet)).map((pet) => ({ key: pet.key, x: pet.x, y: pet.y }));
  }

  function hold(key, ms) {
    const pet = herd.get(key);
    if (!pet) return;
    const until = performance.now() + ms;
    pet.heldUntil = until;
    pet.until = Math.max(pet.until, until);
    setPose(pet, PETTED_POSE[pet.kind]);
  }

  watchResize(layer, () => {
    if (!herd.size) return;
    const geo = places();
    herd.forEach((pet) => settle(pet, geo));
  });
  setInterval(tick, TICK_MS);

  // 쉼터 가구 옮기기 모드(8차 F87): 쉼터에 있는 동물은 숨기고 멈춘다. 끝나면 그 동물들은 바닥에 다시 자리 잡는다
  function pause(on) {
    paused = on;
    const geo = places();
    herd.forEach((pet) => {
      const inLounge = Boolean(geo.lounge?.cellOf(pet)) || Boolean(PERCH_PIECES[pet.at]);
      if (on) pet.node.hidden = inLounge;
      else if (pet.node.hidden) {
        pet.node.hidden = false;
        settle(pet, geo);
      }
    });
  }

  // 다른 사람이 가구를 옮기거나 넣어 두면: 그 가구 위에서 쉬던 동물과 새 가구 칸에 선 동물은 다시 자리 잡는다
  function refit(moved) {
    if (paused) return;
    const geo = places();
    const lounge = geo.lounge;
    herd.forEach((pet) => {
      const cell = !pet.at && lounge?.cellOf(pet);
      const blocked = cell && !lounge.ok.has(cellKey(cell));
      if (blocked || (PERCH_PIECES[pet.at] || []).some((id) => moved.has(id))) settle(pet, geo);
    });
  }

  return { sync, restingOnFloor, hold, pause, refit };
}

