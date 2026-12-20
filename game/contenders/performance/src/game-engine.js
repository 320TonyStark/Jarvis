export const WORLD = Object.freeze({ width: 960, height: 600, length: 4200, groundY: 520 });
export const PLATFORMS = Object.freeze([
  { x: 0, y: WORLD.groundY, w: 900 }, { x: 1050, y: WORLD.groundY, w: 750 },
  { x: 1900, y: WORLD.groundY, w: 700 }, { x: 2700, y: WORLD.groundY, w: 700 },
  { x: 3500, y: WORLD.groundY, w: 700 },
]);
export const CLOUD_GATES = Object.freeze([
  { x: 560, y: 468, w: 38, h: 52 }, { x: 1450, y: 468, w: 38, h: 52 },
  { x: 2280, y: 468, w: 38, h: 52 }, { x: 3220, y: 468, w: 38, h: 52 },
]);
const CHECKPOINTS = [0, 1050, 1900, 2700, 3500];
const SPARKS = [
  { x: 300, y: 455 }, { x: 720, y: 410 }, { x: 1220, y: 450 }, { x: 1600, y: 420 },
  { x: 2100, y: 455 }, { x: 2500, y: 400 }, { x: 3000, y: 440 }, { x: 3800, y: 420 },
];
export function createGame() {
  return {
    mode: "playing", elapsed: 0, collected: 0, misses: 0, checkpoint: 0,
    player: { x: 70, y: WORLD.groundY - 38, w: 28, h: 38, vy: 0, grounded: true, jumpHeld: false, speed: 245 },
    sparks: SPARKS.map((p, i) => ({ ...p, active: true, phase: i * 1.2 })),
  };
}
function overlaps(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}
function platformAt(x) {
  return PLATFORMS.find(p => x >= p.x && x + 28 <= p.x + p.w);
}
export function stepGame(game, input, dtValue) {
  if (!game || game.mode !== "playing") return game;
  const dt = Math.max(0, Math.min(Number(dtValue) || 0, 1 / 30));
  game.elapsed += dt;
  const p = game.player;
  if (input?.jump && !p.jumpHeld && p.grounded) {
    p.vy = -590;
    p.grounded = false;
  }
  p.jumpHeld = Boolean(input?.jump);
  p.x += p.speed * dt;
  p.vy += 1500 * dt;
  const oldBottom = p.y + p.h;
  p.y += p.vy * dt;
  p.grounded = false;

  const floor = platformAt(p.x);
  if (floor && p.vy >= 0 && oldBottom <= WORLD.groundY + 8 && p.y + p.h >= WORLD.groundY) {
    p.y = WORLD.groundY - p.h;
    p.vy = 0;
    p.grounded = true;
  }

  if (p.x >= CHECKPOINTS[game.checkpoint] + 900 && game.checkpoint < CHECKPOINTS.length - 1) {
    game.checkpoint += 1;
  }
  if (p.y > WORLD.height + 40) {
    p.x = CHECKPOINTS[game.checkpoint];
    p.y = WORLD.groundY - p.h;
    p.vy = 0;
    p.grounded = true;
    game.misses += 1;
  }

  for (const gate of CLOUD_GATES) {
    if (overlaps(p, gate)) {
      p.x = CHECKPOINTS[game.checkpoint];
      p.y = WORLD.groundY - p.h;
      p.vy = 0;
      p.grounded = true;
      game.misses += 1;
      break;
    }
  }

  for (const spark of game.sparks) {
    if (spark.active && Math.hypot(p.x + p.w / 2 - spark.x, p.y + p.h / 2 - spark.y) < 28) {
      spark.active = false;
      game.collected += 1;
    }
  }
  if (p.x >= WORLD.length - 110 && game.collected === game.sparks.length) game.mode = "won";
  return game;
}
export function isFinishOpen(game) {
  return Boolean(game && game.collected === game.sparks.length);
}
export function cameraX(game) {
  return Math.max(0, Math.min(WORLD.length - WORLD.width, game.player.x - 240));
}
