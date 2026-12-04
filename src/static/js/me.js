// 내 캐릭터 꾸미기(프리셋·색·소품·사진)와 비밀번호 바꾸기.

import { api, el, initTopbar, showError, toast } from "./api.js";
import { drawCharacter } from "./character.js";

const $ = (id) => document.getElementById(id);
const COLOR_FIELDS = ["skin", "hair", "outfit"];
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
  $("char-preview").replaceChildren(drawCharacter(character, "sitting", "일하는 모습"),
    drawCharacter(character, "standing", "보드를 보는 모습"));
  $("photo-remove").hidden = !state.character.has_photo;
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

async function changePassword(event) {
  event.preventDefault();
  $("pw-error").textContent = "";
  try {
    await api("/api/me/password", { method: "PUT", body: { old: $("pw-old").value, new: $("pw-new").value } });
    event.target.reset();
    toast("비밀번호를 바꿨어요.");
  } catch (error) {
    showError($("pw-error"), error);
  }
}

async function init() {
  const data = await api("/api/me");
  state.catalog = data.catalog;
  fill(data.character);
  for (const field of COLOR_FIELDS) $(`color-${field}`).addEventListener("input", renderPreview);
  $("accessory").addEventListener("change", renderPreview);
  $("char-save").addEventListener("click", save);
  $("photo-upload").addEventListener("click", upload);
  $("photo-remove").addEventListener("click", () => removePhoto().catch((error) => showError($("char-error"), error)));
  $("password-form").addEventListener("submit", changePassword);
}

initTopbar();
init().catch((error) => showError($("char-error"), error));
