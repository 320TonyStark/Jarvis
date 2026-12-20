import { WORLD, OBSTACLES, createGame, stepGame, isWellAwake } from "./game-engine.js";

const canvas = document.querySelector("#game");
const ctx = canvas.getContext("2d");
const overlay = document.querySelector("#overlay");
const overlayTitle = document.querySelector("#overlay-title");
const overlayText = document.querySelector("#overlay-text");
const overlayButton = document.querySelector("#start");
const status = document.querySelector("#status");
const progress = document.querySelector("#progress");
const timer = document.querySelector("#timer");
const muteButton = document.querySelector("#mute");
const volumeSlider = document.querySelector("#volume");
const volumeValue = document.querySelector("#volume-value");
canvas.width = WORLD.width;
canvas.height = WORLD.height;

let game = createGame();
let screen = "title";
let previousTime = 0;
let muted = false;
let volume = 0.45;
let audioContext = null;
const held = new Set();
const stars = Array.from({ length: 70 }, (_, i) => ({
  x: (i * 113.7) % WORLD.width, y: (i * 71.3) % WORLD.height,
  r: 0.8 + (i % 3) * 0.5, a: 0.25 + (i % 4) * 0.13,
}));

function ensureAudio() {
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) return;
  if (!audioContext) audioContext = new AudioContextClass();
  if (audioContext.state === "suspended") audioContext.resume();
}
function playChime(frequency) {
  if (muted || !audioContext || !frequency) return;
  const now = audioContext.currentTime;
  const oscillator = audioContext.createOscillator();
  const envelope = audioContext.createGain();
  oscillator.type = "sine";
  oscillator.frequency.setValueAtTime(frequency, now);
  oscillator.frequency.exponentialRampToValueAtTime(frequency * 1.5, now + 0.18);
  envelope.gain.setValueAtTime(0.0001, now);
  envelope.gain.exponentialRampToValueAtTime(Math.max(0.0002, volume * 0.13), now + 0.025);
  envelope.gain.exponentialRampToValueAtTime(0.0001, now + 0.42);
  oscillator.connect(envelope);
  envelope.connect(audioContext.destination);
  oscillator.start(now);
  oscillator.stop(now + 0.44);
}
function showOverlay(title, message, label, action) {
  overlayTitle.textContent = title;
  overlayText.textContent = message;
  overlayButton.textContent = label;
  overlayButton.onclick = action;
  overlay.hidden = false;
}
function startGame() {
  ensureAudio();
  game = createGame();
  screen = "playing";
  overlay.hidden = true;
  previousTime = performance.now();
  status.textContent = "Find four echoes. Each one adds a new tone to the garden.";
}
function togglePause() {
  if (screen === "playing") {
    screen = "paused";
    showOverlay("A softer pause", "The garden will wait right here.", "Resume", togglePause);
  } else if (screen === "paused") {
    screen = "playing";
    overlay.hidden = true;
    previousTime = performance.now();
  }
}
function pressed(direction) {
  const keys = {
    left: ["ArrowLeft", "a", "A"], right: ["ArrowRight", "d", "D"],
    up: ["ArrowUp", "w", "W"], down: ["ArrowDown", "s", "S"],
  };
  return keys[direction].some(key => held.has(key));
}
function roundRect(x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }

function drawBackground(time) {
  const gradient = ctx.createLinearGradient(0, 0, WORLD.width, WORLD.height);
  gradient.addColorStop(0, "#111b36");
  gradient.addColorStop(0.55, "#213d50");
  gradient.addColorStop(1, "#365a5c");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, WORLD.width, WORLD.height);
  for (const star of stars) {
    ctx.globalAlpha = star.a + Math.sin(time * 0.0015 + star.x) * 0.08;
    ctx.fillStyle = "#d9fff2";
    ctx.beginPath(); ctx.arc(star.x, star.y, star.r, 0, Math.PI * 2); ctx.fill();
  }
  ctx.globalAlpha = 1;
  ctx.strokeStyle = "rgba(187, 237, 217, 0.08)";
  ctx.lineWidth = 1;
  for (let x = 0; x < WORLD.width; x += 40) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, WORLD.height); ctx.stroke();
  }
  for (let y = 0; y < WORLD.height; y += 40) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(WORLD.width, y); ctx.stroke();
  }
}
function drawObstacle(rect) {
  ctx.save();
  ctx.shadowColor = "rgba(0,0,0,.3)";
  ctx.shadowBlur = 14;
  ctx.fillStyle = "#405d60";
  roundRect(rect.x, rect.y, rect.w, rect.h, 16);
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = "rgba(210,244,218,.28)";
  ctx.stroke();
  ctx.fillStyle = "rgba(161,215,178,.45)";
  roundRect(rect.x + 12, rect.y + 10, rect.w * .38, 5, 3);
  ctx.fill();
  ctx.restore();
}
function drawEcho(echo, time) {
  if (!echo.active) return;
  const pulse = 1 + Math.sin(time * .004 + echo.phase) * .13;
  ctx.save();
  ctx.translate(echo.x, echo.y + Math.sin(time * .002 + echo.phase) * 4);
  ctx.scale(pulse, pulse);
  ctx.shadowColor = "#9df6d5";
  ctx.shadowBlur = 22;
  ctx.strokeStyle = "#d8ffed";
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(0, 0, 11, 0, Math.PI * 2); ctx.stroke();
  ctx.fillStyle = "rgba(139,245,201,.45)";
  ctx.beginPath(); ctx.arc(0, 0, 6, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function drawWell(time) {
  const open = isWellAwake(game);
  ctx.save();
  ctx.translate(game.well.x, game.well.y);
  ctx.rotate(time * .00015);
  ctx.shadowColor = open ? "#a7ffe0" : "#91a7a7";
  ctx.shadowBlur = open ? 28 : 9;
  ctx.strokeStyle = open ? "#a8ffe0" : "#819c9e";
  ctx.lineWidth = 8;
  ctx.beginPath(); ctx.arc(0, 0, 27, 0, Math.PI * 2); ctx.stroke();
  ctx.shadowBlur = 0;
  ctx.fillStyle = open ? "rgba(120,255,207,.2)" : "rgba(120,150,155,.12)";
  ctx.beginPath(); ctx.arc(0, 0, 18, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function drawPlayer() {
  const { x, y, radius } = game.player;
  ctx.save();
  ctx.shadowColor = "#7cebd7"; ctx.shadowBlur = 18;
  const gradient = ctx.createRadialGradient(x - 5, y - 6, 2, x, y, radius + 5);
  gradient.addColorStop(0, "#f4fff9"); gradient.addColorStop(.45, "#a9f6dc"); gradient.addColorStop(1, "#418f91");
  ctx.fillStyle = gradient;
  ctx.beginPath(); ctx.arc(x, y, radius, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function formatTime(seconds) {
  return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
}
function draw(time) {
  drawBackground(time);
  OBSTACLES.forEach(drawObstacle);
  game.echoes.forEach(echo => drawEcho(echo, time));
  drawWell(time);
  drawPlayer();
  progress.textContent = `${game.collected} / 4 echoes`;
  timer.textContent = formatTime(game.elapsed);
  status.textContent = isWellAwake(game)
    ? "The soundwell is awake. Follow its glow to finish the garden."
    : "Find four echoes. Each one adds a new tone to the garden.";
  if (game.mode === "won" && screen !== "won") {
    screen = "won";
    showOverlay("The garden remembers", `You gathered every echo in ${formatTime(game.elapsed)}.`, "Play again", startGame);
  }
}
function frame(time) {
  const dt = previousTime ? (time - previousTime) / 1000 : 0;
  previousTime = time;
  if (screen === "playing") {
    stepGame(game, { left: pressed("left"), right: pressed("right"), up: pressed("up"), down: pressed("down") }, dt);
    if (game.lastTone) playChime(game.lastTone);
  }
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
document.querySelector("#pause").addEventListener("click", togglePause);
document.querySelector("#restart").addEventListener("click", startGame);
muteButton.addEventListener("click", () => {
  muted = !muted;
  muteButton.textContent = muted ? "Sound off" : "Sound on";
  muteButton.setAttribute("aria-pressed", String(muted));
  if (!muted) { ensureAudio(); playChime(440); }
});
volumeSlider.addEventListener("input", () => {
  volume = Number(volumeSlider.value);
  volumeValue.textContent = `${Math.round(volume * 100)}%`;
});
for (const button of document.querySelectorAll("[data-direction]")) {
  const key = { up: "ArrowUp", down: "ArrowDown", left: "ArrowLeft", right: "ArrowRight" }[button.dataset.direction];
  const down = event => { event.preventDefault(); held.add(key); };
  const up = event => { event.preventDefault(); held.delete(key); };
  button.addEventListener("pointerdown", down);
  button.addEventListener("pointerup", up);
  button.addEventListener("pointerleave", up);
  button.addEventListener("pointercancel", up);
}
window.__ECHO_GARDEN__ = { getState: () => game, getScreen: () => screen, getAudioSettings: () => ({ muted, volume, available: Boolean(audioContext) }) };
showOverlay("Echo Garden", "Explore the twilight paths, gather four echoes, and wake the soundwell.", "Enter the garden", startGame);
previousTime = performance.now();
requestAnimationFrame(frame);
