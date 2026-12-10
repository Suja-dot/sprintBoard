// 초대 링크 확인 화면 (F33): '참여하기'를 눌러야 참여한다. 참여하면 그 교실로 들어간다.

import { api, byId, initTopbar, showError } from "./api.js";

initTopbar();
const accept = byId("join-accept");
accept?.addEventListener("click", async () => {
  accept.disabled = true;
  try {
    const { project_id: roomId } = await api("/api/join", { method: "POST", body: { code: accept.dataset.code } });
    window.location.href = `/p/${roomId}`;
  } catch (error) {
    showError(byId("join-error"), error);
    accept.disabled = false;
  }
});
