export const WORLD = Object.freeze({ width: 960, height: 600 });

export const OBSTACLES = Object.freeze([
  { x: 250, y: 125, w: 100, h: 72 },
  { x: 365, y: 350, w: 116, h: 64 },
  { x: 535, y: 168, w: 124, h: 76 },
  { x: 700, y: 392, w: 118, h: 72 },
  { x: 778, y: 82, w: 62, h: 96 },
]);

const SHARD_STARTS = [
  { x: 160, y: 430 },
  { x: 415, y: 118 },
  { x: 555, y: 486 },
  { x: 744, y: 268 },
  { x: 866, y: 112 },
];

export function createGame() {
  return {
    mode: "playing",
    player: { x: 88, y: 88, radius: 16, speed: 220 },
    shards: SHARD_STARTS.map((point, index) => ({
      ...point, active: true, phase: index * 1.7,
    })),
    portal: { x: 900, y: 520, radius: 34 },
    collected: 0,
    elapsed: 0,
  };
}

function circleHitsRect(x, y, radius, rect) {
  const nearestX = Math.max(rect.x, Math.min(x, rect.x + rect.w));
  const nearestY = Math.max(rect.y, Math.min(y, rect.y + rect.h));
  const dx = x - nearestX;
  const dy = y - nearestY;
  return dx * dx + dy * dy < radius * radius;
}

function canOccupy(x, y, radius) {
  if (x < radius + 10 || y < radius + 10 ||
      x > WORLD.width - radius - 10 || y > WORLD.height - radius - 10) return false;
  return !OBSTACLES.some(rect => circleHitsRect(x, y, radius, rect));
}

export function stepGame(state, input, deltaSeconds) {
  if (!state || state.mode !== "playing") return state;
  const dt = Math.max(0, Math.min(Number(deltaSeconds) || 0, 0.05));
  state.elapsed += dt;
  let dx = Number(Boolean(input?.right)) - Number(Boolean(input?.left));
  let dy = Number(Boolean(input?.down)) - Number(Boolean(input?.up));
  const magnitude = Math.hypot(dx, dy);
  if (magnitude > 0) { dx /= magnitude; dy /= magnitude; }
  const distance = state.player.speed * dt;
  const nextX = state.player.x + dx * distance;
  const nextY = state.player.y + dy * distance;
  if (canOccupy(nextX, state.player.y, state.player.radius)) state.player.x = nextX;
  if (canOccupy(state.player.x, nextY, state.player.radius)) state.player.y = nextY;

  for (const shard of state.shards) {
    if (shard.active && Math.hypot(state.player.x - shard.x, state.player.y - shard.y) < 29) {
      shard.active = false;
      state.collected += 1;
    }
  }
  if (isPortalOpen(state) &&
      Math.hypot(state.player.x - state.portal.x, state.player.y - state.portal.y) <
        state.player.radius + state.portal.radius) state.mode = "won";
  return state;
}

export function isPortalOpen(state) {
  return Boolean(state && state.collected === state.shards.length);
}
