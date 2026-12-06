// 쓰는 중 알리기: 쓰기 창이 열린 동안 서버에 되풀이해 알려, 내 캐릭터가 그 자리에서 쓰는 모습으로 보인다.
// spot "memo" 는 메모판 앞에서 메모를, "task" 는 화이트보드 앞에서 보드를 보며 할 일 포스트잇을 쓴다.
// 창·탭을 닫으면 바로 거두고, 그마저 못 보내면 서버가 45초 뒤 거둔다.

import { api, sendOnLeave } from "./api.js";

const HEARTBEAT_MS = 20000;  // 서버는 45초 소식이 없으면 쓰는 모습을 거둔다

// onStart: 알린 뒤 내 모습이 바로 바뀌게 보드를 다시 받는다
export function writingSignal(projectId, spot, onStart) {
  const path = `/api/projects/${projectId}/writing`;
  let writing = false;
  let heartbeat = null;

  async function send(value) {
    try {
      await api(path, { method: "POST", body: { spot, writing: value } });
    } catch {
      // 모습 표시일 뿐이라 실패해도 쓰기는 그대로 둔다
    }
  }

  async function start() {
    writing = true;
    clearInterval(heartbeat);
    heartbeat = setInterval(() => send(true), HEARTBEAT_MS);
    await send(true);
    await onStart();
  }

  async function stop() {
    if (!writing) return;
    writing = false;
    clearInterval(heartbeat);
    await send(false);
  }

  window.addEventListener("pagehide", () => {
    if (writing) sendOnLeave(path, { spot, writing: false });
  });

  return { start, stop };
}
