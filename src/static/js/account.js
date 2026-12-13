// 내 정보 (6차 F69): 카드 한 장. 아이디는 서버가 그려 주고, 이름·이메일·비밀번호는 줄마다 연필을 눌러
// 그 자리에서 고친다(한 번에 한 줄만 열림). AI API 키 칸은 화면에서 뺐다(서버 API 는 남아 있다).

import { api, byId, errorText, initTopbar, showError, toast } from "./api.js";

const $ = byId;
const ROWS = ["name", "email", "password"];
const ERROR_IDS = { name: "name-error", email: "email-error", password: "pw-error" };

// 위 막대의 내 이름(내 정보로 가는 링크)도 바로 새 이름으로
function showTopbarName(name) {
  const link = document.querySelector(".topbar .name-link");
  if (link?.firstChild?.nodeType === Node.TEXT_NODE) link.firstChild.textContent = name;
}

function showEmail(email) {
  $("email-now").textContent = email || "등록한 이메일이 없어요";
}

function closeRow(key) {
  const form = $(`${key}-form`);
  if (form.hidden) return;
  form.reset();
  form.hidden = true;
  $(ERROR_IDS[key]).textContent = "";
  $(`${key}-show`).hidden = false;
  $(`${key}-edit`).setAttribute("aria-expanded", "false");
}

function openRow(key) {
  ROWS.filter((other) => other !== key).forEach(closeRow);
  $(ERROR_IDS[key]).textContent = "";
  if (key === "name") $("name-input").value = $("name-now").textContent;
  $(`${key}-show`).hidden = true;
  $(`${key}-edit`).setAttribute("aria-expanded", "true");
  const form = $(`${key}-form`);
  form.hidden = false;
  form.querySelector("input").focus();
}

// 저장·취소 뒤에는 연필로 초점을 돌려 키보드로 이어 쓸 수 있게
function finishRow(key) {
  closeRow(key);
  $(`${key}-edit`).focus();
}

// 줄마다 같은 저장 흐름: 오류 지우기 → API → 성공이면 줄 닫고 알림, 실패면 그 폼 안에 오류.
// 요청 동안은 저장 단추를 막고(두 번 보내기 방지), 그사이 줄이 닫혔으면 초점·오류를 건드리지 않는다
async function saveRow(event, key, send) {
  event.preventDefault();
  const form = event.currentTarget;
  const submit = form.querySelector("[type=submit]");
  $(ERROR_IDS[key]).textContent = "";
  submit.disabled = true;
  try {
    toast(await send());
    if (!form.hidden) finishRow(key);
  } catch (error) {
    if (!form.hidden) showError($(ERROR_IDS[key]), error);
  } finally {
    submit.disabled = false;
  }
}

async function sendName() {
  const { user } = await api("/api/me/name", { method: "PUT", body: { name: $("name-input").value } });
  $("name-now").textContent = user.name;
  showTopbarName(user.name);
  return "이름을 바꿨어요.";
}

async function sendPassword() {
  await api("/api/me/password", { method: "PUT", body: { old: $("pw-old").value, new: $("pw-new").value } });
  return "비밀번호를 바꿨어요.";
}

async function sendEmail() {
  const { email } = await api("/api/me/email", {
    method: "PUT", body: { email: $("email-input").value, password: $("email-pw").value },
  });
  showEmail(email);
  return email ? "이메일을 바꿨어요." : "이메일을 지웠어요.";
}

const SENDERS = { name: sendName, email: sendEmail, password: sendPassword };

initTopbar();
ROWS.forEach((key) => {
  const form = $(`${key}-form`);
  $(`${key}-edit`).addEventListener("click", () => openRow(key));
  form.addEventListener("submit", (event) => saveRow(event, key, SENDERS[key]));
  form.querySelector("[data-cancel]").addEventListener("click", () => finishRow(key));
  form.addEventListener("keydown", (event) => {
    if (event.key === "Escape") finishRow(key);
  });
});
// 이메일 칸은 닫혀 있어 그 안의 오류 글이 안 보이므로, 못 불러오면 값 자리에 알린다
api("/api/me").then(({ email }) => showEmail(email)).catch((error) => {
  $("email-now").textContent = `이메일을 불러오지 못했어요 (${errorText(error)})`;
});
