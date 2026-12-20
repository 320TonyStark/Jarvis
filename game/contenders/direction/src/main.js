import { WORLD, OBSTACLES, createGame, stepGame, isPortalOpen } from "./game-engine.js";

const canvas = document.querySelector("#game");
const ctx = canvas.getContext("2d");
const overlay = document.querySelector("#overlay");
const overlayTitle = document.querySelector("#overlay-title");
const overlayText = document.querySelector("#overlay-text");
const overlayButton = document.querySelector("#start");
const pauseButton = document.querySelector("#pause");
const statusText = document.querySelector("#status");
const progressText = document.querySelector("#progress");
const timerText = document.querySelector("#timer");

canvas.width = WORLD.width;
canvas.height = WORLD.height;

let game = createGame();
let screen = "title";
let previousTime = 0;
const held = new Set();
const keys = {
  left: ["ArrowLeft", "a", "A"],
  right: ["ArrowRight", "d", "D"],
  up: ["ArrowUp", "w", "W"],
  down: ["ArrowDown", "s", "S"],
};
const stars = Array.from({ length: 90 }, (_, i) => ({
  x: (i * 137.5) % WORLD.width,
  y: (i * 79.3) % WORLD.height,
  size: 0.7 + (i % 4) * 0.35,
  alpha: 0.25 + (i % 5) * 0.12,
}));

function showOverlay(title, message, label, action) {
  overlayTitle.textContent = title;
  overlayText.textContent = message;
  overlayButton.textContent = label;
  overlayButton.onclick = action;
  overlay.hidden = false;
}
function hideOverlay() { overlay.hidden = true; }

function startGame() {
  game = createGame();
  screen = "playing";
  pauseButton.textContent = "Pause";
  statusText.textContent = "Find all five light fragments. The portal will awaken.";
  hideOverlay();
  previousTime = performance.now();
}

function togglePause() {
  if (screen === "playing") {
    screen = "paused";
    pauseButton.textContent = "Resume";
    showOverlay("A quiet moment", "Your journey is safely paused.", "Resume journey", togglePause);
  } else if (screen === "paused") {
    screen = "playing";
    pauseButton.textContent = "Pause";
    hideOverlay();
    previousTime = performance.now();
  }
}

function inputState() {
  const pressed = direction => keys[direction].some(key => held.has(key));
  return { left: pressed("left"), right: pressed("right"), up: pressed("up"), down: pressed("down") };
}

function roundedRect(x, y, width, height, radius) {
  ctx.beginPath();
  ctx.roundRect(x, y, width, height, radius);
}

function drawBackground(time) {
  const sky = ctx.createLinearGradient(0, 0, WORLD.width, WORLD.height);
  sky.addColorStop(0, "#101d3c");
  sky.addColorStop(0.55, "#1b3153");
  sky.addColorStop(1, "#2b4260");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, WORLD.width, WORLD.height);

  for (const star of stars) {
    ctx.globalAlpha = star.alpha + Math.sin(time * 0.001 + star.x) * 0.08;
    ctx.fillStyle = "#d8edff";
    ctx.beginPath();
    ctx.arc(star.x, star.y, star.size, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;

  ctx.save();
  ctx.strokeStyle = "rgba(153, 194, 231, 0.09)";
  ctx.lineWidth = 1;
  for (let x = 0; x < WORLD.width; x += 48) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, WORLD.height); ctx.stroke();
  }
  for (let y = 0; y < WORLD.height; y += 48) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(WORLD.width, y); ctx.stroke();
  }
  ctx.restore();

  const mist = ctx.createRadialGradient(490, 300, 30, 490, 300, 510);
  mist.addColorStop(0, "rgba(96, 159, 197, 0.12)");
  mist.addColorStop(1, "rgba(96, 159, 197, 0)");
  ctx.fillStyle = mist;
  ctx.fillRect(0, 0, WORLD.width, WORLD.height);
}

function drawPaths() {
  const route = [
    { x: game.player.x, y: game.player.y },
    { x: 160, y: 430 }, { x: 415, y: 118 }, { x: 555, y: 486 },
    { x: 744, y: 268 }, { x: 866, y: 112 }, { x: game.portal.x, y: game.portal.y },
  ];
  ctx.save();
  ctx.setLineDash([5, 12]);
  ctx.lineWidth = 3;
  ctx.strokeStyle = "rgba(140, 208, 235, 0.22)";
  ctx.beginPath();
  route.forEach((point, index) => index ? ctx.lineTo(point.x, point.y) : ctx.moveTo(point.x, point.y));
  ctx.stroke();
  ctx.restore();
}

function drawObstacle(rect, index) {
  ctx.save();
  ctx.shadowColor = "rgba(4, 10, 24, 0.35)";
  ctx.shadowBlur = 18;
  ctx.shadowOffsetY = 8;
  const stone = ctx.createLinearGradient(rect.x, rect.y, rect.x + rect.w, rect.y + rect.h);
  stone.addColorStop(0, index % 2 ? "#516b7d" : "#58768a");
  stone.addColorStop(1, "#263e58");
  roundedRect(rect.x, rect.y, rect.w, rect.h, 18);
  ctx.fillStyle = stone;
  ctx.fill();
  ctx.shadowColor = "transparent";
  ctx.strokeStyle = "rgba(194, 226, 235, 0.32)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fillStyle = "rgba(164, 213, 185, 0.55)";
  roundedRect(rect.x + 12, rect.y + 9, Math.max(18, rect.w * 0.35), 5, 3);
  ctx.fill();
  ctx.restore();
}

function drawShard(shard, time) {
  if (!shard.active) return;
  const pulse = 1 + Math.sin(time * 0.004 + shard.phase) * 0.12;
  ctx.save();
  ctx.translate(shard.x, shard.y + Math.sin(time * 0.002 + shard.phase) * 4);
  ctx.scale(pulse, pulse);
  ctx.shadowColor = "#7be7f7";
  ctx.shadowBlur = 24;
  ctx.fillStyle = "#b7f5ff";
  ctx.beginPath();
  ctx.moveTo(0, -15); ctx.lineTo(11, 0); ctx.lineTo(0, 15); ctx.lineTo(-11, 0);
  ctx.closePath();
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = "#efffff";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
}

function drawPortal(time) {
  const open = isPortalOpen(game);
  const pulse = 1 + Math.sin(time * 0.003) * 0.06;
  ctx.save();
  ctx.translate(game.portal.x, game.portal.y);
  ctx.scale(pulse, pulse);
  ctx.lineWidth = 8;
  ctx.strokeStyle = open ? "#80f1d1" : "#7488a4";
  ctx.shadowColor = open ? "#63f0cb" : "#8aa3c0";
  ctx.shadowBlur = open ? 28 : 10;
  ctx.beginPath(); ctx.arc(0, 0, 28, 0, Math.PI * 2); ctx.stroke();
  ctx.shadowBlur = 0;
  ctx.fillStyle = open ? "rgba(95, 230, 202, 0.22)" : "rgba(125, 145, 170, 0.15)";
  ctx.beginPath(); ctx.arc(0, 0, 20, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = open ? "#d8fff4" : "#bac7d6";
  ctx.font = "bold 16px system-ui";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(open ? "✦" : "•", 0, 0);
  ctx.restore();
}

function drawPlayer() {
  const { x, y, radius } = game.player;
  ctx.save();
  ctx.shadowColor = "rgba(72, 218, 255, 0.8)";
  ctx.shadowBlur = 22;
  const glow = ctx.createRadialGradient(x - 5, y - 7, 2, x, y, radius + 7);
  glow.addColorStop(0, "#f2ffff");
  glow.addColorStop(0.35, "#8ee9ff");
  glow.addColorStop(1, "#3284c7");
  ctx.fillStyle = glow;
  ctx.beginPath(); ctx.arc(x, y, radius, 0, Math.PI * 2); ctx.fill();
  ctx.shadowBlur = 0;
  ctx.fillStyle = "#16375b";
  ctx.beginPath();
  ctx.arc(x - 5, y - 2, 2, 0, Math.PI * 2);
  ctx.arc(x + 5, y - 2, 2, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const remainder = Math.floor(seconds % 60).toString().padStart(2, "0");
  return `${minutes}:${remainder}`;
}

function draw(time) {
  drawBackground(time);
  drawPaths();
  OBSTACLES.forEach(drawObstacle);
  game.shards.forEach(shard => drawShard(shard, time));
  drawPortal(time);
  drawPlayer();

  ctx.save();
  ctx.fillStyle = "rgba(7, 17, 35, 0.65)";
  roundedRect(22, 20, 250, 56, 16);
  ctx.fill();
  ctx.fillStyle = "#dff8ff";
  ctx.font = "600 15px system-ui";
  ctx.textAlign = "left";
  ctx.fillText("LIGHT FRAGMENTS", 40, 42);
  ctx.font = "bold 19px system-ui";
  ctx.fillText(`${game.collected} / ${game.shards.length}`, 40, 64);
  ctx.restore();

  progressText.textContent = `${game.collected} / ${game.shards.length} fragments`;
  timerText.textContent = formatTime(game.elapsed);
  statusText.textContent = isPortalOpen(game)
    ? "The sky portal is awake. Find it to complete the atlas."
    : "Find all five light fragments. The portal will awaken.";

  if (game.mode === "won" && screen !== "won") {
    screen = "won";
    pauseButton.textContent = "Pause";
    showOverlay("The atlas is whole", `You restored the sky in ${formatTime(game.elapsed)}.`, "Explore again", startGame);
    statusText.textContent = "Journey complete.";
  }
}

function frame(time) {
  const dt = previousTime ? (time - previousTime) / 1000 : 0;
  previousTime = time;
  if (screen === "playing") stepGame(game, inputState(), dt);
  draw(time);
  requestAnimationFrame(frame);
}

document.addEventListener("keydown", event => {
  if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", " "].includes(event.key)) event.preventDefault();
  held.add(event.key);
  if (event.key === "Enter" && (screen === "title" || screen === "won")) startGame();
  if (event.key === " " && (screen === "playing" || screen === "paused")) togglePause();
  if (event.key.toLowerCase() === "r") startGame();
});
document.addEventListener("keyup", event => held.delete(event.key));
window.addEventListener("blur", () => held.clear());

document.querySelector("#restart").addEventListener("click", startGame);
pauseButton.addEventListener("click", togglePause);

for (const button of document.querySelectorAll("[data-direction]")) {
  const key = keys[button.dataset.direction][0];
  const down = event => { event.preventDefault(); held.add(key); };
  const up = event => { event.preventDefault(); held.delete(key); };
  button.addEventListener("pointerdown", down);
  button.addEventListener("pointerup", up);
  button.addEventListener("pointerleave", up);
  button.addEventListener("pointercancel", up);
}

window.__LUMENFALL__ = {
  getState: () => game,
  getScreen: () => screen,
};

showOverlay(
  "Lumenfall",
  "A quiet world of floating gardens has lost its light. Gather five fragments and awaken the sky portal.",
  "Begin the journey",
  startGame,
);
previousTime = performance.now();
requestAnimationFrame(frame);
