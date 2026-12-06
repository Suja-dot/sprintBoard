// 도트 캐릭터 걷기: 발밑 가운데(x, y)를 기준점으로 놓고, 칸 단위(steps)로 뚝뚝 끊어 옮긴다.
// 교실(wander.js)과 복도(lobby.js)가 함께 쓴다.

const STEP_MS = 150;
const SPEED_REM_PER_S = 3.2;

// 걷는 방향에 맞는 모습: 옆으로 더 많이 가면 옆모습(왼쪽으로 가면 .face-left 로 뒤집는다),
// 위로 가면 뒷모습, 아래로 가면 앞모습. 게걸음처럼 앞모습으로 옆으로 가지 않는다
export const WALK_POSES = { side: "walking-side", back: "walking-back", front: "walking" };

export function walkFacing(dx, dy) {
  if (Math.abs(dx) >= Math.abs(dy)) return { view: "side", left: dx < 0 };
  return { view: dy < 0 ? "back" : "front", left: false };
}

export function remPx() {
  return parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
}

function anchor(x, y) {
  return `translate(${x}px, ${y}px) translate(-50%, -100%)`;
}

// 바로 그 자리에 둔다. 아래쪽에 선 사람이 앞(위 층)에 보이게 쌓는 순서도 y 로
export function placeAt(node, x, y) {
  node.style.transform = anchor(x, y);
  node.style.setProperty("--z", String(Math.round(y)));
}

// from → to 로 걷는다. 끝나면 true, 중간에 취소되면 false
export async function stepTo(node, from, to, speed = SPEED_REM_PER_S) {
  const distance = Math.hypot(to.x - from.x, to.y - from.y);
  if (distance < 1) {
    placeAt(node, to.x, to.y);
    return true;
  }
  const duration = (distance / (speed * remPx())) * 1000;
  placeAt(node, to.x, to.y);
  node.style.setProperty("--z", String(Math.round(Math.max(from.y, to.y))));
  const animation = node.animate([{ transform: anchor(from.x, from.y) }, { transform: anchor(to.x, to.y) }],
    { duration, easing: `steps(${Math.max(1, Math.round(duration / STEP_MS))})` });
  try {
    await animation.finished;
  } catch {
    return false;
  }
  node.style.setProperty("--z", String(Math.round(to.y)));
  return true;
}
