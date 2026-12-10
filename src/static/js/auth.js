// 로그인·가입·비밀번호 찾기·다시 정하기 화면.

import { api, showError } from "./api.js";
import { drawCharacter } from "./character.js";

// 첫 화면의 앉아서 일하는 세 캐릭터 (F34 모습 형식). 2단계 바탕·상점 것을 조금씩 보여 준다
const HERO_LOOK = { eyes: "round", glasses: "none", pattern: "none", outfit: "tshirt", hat: "none", effect: "none",
  trail: "none" };
const HERO = [
  { base: "cat", hair: "none", hat: "ribbon", colors: { skin: "#fff1d6", hair: "#f4a259", outfit: "#ffd6a5" } },
  { base: "human", hair: "bun", glasses: "round", colors: { skin: "#ffe8d6", hair: "#8a5a44", outfit: "#d7c3f4" } },
  { base: "panda", hair: "none", hat: "headset", colors: { skin: "#e9c9a8", hair: "#4a3f4a", outfit: "#9bd5c0" } },
].map((look) => ({ look: { ...HERO_LOOK, ...look }, has_photo: false }));

function drawHero() {
  const hero = document.getElementById("auth-hero");
  if (hero) hero.replaceChildren(...HERO.map((character) => drawCharacter(character, "sitting")));
}

// 서버가 안전한 경로만 넣어 둔 돌아갈 곳(초대 링크 등). 없으면 빈 글자
function nextPath(form) {
  return form.dataset.next || "";
}

// 보내고 성공하면 afterSuccess(form, data) 가 갈 곳(주소)을 돌려준다. 없으면 그 자리에 남는다
function wireForm(formId, path, buildBody, afterSuccess) {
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
      const data = await api(path, { method: "POST", body });
      const target = afterSuccess(form, data);
      if (target) window.location.href = target;
    } catch (err) {
      showError(error, err);
    }
  });
}

// 가입 뒤에는 곧장 복도가 아니라 캐릭터 꾸미기로 (F2). 초대 링크로 왔으면 그곳을 이어서 넘긴다
function afterSignup(form) {
  const next = nextPath(form);
  return `/me?welcome=1${next ? `&next=${encodeURIComponent(next)}` : ""}`;
}

function showDone(form, message) {
  form.hidden = true;
  const done = document.getElementById("form-done");
  done.textContent = message;
  done.hidden = false;
  return "";
}

drawHero();
wireForm("login-form", "/api/login",
  (fields) => ({ login_id: fields.login_id, password: fields.password }),
  (form) => nextPath(form) || "/");
wireForm("signup-form", "/api/signup", (fields) => {
  if (fields.password !== fields.password2) return "두 비밀번호가 달라요.";
  return { login_id: fields.login_id, name: fields.name, email: fields.email, password: fields.password };
}, afterSignup);
wireForm("forgot-form", "/api/password/forgot", (fields) => ({ email: fields.email }),
  (form) => showDone(form, "등록된 주소라면 비밀번호를 다시 정하는 링크를 보냈어요. 메일함(스팸함도)을 확인해 주세요. 링크는 30분 동안 쓸 수 있어요."));
wireForm("reset-form", "/api/password/reset", (fields) => {
  if (fields.password !== fields.password2) return "두 비밀번호가 달라요.";
  const token = new URLSearchParams(window.location.search).get("token") || "";
  return { token, password: fields.password };
}, (form) => showDone(form, "비밀번호를 바꿨어요. 새 비밀번호로 들어가 주세요."));
