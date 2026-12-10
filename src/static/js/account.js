// 내 정보: 이름 바꾸기, 비밀번호 바꾸기, 이메일(비밀번호 찾기), AI API 키 등록·바꾸기·지우기 (아이디는 서버가 그려 준다).
// 키는 보내기만 하고 다시 받지 않는다: 서버는 등록됐는지와 끝 네 글자만 알려 준다.

import { api, byId, initTopbar, showError, toast } from "./api.js";

const $ = byId;

// 위 막대의 내 이름(내 정보로 가는 링크)도 바로 새 이름으로
function showTopbarName(name) {
  const link = document.querySelector(".topbar .name-link");
  if (link?.firstChild?.nodeType === Node.TEXT_NODE) link.firstChild.textContent = name;
}

async function changeName(event) {
  event.preventDefault();
  $("name-error").textContent = "";
  try {
    const { user } = await api("/api/me/name", { method: "PUT", body: { name: $("name-input").value } });
    $("name-input").value = user.name;
    showTopbarName(user.name);
    toast("이름을 바꿨어요.");
  } catch (error) {
    showError($("name-error"), error);
  }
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

function showEmail(email) {
  $("email-now").textContent = email ? `지금 이메일: ${email}` : "등록한 이메일이 없어요. 비밀번호를 잊으면 관리자에게 부탁해야 해요.";
}

async function changeEmail(event) {
  event.preventDefault();
  $("email-error").textContent = "";
  try {
    const { email } = await api("/api/me/email", {
      method: "PUT", body: { email: $("email-input").value, password: $("email-pw").value },
    });
    event.target.reset();
    showEmail(email);
    toast("이메일을 바꿨어요.");
  } catch (error) {
    showError($("email-error"), error);
  }
}

function showKeyStatus(status) {
  let text;
  if (!status.registered) {
    text = status.server_key ? "등록한 키가 없어요. 지금은 서버에 설정된 키로 AI 기능을 써요."
      : "등록한 키가 없어요. 키를 등록하면 AI 기능을 쓸 수 있어요.";
  } else if (status.broken) {
    text = "등록한 키를 읽을 수 없어요(서버 설정이 바뀌었어요). 키를 다시 등록해 주세요.";
  } else {
    text = `등록됨 · sk-ant-…${status.hint}`;
  }
  const box = $("ai-key-status");
  box.textContent = text;
  box.classList.toggle("ok", status.registered && !status.broken);
  $("ai-key-label").textContent = status.registered ? "새 키로 바꾸기" : "API 키";
  $("ai-key-save").textContent = status.registered ? "바꾸기" : "등록하기";
  $("ai-key-remove").hidden = !status.registered;
}

async function loadKeyStatus() {
  try {
    showKeyStatus(await api("/api/me/ai-key"));
  } catch (error) {
    showError($("ai-key-error"), error);
  }
}

async function saveKey(event) {
  event.preventDefault();
  $("ai-key-error").textContent = "";
  const input = $("ai-key-input");
  try {
    showKeyStatus(await api("/api/me/ai-key", { method: "PUT", body: { key: input.value } }));
    toast("AI API 키를 등록했어요.");
  } catch (error) {
    showError($("ai-key-error"), error);
  } finally {
    input.value = "";  // 맞든 틀리든 화면에 키를 남겨 두지 않는다
  }
}

async function removeKey() {
  $("ai-key-error").textContent = "";
  try {
    showKeyStatus(await api("/api/me/ai-key", { method: "DELETE" }));
    toast("AI API 키를 지웠어요.");
  } catch (error) {
    showError($("ai-key-error"), error);
  }
}

initTopbar();
$("name-form").addEventListener("submit", changeName);
$("password-form").addEventListener("submit", changePassword);
$("email-form").addEventListener("submit", changeEmail);
$("ai-key-form").addEventListener("submit", saveKey);
$("ai-key-remove").addEventListener("click", removeKey);
loadKeyStatus();
api("/api/me").then(({ email }) => showEmail(email)).catch((error) => showError($("email-error"), error));
