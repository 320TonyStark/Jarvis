export const WORLD = Object.freeze({ width: 800, height: 520 });
export const OBSTACLES = Object.freeze([
  { x: 210, y: 112, w: 100, h: 82 },
  { x: 360, y: 330, w: 124, h: 78 },
  { x: 560, y: 112, w: 88, h: 112 },
]);
const ECHOES = [
  { x: 150, y: 430, tone: 262 },
  { x: 340, y: 112, tone: 330 },
  { x: 500, y: 450, tone: 392 },
  { x: 680, y: 120, tone: 523 },
];
export function createGame() {
  return {
    mode: "playing",
    player: { x: 66, y: 260, radius: 14, speed: 210 },
    echoes: ECHOES.map((echo, index) => ({ ...echo, active: true, phase: index * 1.4 })),
    well: { x: 744, y: 420, radius: 30 },
    collected: 0,
    elapsed: 0,
    lastTone: null,
  };
}
function circleHitsRect(x, y, radius, rect) {
  const px = Math.max(rect.x, Math.min(x, rect.x + rect.w));
  const py = Math.max(rect.y, Math.min(y, rect.y + rect.h));
  return (x - px) ** 2 + (y - py) ** 2 < radius ** 2;
}
function canOccupy(x, y, radius) {
  if (x < radius + 8 || y < radius + 8 || x > WORLD.width - radius - 8 || y > WORLD.height - radius - 8) return false;
  return !OBSTACLES.some(rect => circleHitsRect(x, y, radius, rect));
}
export function stepGame(game, input, dtValue) {
  if (!game || game.mode !== "playing") return game;
  const dt = Math.max(0, Math.min(Number(dtValue) || 0, 0.05));
  game.elapsed += dt;
  let dx = Number(Boolean(input?.right)) - Number(Boolean(input?.left));
  let dy = Number(Boolean(input?.down)) - Number(Boolean(input?.up));
  const length = Math.hypot(dx, dy);
  if (length) { dx /= length; dy /= length; }
  const distance = game.player.speed * dt;
  const x = game.player.x + dx * distance;
  const y = game.player.y + dy * distance;
  if (canOccupy(x, game.player.y, game.player.radius)) game.player.x = x;
  if (canOccupy(game.player.x, y, game.player.radius)) game.player.y = y;
  game.lastTone = null;
  for (const echo of game.echoes) {
    if (echo.active && Math.hypot(game.player.x - echo.x, game.player.y - echo.y) < 27) {
      echo.active = false;
      game.collected += 1;
      game.lastTone = echo.tone;
    }
  }
  if (isWellAwake(game) &&
      Math.hypot(game.player.x - game.well.x, game.player.y - game.well.y) < game.player.radius + game.well.radius) {
    game.mode = "won";
  }
  return game;
}
export function isWellAwake(game) {
  return Boolean(game && game.collected === game.echoes.length);
}
