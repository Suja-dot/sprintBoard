// 내 캐릭터 꾸미기: 모양(프리셋)·색·소품·사진 얼굴. 미리보기는 앞·옆·뒷모습.
// 비밀번호 바꾸기는 내 정보(/account, 위 막대의 내 이름)에서 한다.

import { api, byId, el, initTopbar, setTopbarFace, showError, toast } from "./api.js";
import { drawCharacter } from "./character.js";

const $ = byId;
const COLOR_FIELDS = ["skin", "hair", "outfit"];
const PREVIEW_POSES = [["front", "앞모습"], ["standing-side", "옆모습"], ["standing", "뒷모습"]];
const state = { catalog: null, character: null };

function draft() {
  const preset = state.catalog.presets[state.character.preset_key];
  return {
    ...state.character,
    species: preset.species,
    hair_style: preset.hair_style,
    colors: Object.fromEntries(COLOR_FIELDS.map((key) => [key, $(`color-${key}`).value])),
    accessory: $("accessory").value,
  };
}

function renderPreview() {
  const character = draft();
  $("char-preview").replaceChildren(...PREVIEW_POSES.map(([pose, label]) => el("figure", { class: "char-figure" },
    drawCharacter(character, pose, `${label} 미리보기`), el("figcaption", { text: label }))));
  $("photo-remove").hidden = !state.character.has_photo;
}

function showPhotoName() {
  const file = $("photo").files[0];
  $("photo-name").textContent = file ? file.name : "고른 사진 없음";
  $("photo-upload").disabled = !file;
}

function choosePreset(key) {
  state.character.preset_key = key;
  const preset = state.catalog.presets[key];
  for (const field of COLOR_FIELDS) $(`color-${field}`).value = preset.colors[field];
  renderPresets();
  renderPreview();
}

function renderPresets() {
  const grid = $("preset-grid");
  grid.replaceChildren(...Object.entries(state.catalog.presets).map(([key, preset]) => el("button", {
    type: "button", "aria-pressed": key === state.character.preset_key ? "true" : "false",
    onclick: () => choosePreset(key),
  }, drawCharacter({ ...preset, accessory: "none", has_photo: false }, "face"), preset.label)));
}

function fill(character) {
  state.character = character;
  setTopbarFace(character);  // 위 막대의 내 얼굴도 바로 바꾼다
  for (const field of COLOR_FIELDS) $(`color-${field}`).value = character.colors[field];
  $("accessory").value = character.accessory;
  renderPresets();
  renderPreview();
}

async function save() {
  const body = { preset_key: state.character.preset_key, colors: draft().colors, accessory: $("accessory").value };
  try {
    const { character } = await api("/api/me/character", { method: "PUT", body });
    fill(character);
    toast("캐릭터를 저장했어요.");
  } catch (error) {
    showError($("char-error"), error);
  }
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

async function init() {
  const data = await api("/api/me");
  state.catalog = data.catalog;
  fill(data.character);
  for (const field of COLOR_FIELDS) $(`color-${field}`).addEventListener("input", renderPreview);
  $("accessory").addEventListener("change", renderPreview);
  $("char-save").addEventListener("click", save);
  $("photo").addEventListener("change", showPhotoName);
  $("photo-upload").addEventListener("click", upload);
  $("photo-remove").addEventListener("click", () => removePhoto().catch((error) => showError($("char-error"), error)));
}

initTopbar();
init().catch((error) => showError($("char-error"), error));
