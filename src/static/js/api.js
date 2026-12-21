// 서버 API 호출과 작은 DOM 도우미. 사용자 글은 항상 textContent 로 넣는다(HTML 로 해석하지 않음).

const CSRF_HEADER = "X-Requested-With";
const CSRF_VALUE = "sprintboard";
const TOAST_MS = 3200;
const OFFLINE_MESSAGE = "인터넷 연결을 확인하고 다시 해 주세요.";
const unreachableMessage = (status) => `서버에 닿지 못했어요 (HTTP ${status}). 잠시 뒤 다시 해 주세요.`;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

// PATCH·PUT·DELETE 를 막는 네트워크가 있어 POST 로 보내고 원래 방식은 헤더로 알린다 (9차 고침 5, 서버 MethodOverride)
const OVERRIDE_HEADER = "X-HTTP-Method-Override";
const CARRIED_METHODS = ["PATCH", "PUT", "DELETE"];

export async function api(path, { method = "GET", body, form } = {}) {
  const headers = { [CSRF_HEADER]: CSRF_VALUE };
  let sendMethod = method;
  if (CARRIED_METHODS.includes(method)) {
    headers[OVERRIDE_HEADER] = method;
    sendMethod = "POST";
  }
  let payload;
  if (form) {
    payload = form;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, { method: sendMethod, headers, body: payload, credentials: "same-origin" });
  } catch {
    throw new ApiError(OFFLINE_MESSAGE, 0);  // 연결이 끊겨 응답이 아예 없음
  }
  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }
  if (response.status === 401 && !path.startsWith("/api/login")) {
    window.location.href = "/login";
  }
  if (!response.ok) {
    // 우리 서버의 JSON 오류가 아니면(Cloudflare 오류 페이지 등) 코드를 보여 원인을 가린다 (9차 고침 4)
    throw new ApiError(data.error || unreachableMessage(response.status), response.status);
  }
  return data;
}

export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

// 페이지를 떠나는 중에도 끝까지 보내는 요청 (응답은 기다리지 않는다)
export function sendOnLeave(path, body) {
  fetch(path, {
    method: "POST",
    keepalive: true,
    credentials: "same-origin",
    headers: { [CSRF_HEADER]: CSRF_VALUE, "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).catch(() => {});
}

let toastTimer = null;

export function toast(message) {
  const box = document.getElementById("toast");
  if (!box) return;
  box.textContent = message;
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    box.hidden = true;
  }, TOAST_MS);
}

export function formatTime(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  return date.toLocaleString("ko-KR", {
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function initTopbar() {
  const logout = document.getElementById("logout");
  if (!logout) return;
  logout.addEventListener("click", async () => {
    await api("/api/logout", { method: "POST" });
    window.location.href = "/login";
  });
  api("/api/me").then(({ character }) => setTopbarFace(character)).catch(() => {});
  checkIn();
  // 쪽지·공지 단추 (F27·F31): 위 막대가 있는 모든 화면에서
  if (document.getElementById("notes-btn")) import("./notes.js").then(({ initNotes }) => initNotes());
}

// 화면을 열 때 한 번 (9차 F93·F94): 출석 코인과 끝난 스프린트 성적 코인을 받고 받은 것마다 알린다.
// 실패해도 화면은 그대로 쓴다
async function checkIn() {
  try {
    const { coins, gains } = await api("/api/me/check-in", { method: "POST", body: {} });
    setTopbarCoins(coins, false);
    if (!gains.length) return;
    spinCoin();
    toast(gains.map(gainMessage).join(" / "));  // 알림 칸은 하나라 한 줄로 모은다
  } catch (error) {
    console.error("check-in", error);
  }
}

function gainMessage(gain) {
  if (gain.kind === "attendance") return `출석 코인 +${gain.amount}`;
  return `${gain.room} 스프린트 ${gain.sprint_number} 성적 ${gain.grade} · 코인 +${gain.amount}`;
}

function spinCoin() {
  const chip = document.getElementById("coin-chip");
  if (!chip) return;
  chip.classList.remove("coin-gain");
  void chip.offsetWidth;  // 이어서 또 받아도 처음부터 다시 돌게
  chip.classList.add("coin-gain");
}

// 위 막대의 코인 칸을 고친다. 늘었으면(announce) 동전이 한 바퀴 돌고 '코인 +n' 알림
export function setTopbarCoins(total, announce = true) {
  const count = document.getElementById("coin-count");
  if (!count || !Number.isInteger(total)) return;
  const before = Number(count.textContent);
  count.textContent = String(total);
  if (!announce || !Number.isInteger(before) || total <= before) return;
  spinCoin();
  toast(`코인 +${total - before}`);
}

// 위 막대의 '내 캐릭터' 자리에 내 캐릭터 얼굴을 그린다 (캐릭터를 바꾸면 다시 부른다)
export async function setTopbarFace(character) {
  const slot = document.getElementById("me-face");
  if (!slot || !character) return;
  const { miniAvatar } = await import("./character.js");
  slot.replaceChildren(miniAvatar(character, "내 캐릭터"));
}

// 확인 창: 브라우저 기본 팝업(window.confirm) 대신 페이지 안의 도트풍 창. 확인을 누르면 true.
// danger 면 확인 단추가 빨갛고, 처음 눌린 곳(포커스)은 취소다. icon 은 왼쪽에 놓는 작은 도트 그림 주소
let confirmWired = false;

export function askConfirm({ title, message, hint = "", ok = "확인", cancel = "취소", danger = false, icon = null }) {
  const dialog = document.getElementById("confirm-dialog");
  if (!dialog) return Promise.resolve(false);
  const okButton = document.getElementById("confirm-ok");
  const cancelButton = document.getElementById("confirm-cancel");
  if (!confirmWired) {
    confirmWired = true;
    okButton.addEventListener("click", () => dialog.close("ok"));
    cancelButton.addEventListener("click", () => dialog.close("cancel"));
    dialog.querySelectorAll("[data-close]").forEach((button) =>
      button.addEventListener("click", () => dialog.close("cancel")));
  }
  document.getElementById("confirm-title").textContent = title;
  document.getElementById("confirm-message").textContent = message;
  const hintNode = document.getElementById("confirm-hint");
  hintNode.textContent = hint;
  hintNode.hidden = !hint;
  const iconNode = document.getElementById("confirm-icon");
  iconNode.hidden = !icon;
  if (icon) iconNode.src = icon;
  okButton.textContent = ok;
  okButton.className = `btn ${danger ? "btn-danger" : "btn-primary"}`;
  cancelButton.textContent = cancel;
  dialog.returnValue = "";
  dialog.showModal();
  (danger ? cancelButton : okButton).focus();
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "ok"), { once: true });
  });
}

// 서버가 알려 준 글만 그대로 보이고, 그 밖의 오류(네트워크 끊김 등 브라우저 영어 글)는 한 문장으로
export function errorText(error) {
  return error instanceof ApiError ? error.message : "문제가 생겼어요.";
}

export function showError(target, error) {
  target.textContent = errorText(error);
}

export const byId = (id) => document.getElementById(id);

// 탭 목록에서 왼쪽·오른쪽 화살표를 누르면 옮겨 갈 탭 (끝에서는 반대 끝으로). 다른 키면 null
const TAB_STEPS = { ArrowRight: 1, ArrowLeft: -1 };
export function nextTabKey(keys, current, eventKey) {
  const step = TAB_STEPS[eventKey];
  if (!step) return null;
  return keys[(keys.indexOf(current) + step + keys.length) % keys.length];
}

// 대화상자 안의 [data-close] 단추는 그 대화상자를 닫는다.
export function wireDialogCloses() {
  document.querySelectorAll("dialog [data-close]").forEach((button) =>
    button.addEventListener("click", () => button.closest("dialog").close()));
}

// 서버 요청 하나를 하고, 성공하면 알림과 다시 불러오기, 실패하면 errorTarget 에 메시지. 성공 여부를 돌려준다.
export async function act(action, { message, errorTarget, reload }) {
  errorTarget.textContent = "";
  try {
    await action();
    if (message) toast(message);
    if (reload) await reload();
    return true;
  } catch (error) {
    showError(errorTarget, error);
    return false;
  }
}
