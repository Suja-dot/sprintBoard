// 로그인·가입 화면.

import { api, showError } from "./api.js";
import { drawCharacter } from "./character.js";

const HERO = [
  { species: "cat", hair_style: "none", accessory: "ribbon", colors: { skin: "#fff1d6", hair: "#f4a259", outfit: "#ffd6a5" } },
  { species: "human", hair_style: "bun", accessory: "glasses", colors: { skin: "#ffe8d6", hair: "#8a5a44", outfit: "#d7c3f4" } },
  { species: "bear", hair_style: "none", accessory: "headset", colors: { skin: "#e9c9a8", hair: "#a47551", outfit: "#9bd5c0" } },
];

function drawHero() {
  const hero = document.getElementById("auth-hero");
  if (hero) hero.replaceChildren(...HERO.map((character) => drawCharacter(character, "sitting")));
}

function wireForm(formId, path, buildBody) {
  const form = document.getElementById(formId);
  if (!form) return;
  const error = document.getElementById("form-error");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    const fields = Object.fromEntries(new FormData(form));
    const body = buildBody(fields);
    if (typeof body === "string") {
      error.textContent = body;
      return;
    }
    try {
      await api(path, { method: "POST", body });
      window.location.href = "/";
    } catch (err) {
      showError(error, err);
    }
  });
}

drawHero();
wireForm("login-form", "/api/login", (fields) => ({ login_id: fields.login_id, password: fields.password }));
wireForm("signup-form", "/api/signup", (fields) => {
  if (fields.password !== fields.password2) return "두 비밀번호가 달라요.";
  return { login_id: fields.login_id, name: fields.name, password: fields.password };
});
