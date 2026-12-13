// 쉼터 바닥 칸 계산 (8차 2단계 F87·F88): DOM 을 모르는 순수 함수만.
// 쉼터 바닥은 가로 cols × 세로 rows 칸(넓은 화면 64 × 12, 한 칸 = 1rem = 가구 그림 4픽셀)이다.
// 가구 piece = { id, x, y, w, d } — 왼쪽 위 칸 (x, y) 부터 너비 w × 깊이 d 칸을 차지한다.
// 칸 cell = { c, r } (가로, 세로). 막힌 칸 집합은 "c,r" 글자로 둔다.

export const LOUNGE_COLS = 64;
export const LOUNGE_ROWS = 12;
export const ART_PER_CELL = 4;  // 가구 그림 4픽셀 = 바닥 한 칸
const AUTO_GAP = 1;              // 저절로 놓을 때 다른 가구와 띄우는 칸 (서버 room_layout.AUTO_GAP 와 같다)
const STEPS = [[1, 0], [-1, 0], [0, 1], [0, -1]];

export const cellKey = (cell) => `${cell.c},${cell.r}`;

function overlaps(a, b, gap = 0) {
  return a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.d + gap && b.y < a.y + a.d + gap;
}

export function insideFloor(box, cols, rows) {
  return box.x >= 0 && box.y >= 0 && box.x + box.w <= cols && box.y + box.d <= rows;
}

// 옮기기 모드의 놓을 수 있는지: 바닥 안이고 다른 가구와 겹치지 않는다(맞닿음은 괜찮다)
export function fits(box, others, cols, rows) {
  return insideFloor(box, cols, rows) && !others.some((other) => overlaps(box, other));
}

// 위 줄부터, 같은 줄이면 왼쪽부터 첫 빈자리(한 칸 띄움). 없으면 null
export function freeSpot(taken, w, d, cols, rows) {
  for (let y = 0; y + d <= rows; y += 1) {
    for (let x = 0; x + w <= cols; x += 1) {
      if (!taken.some((other) => overlaps({ x, y, w, d }, other, AUTO_GAP))) return { x, y };
    }
  }
  return null;
}

// 좁은 화면: 저장된 자리 순서(위 → 아래, 왼쪽 → 오른쪽)대로 cols 칸 너비에 첫 빈자리로 다시 놓는다.
// 줄이 모자라면 아래로 늘린다. { pieces: 새 자리, rows }
export function packLayout(pieces, cols) {
  const ordered = [...pieces].sort((a, b) => a.y - b.y || a.x - b.x);
  const placed = [];
  let rows = LOUNGE_ROWS;
  for (const piece of ordered) {
    const w = Math.min(piece.w, cols);
    let spot = freeSpot(placed, w, piece.d, cols, rows);
    while (!spot) {
      rows += piece.d + AUTO_GAP;
      spot = freeSpot(placed, w, piece.d, cols, rows);
    }
    placed.push({ ...piece, ...spot });
  }
  const used = Math.max(0, ...placed.map((piece) => piece.y + piece.d));
  return { pieces: placed, rows: Math.max(LOUNGE_ROWS, used + AUTO_GAP) };
}

export function blockedCells(pieces) {
  const blocked = new Set();
  for (const piece of pieces) {
    for (let c = piece.x; c < piece.x + piece.w; c += 1) {
      for (let r = piece.y; r < piece.y + piece.d; r += 1) blocked.add(cellKey({ c, r }));
    }
  }
  return blocked;
}

const open = (blocked, cols, rows, { c, r }) => c >= 0 && r >= 0 && c < cols && r < rows
  && !blocked.has(cellKey({ c, r }));

// 맨 윗줄의 빈 칸(책상 바닥에서 내려오는 입구)에서 갈 수 있는 칸 모두
export function reachable(blocked, cols, rows) {
  const seen = new Set();
  const queue = [];
  for (let c = 0; c < cols; c += 1) {
    if (open(blocked, cols, rows, { c, r: 0 })) {
      seen.add(cellKey({ c, r: 0 }));
      queue.push({ c, r: 0 });
    }
  }
  while (queue.length) {
    const at = queue.shift();
    for (const [dc, dr] of STEPS) {
      const cell = { c: at.c + dc, r: at.r + dr };
      if (open(blocked, cols, rows, cell) && !seen.has(cellKey(cell))) {
        seen.add(cellKey(cell));
        queue.push(cell);
      }
    }
  }
  return seen;
}

// 4방향 A*: 막히지 않은 칸만 지나는 가장 짧은 길(from·to 포함). 같은 길이면 꺾임이 적은 쪽. 길이 없으면 null.
// 칸 수가 64 × 12 = 768 이라 열린 목록을 배열로 둬도 충분히 빠르다
export function findPath(blocked, cols, rows, from, to) {
  if (!open(blocked, cols, rows, from) || !open(blocked, cols, rows, to)) return null;
  const guess = (cell) => Math.abs(cell.c - to.c) + Math.abs(cell.r - to.r);
  const start = { ...from, cost: 0, turns: 0, dir: null, prev: null };
  const best = new Map([[cellKey(from), start]]);
  const frontier = [start];
  while (frontier.length) {
    frontier.sort((a, b) => a.cost + guess(a) - (b.cost + guess(b)) || a.turns - b.turns);
    const at = frontier.shift();
    if (at.c === to.c && at.r === to.r) return pathOf(at);
    for (const [dc, dr] of STEPS) {
      const cell = { c: at.c + dc, r: at.r + dr };
      if (!open(blocked, cols, rows, cell)) continue;
      const dir = `${dc},${dr}`;
      const node = { ...cell, cost: at.cost + 1, turns: at.turns + (at.dir && at.dir !== dir ? 1 : 0), dir, prev: at };
      const known = best.get(cellKey(cell));
      if (known && (known.cost < node.cost || (known.cost === node.cost && known.turns <= node.turns))) continue;
      best.set(cellKey(cell), node);
      frontier.push(node);
    }
  }
  return null;
}

function pathOf(end) {
  const cells = [];
  for (let node = end; node; node = node.prev) cells.unshift({ c: node.c, r: node.r });
  return cells;
}

// 꺾이는 칸과 끝 칸만 (가로·세로로 곧게 걷게). 첫 칸은 지금 서 있는 곳이라 뺀다
export function corners(path) {
  if (!path || path.length < 2) return [];
  return path.slice(1).filter((cell, index, rest) => {
    const before = index === 0 ? path[0] : rest[index - 1];
    const after = rest[index + 1];
    if (!after) return true;
    return (cell.c - before.c !== after.c - cell.c) || (cell.r - before.r !== after.r - cell.r);
  });
}

// cell 에서 가장 가까운(칸 거리) 빈 칸. 갈 수 있는 칸 집합(ok)이 있으면 그 안에서
export function nearestFree(blocked, cols, rows, cell, ok = null) {
  let best = null;
  for (let c = 0; c < cols; c += 1) {
    for (let r = 0; r < rows; r += 1) {
      const candidate = { c, r };
      if (!open(blocked, cols, rows, candidate) || (ok && !ok.has(cellKey(candidate)))) continue;
      const distance = Math.abs(c - cell.c) + Math.abs(r - cell.r);
      if (!best || distance < best.distance) best = { ...candidate, distance };
    }
  }
  return best && { c: best.c, r: best.r };
}

// 가구를 쓰는 자리(칸): 앉는 자리·올라가는 자리는 그 그림 칸 바로 아래 바닥 칸에서 오르고,
// 앞은 가운데 열의 바로 아래 칸, 옆은 오른쪽 바로 옆(아랫줄). 갈 수 없는 칸이면 뺀다(null·빈 목록)
export function useSpots(piece, art, ok) {
  const below = piece.y + piece.d;
  const usable = (cell) => (ok.has(cellKey(cell)) ? cell : null);
  if (art.turned) return sideSpots(piece, art, usable);
  const column = (artX) => piece.x + Math.min(piece.w - 1, Math.floor(artX / ART_PER_CELL));
  const seats = (art.seats || []).map((artX) => ({ artX, ground: usable({ c: column(artX), r: below }) }))
    .filter((seat) => seat.ground);
  const perches = (art.perches || []).map((at) => ({ at, ground: usable({ c: column(at[0]), r: below }) }))
    .filter((perch) => perch.ground);
  const den = art.den ? { at: art.den, ground: usable({ c: column(art.den[0]), r: below }) } : null;
  return {
    seats,
    perches,
    den: den?.ground ? den : null,
    front: usable({ c: piece.x + Math.floor((piece.w - 1) / 2), r: below }),
    ...besideSpots(piece, usable),
  };
}

// 가구 오른쪽 옆·왼쪽 옆 칸 (아랫줄). 왼쪽은 탁구처럼 양 끝에서 마주 볼 때
function besideSpots(piece, usable) {
  return {
    side: usable({ c: piece.x + piece.w, r: piece.y + piece.d - 1 }),
    leftSide: usable({ c: piece.x - 1, r: piece.y + piece.d - 1 }),
  };
}

// 옆으로 돌린 가구(8차 F92): 앉는 자리·올라가는 자리는 그림 위 점 [x, y], 바닥 칸은 가구가 보는 쪽 바로 옆 칸
// (오른쪽 보기면 오른쪽 옆 줄, 왼쪽 보기면 왼쪽 옆 줄). 그 점이 그림 밑선에서 몇 칸 위인지로 같은 줄을 찾는다
function sideSpots(piece, art, usable) {
  const height = art.rows.length;
  const besideColumn = piece.facing === "left" ? piece.x - 1 : piece.x + piece.w;
  const row = ([, artY]) => {
    const fromBottom = (height - artY) / ART_PER_CELL;
    return Math.min(piece.y + piece.d - 1, Math.max(piece.y, Math.floor(piece.y + piece.d - fromBottom)));
  };
  const spot = (at) => ({ at, ground: usable({ c: besideColumn, r: row(at) }) });
  const middleRow = piece.y + Math.floor(piece.d / 2);
  return {
    seats: (art.seats || []).map(spot).filter((seat) => seat.ground),
    perches: (art.perches || []).map(spot).filter((perch) => perch.ground),
    den: null,
    front: usable({ c: besideColumn, r: middleRow }),
    ...besideSpots(piece, usable),
  };
}
