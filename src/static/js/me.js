// 내 캐릭터 꾸미기 (F34·F37·F38). 탭 셋:
//   바탕   — 빠른 시작 8, 사람(머리 모양·눈·안경) 또는 동물(종·눈·안경·무늬), 색 셋, 사진 얼굴
//   옷장   — 옷·모자·소품·주변 이펙트·걸음 자국 중 가진 것(무료 + 매점에서 산 것)
//   내 책상 — 책상 색·모니터·피규어·마실 것·먹을 것·장식 중 가진 것
// 바탕·옷장은 '캐릭터 저장'(PUT /api/me/character {look}), 책상은 '책상 저장'(PUT /api/me/desk {desk}).
// 비밀번호 바꾸기는 내 정보(/account, 위 막대의 내 이름)에서 한다.

import { api, byId, el, initTopbar, nextTabKey, setTopbarFace, showError, toast } from "./api.js";
import { drawCharacter, HUMAN, NONE } from "./character.js";
import { deskPreview } from "./desk-view.js";
import { deskArt, wearArt } from "./shop-art.js";

const $ = byId;
const COLOR_FIELDS = ["skin", "hair", "outfit"];
const PREVIEW_POSES = [["front", "앞모습"], ["standing-side", "옆모습"], ["standing", "뒷모습"]];
const TABS = ["base", "wardrobe", "desk"];
const LABELS = {
  base: { human: "사람", cat: "고양이", dog: "강아지", bear: "곰", rabbit: "토끼", hamster: "햄스터", penguin: "펭귄",
    fox: "여우", panda: "판다" },
  hair: { short: "짧은 머리", bob: "단발", long: "긴 생머리", ponytail: "포니테일", pigtails: "양갈래", bun: "똥머리",
    curly: "곱슬", spiky: "삐침 머리", buzz: "까까머리", bowl: "바가지 머리" },
  eyes: { round: "동그란 눈", smile: "웃는 눈", sleepy: "졸린 눈", sparkle: "반짝 눈" },
  glasses: { none: "안경 없음", round: "동그란 안경", square: "네모 안경", horn: "뿔테", half: "반달 안경" },
  pattern: { none: "무늬 없음", spots: "얼룩", stripes: "줄무늬", socks: "양말" },
  free: { tshirt: "티셔츠", none: "없음", ribbon: "리본", hat: "베레모", headset: "헤드셋", wood: "나무", laptop: "노트북" },
};
const WEAR_SLOTS = [["outfit", "옷"], ["hat", "모자·소품"], ["effect", "주변 이펙트"], ["trail", "걸음 자국"]];
const DESK_TITLES = { desk_color: "책상 색", monitor: "모니터", figure: "피규어", drink: "마실 것", food: "먹을 것",
  deco: "장식" };
const DESK_ORDER = ["color", "monitor", "figure", "drink", "food", "deco"];  // 책상 칸 (서버 응답의 키 순서와 상관없이)

const state = { catalog: null, character: null, look: null, desk: null, owned: new Set() };

const BASE_KEYS = ["base", "hair", "eyes", "glasses", "pattern", "colors"];

const lookCharacter = (look) => ({ ...state.character, look });
const plainCharacter = (look) => ({ look, has_photo: false });  // 고르기 칸 그림은 사진 얼굴 없이

// --- 고르기 칸 공용: 그림 + 이름 단추, 고른 것은 aria-pressed ----------------------------------------
function choiceGrid(title, options, current, pick) {
  const grid = el("div", { class: "preset-grid choice-grid", role: "group", "aria-label": title },
    ...options.map(({ value, label, art }) => el("button", {
      type: "button", "aria-pressed": value === current ? "true" : "false", onclick: () => pick(value),
    }, art, label)));
  return el("section", { class: "choice-block" }, el("h3", { text: title }), grid);
}

function faceArt(changes) {
  return drawCharacter(plainCharacter({ ...state.look, ...changes }), "face");
}

// --- 바탕 ------------------------------------------------------------------------------------------
function setLook(changes) {
  state.look = { ...state.look, ...changes };
  renderBase();
  renderWardrobe();
  renderPreview();
}

function chooseKind(human) {
  if (human === (state.look.base === HUMAN)) return;
  const firstAnimal = state.catalog.bases.find((base) => base !== HUMAN);
  setLook(human ? { base: HUMAN, hair: state.catalog.hair[0], pattern: NONE } : { base: firstAnimal, hair: NONE });
}

function renderKind() {
  const human = state.look.base === HUMAN;
  $("kind-row").replaceChildren(...[[true, "사람"], [false, "동물"]].map(([value, label]) => el("button", {
    class: "btn btn-small", type: "button", "aria-pressed": value === human ? "true" : "false",
    onclick: () => chooseKind(value),
  }, label)));
}

function baseOptions(key, values) {
  return values.map((value) => ({ value, label: LABELS[key][value], art: faceArt({ [key]: value }) }));
}

function renderBase() {
  renderKind();
  const human = state.look.base === HUMAN;
  const { catalog, look } = state;
  const groups = human
    ? [choiceGrid("머리 모양", baseOptions("hair", catalog.hair), look.hair, (hair) => setLook({ hair }))]
    : [choiceGrid("동물", baseOptions("base", catalog.bases.filter((base) => base !== HUMAN)), look.base,
      (base) => setLook({ base })),
    choiceGrid("무늬", baseOptions("pattern", catalog.patterns), look.pattern, (pattern) => setLook({ pattern }))];
  groups.push(choiceGrid("눈", baseOptions("eyes", catalog.eyes), look.eyes, (eyes) => setLook({ eyes })),
    choiceGrid("안경", baseOptions("glasses", catalog.glasses), look.glasses, (glasses) => setLook({ glasses })));
  $("base-choices").replaceChildren(...groups);
}

// 빠른 시작: 바탕과 색만 그 값으로 채운다 (옷장에서 입은 것은 그대로)
function renderQuick() {
  $("quick-grid").replaceChildren(...Object.values(state.catalog.quick).map((quick) => el("button", {
    type: "button",
    onclick: () => {
      fillColors(quick.look.colors);
      setLook(Object.fromEntries(BASE_KEYS.map((key) => [key, quick.look[key]])));
    },
  }, drawCharacter(plainCharacter(quick.look), "face"), quick.label)));
}

function fillColors(colors) {
  for (const field of COLOR_FIELDS) $(`color-${field}`).value = colors[field];
}

function readColors() {
  state.look = { ...state.look, colors: Object.fromEntries(COLOR_FIELDS.map((key) => [key, $(`color-${key}`).value])) };
}

// --- 옷장·책상: 무료 + 가진 상품 -------------------------------------------------------------------
function ownedOf(slot, free) {
  const bought = state.catalog.items.filter((entry) => entry.slot === slot && state.owned.has(entry.id));
  return [...free.map((value) => ({ value, label: LABELS.free[value] || value })),
    ...bought.map((entry) => ({ value: entry.id, label: entry.label }))];
}

function renderWardrobe() {
  $("wear-choices").replaceChildren(...WEAR_SLOTS.map(([slot, title]) => choiceGrid(title,
    ownedOf(slot, state.catalog.free_wear[slot]).map((option) => ({ ...option,
      art: wearArt(slot, option.value, plainCharacter(state.look)) })),
    state.look[slot], (value) => setLook({ [slot]: value }))));
}

function setDesk(changes) {
  state.desk = { ...state.desk, ...changes };
  renderDesk();
}

function renderDesk() {
  $("desk-choices").replaceChildren(...DESK_ORDER.map((key) => [key, state.catalog.desk_keys[key]])
    .map(([key, slot]) => choiceGrid(DESK_TITLES[slot],
    ownedOf(slot, state.catalog.free_desk[slot]).map((option) => ({ ...option, art: deskArt(slot, option.value) })),
    state.desk[key], (value) => setDesk({ [key]: value }))));
  $("desk-preview").replaceChildren(deskPreview(lookCharacter(state.look), state.desk));
}

// --- 미리보기·탭 -----------------------------------------------------------------------------------
function renderPreview() {
  const character = lookCharacter(state.look);
  $("char-preview").replaceChildren(...PREVIEW_POSES.map(([pose, label]) => el("figure", { class: "char-figure" },
    drawCharacter(character, pose, `${label} 미리보기`), el("figcaption", { text: label }))));
  $("photo-remove").hidden = !state.character.has_photo;
  if (!$("desk-preview").hidden) renderDesk();
}

function showTab(name) {
  const tab = TABS.includes(name) ? name : TABS[0];
  for (const key of TABS) {
    const button = $(`tab-${key}`);
    button.setAttribute("aria-selected", String(key === tab));
    button.tabIndex = key === tab ? 0 : -1;
    $(`panel-${key}`).hidden = key !== tab;
  }
  const desk = tab === "desk";
  $("char-preview").hidden = desk;
  $("desk-preview").hidden = !desk;
  $("char-save").hidden = desk;
  $("desk-save").hidden = !desk;
  $("char-error").textContent = "";
  if (desk) renderDesk();
}

// 탭 목록: 왼쪽·오른쪽 화살표로 옮겨 다닌다
function onTabKey(event) {
  const next = nextTabKey(TABS, event.target.dataset.tab, event.key);
  if (!next) return;
  showTab(next);
  $(`tab-${next}`).focus();
}

// --- 불러오기·저장 ---------------------------------------------------------------------------------
// 캐릭터(바탕·옷장·사진)를 서버 값으로 채운다. 책상은 '책상 저장'으로 따로 저장하므로 여기서 덮지 않는다
// (책상 탭에서 고른 것을 저장하지 않고 캐릭터를 저장해도 고른 책상이 남게)
function fill(character) {
  state.character = character;
  state.look = character.look;
  setTopbarFace(character);  // 위 막대의 내 얼굴도 바로 바꾼다
  fillColors(character.look.colors);
  renderBase();
  renderWardrobe();
  renderPreview();
}

async function saveLook() {
  try {
    const { character } = await api("/api/me/character", { method: "PUT", body: { look: state.look } });
    fill(character);
    toast("캐릭터를 저장했어요.");
  } catch (error) {
    showError($("char-error"), error);
  }
}

async function saveDesk() {
  try {
    const { desk } = await api("/api/me/desk", { method: "PUT", body: { desk: state.desk } });
    state.character = { ...state.character, desk };
    setDesk(desk);
    toast("책상을 저장했어요.");
  } catch (error) {
    showError($("char-error"), error);
  }
}

function showPhotoName() {
  const file = $("photo").files[0];
  $("photo-name").textContent = file ? file.name : "고른 사진 없음";
  $("photo-upload").disabled = !file;
}

async function upload() {
  const file = $("photo").files[0];
  if (!file) {
    $("char-error").textContent = "사진을 먼저 골라 주세요.";
    return;
  }
  const form = new FormData();
  form.append("image", file);
  try {
    const { character } = await api("/api/me/character/image", { method: "POST", form });
    $("photo").value = "";
    showPhotoName();
    fill(character);
    toast("사진 얼굴을 붙였어요.");
  } catch (error) {
    showError($("char-error"), error);
  }
}

async function removePhoto() {
  const { character } = await api("/api/me/character/image", { method: "DELETE" });
  fill(character);
}

function wire() {
  for (const field of COLOR_FIELDS) {
    $(`color-${field}`).addEventListener("input", () => {
      readColors();
      renderPreview();
    });
    $(`color-${field}`).addEventListener("change", () => setLook({}));  // 다 고르면 고르기 칸 그림도 새 색으로
  }
  for (const key of TABS) {
    $(`tab-${key}`).addEventListener("click", () => showTab(key));
    $(`tab-${key}`).addEventListener("keydown", onTabKey);
  }
  $("char-save").addEventListener("click", saveLook);
  $("desk-save").addEventListener("click", saveDesk);
  $("photo").addEventListener("change", showPhotoName);
  $("photo-upload").addEventListener("click", upload);
  $("photo-remove").addEventListener("click", () => removePhoto().catch((error) => showError($("char-error"), error)));
}

async function init() {
  const data = await api("/api/me");
  state.catalog = data.look_catalog;
  state.owned = new Set(data.owned);
  state.desk = data.character.desk;
  fill(data.character);
  renderQuick();
  wire();
  showTab(new URLSearchParams(window.location.search).get("tab"));
}

initTopbar();
init().catch((error) => showError($("char-error"), error));
