// 서버 API 호출과 작은 DOM 도우미. 사용자 글은 항상 textContent 로 넣는다(HTML 로 해석하지 않음).

const CSRF_HEADER = "X-Requested-With";
const CSRF_VALUE = "sprintboard";
const TOAST_MS = 3200;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

export async function api(path, { method = "GET", body, form } = {}) {
  const headers = { [CSRF_HEADER]: CSRF_VALUE };
  let payload;
  if (form) {
    payload = form;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const response = await fetch(path, { method, headers, body: payload, credentials: "same-origin" });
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
    throw new ApiError(data.error || "문제가 생겼어요. 다시 해 주세요.", response.status);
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
}

export function showError(target, error) {
  target.textContent = error instanceof ApiError ? error.message : "문제가 생겼어요.";
}

export const byId = (id) => document.getElementById(id);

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
