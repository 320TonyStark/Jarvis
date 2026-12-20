export const WORLD = Object.freeze({ width: 960, height: 600 });
const PLATFORM_LAYOUT = [
  { x: 0, y: 560, w: 960, h: 40 },
  { x: 145, y: 468, w: 150, h: 18 },
  { x: 350, y: 385, w: 145, h: 18 },
  { x: 565, y: 305, w: 140, h: 18 },
  { x: 770, y: 225, w: 160, h: 18 },
  { x: 410, y: 500, w: 115, h: 16, moving: true, amplitude: 75, speed: 1.1, phase: 0 },
];
const TOKEN_LAYOUT = [
  { x: 205, y: 432 }, { x: 405, y: 349 }, { x: 625, y: 269 },
  { x: 825, y: 189 }, { x: 475, y: 465 }, { x: 710, y: 520 },
];
export function createGame() {
  return {
    mode: "playing", elapsed: 0, collected: 0,
    player: { x: 54, y: 510, w: 26, h: 38, vx: 0, vy: 0, grounded: false, jumpHeld: false },
    platforms: PLATFORM_LAYOUT.map((p, i) => ({ ...p, id: i, baseX: p.x })),
    tokens: TOKEN_LAYOUT.map((p, i) => ({ ...p, active: true, phase: i * 1.3 })),
    beacon: { x: 888, y: 174, w: 36, h: 50 },
    checkpoint: { x: 54, y: 510 },
  };
}
function overlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}
export function stepGame(game, input, dtValue) {
  if (!game || game.mode !== "playing") return game;
  const dt = Math.max(0, Math.min(Number(dtValue) || 0, 1 / 30));
  game.elapsed += dt;
  for (const platform of game.platforms) {
    if (platform.moving) platform.x = platform.baseX + Math.sin(game.elapsed * platform.speed + platform.phase) * platform.amplitude;
  }

  const p = game.player;
  const direction = Number(Boolean(input?.right)) - Number(Boolean(input?.left));
  const target = direction * 270;
  p.vx += (target - p.vx) * Math.min(1, 12 * dt);
  if (!direction) p.vx *= Math.max(0, 1 - 8 * dt);
  if (input?.jump && !p.jumpHeld && p.grounded) {
    p.vy = -560;
    p.grounded = false;
  }
  p.jumpHeld = Boolean(input?.jump);

  const oldX = p.x;
  p.x += p.vx * dt;
  for (const platform of game.platforms) {
    if (!overlap(p, platform)) continue;
    const standingOnTop = p.y + p.h <= platform.y + 4;
    const belowPlatform = p.y >= platform.y + platform.h - 4;
    if (standingOnTop || belowPlatform) continue;
    if (p.vx > 0 && oldX + p.w <= platform.x + 2) p.x = platform.x - p.w;
    else if (p.vx < 0 && oldX >= platform.x + platform.w - 2) p.x = platform.x + platform.w;
    p.vx = 0;
  }
  p.x = Math.max(0, Math.min(WORLD.width - p.w, p.x));

  const oldY = p.y;
  p.vy += 1450 * dt;
  p.y += p.vy * dt;
  p.grounded = false;
  for (const platform of game.platforms) {
    if (!overlap(p, platform)) continue;
    if (p.vy >= 0 && oldY + p.h <= platform.y + 8) {
      p.y = platform.y - p.h;
      p.vy = 0;
      p.grounded = true;
    } else if (p.vy < 0 && oldY >= platform.y + platform.h - 8) {
      p.y = platform.y + platform.h;
      p.vy = 0;
    }
  }

  if (p.y > WORLD.height + 90) {
    p.x = game.checkpoint.x;
    p.y = game.checkpoint.y;
    p.vx = 0;
    p.vy = 0;
    p.grounded = false;
  }

  for (const token of game.tokens) {
    if (!token.active) continue;
    const cx = p.x + p.w / 2, cy = p.y + p.h / 2;
    if (Math.hypot(cx - token.x, cy - token.y) < 28) {
      token.active = false;
      game.collected += 1;
    }
  }
  if (game.collected === game.tokens.length && overlap(p, game.beacon)) game.mode = "won";
  return game;
}
export function isBeaconOpen(game) {
  return Boolean(game && game.collected === game.tokens.length);
}
