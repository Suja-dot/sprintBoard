// 복도·매점에 함께 있기 공용 신호 (F25, 4차 F56): 3초마다 POST /api/hall/here 로 '지금 여기 있다'를 알리고
// 같은 장소의 다른 사람들을 받는다. 복도(lobby.js)는 본문 없이(place 는 서버 기본값 hall), 매점(shop-people.js)은
// {place: "shop", browsing} 을 보낸다. 떠날 때는 /api/hall/leave 를 한 번만 보낸다.
// 신호는 한 번에 하나만 보내고(beat: 보내는 중인 신호), 떠날 때는 보내던 신호가 끝난 뒤에 나가기를 보낸다 —
// 늦게 도착한 신호가 나가기 뒤에 다시 줄을 만들지 않게.

import { api, sendOnLeave } from "./api.js";

export const BEAT_MS = 3000;  // 서버는 15초 소식이 없으면 뺀다

// body(): 보낼 본문, onPeople(people): 같은 장소의 다른 사람들(들어온 순서)
export function createPresenceLoop({ body = () => ({}), onPeople }) {
  const state = { leaving: false, left: false, beat: null };

  async function send() {
    try {
      const { people } = await api("/api/hall/here", { method: "POST", body: body() });
      if (!state.leaving) onPeople(people);
    } catch (error) {
      // 잠깐 끊긴 것은 3초 뒤 다음 신호로 다시 받으므로 알림 대신 기록만 남긴다
      console.warn("함께 있기 신호 실패:", error.message);
    }
  }

  // 탭이 안 보이거나 앞 신호의 답을 아직 못 받았으면 보내지 않는다(15초 뒤 다른 사람 화면에서 빠진다)
  function beat() {
    if (document.hidden || state.leaving || state.beat) return;
    state.beat = send().finally(() => {
      state.beat = null;
    });
  }

  // 떠나기 시작했다(문·계단으로 걸어가는 중): 신호를 멈춘다
  function stop() {
    state.leaving = true;
  }

  // 떠났다: 다른 사람 화면에서 바로 빠지게 알린다(페이지를 떠나는 중에도 끝까지 보낸다)
  function leave() {
    state.leaving = true;
    if (state.left) return;
    state.left = true;
    sendOnLeave("/api/hall/leave", {});
  }

  // 보내던 신호가 끝나기를 기다렸다가 나가기를 알리고 href 로 간다
  async function leaveThen(href) {
    state.leaving = true;
    if (state.beat) await state.beat;
    leave();
    window.location.href = href;
  }

  // 탭을 닫거나 다른 주소로 가면 바로 빠진다. 탭이 다시 보이면 곧장 신호를 보낸다
  function start() {
    beat();
    setInterval(beat, BEAT_MS);
    window.addEventListener("pagehide", leave);
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) beat();
    });
  }

  return { start, beat, stop, leave, leaveThen, isLeaving: () => state.leaving };
}
