import test from "node:test";
import assert from "node:assert/strict";
import { createGame, stepGame, isWellAwake } from "../src/game-engine.js";

test("starts with four echoes and a sleeping soundwell", () => {
  const game = createGame();
  assert.equal(game.echoes.length, 4);
  assert.equal(isWellAwake(game), false);
});
test("movement is normalized and bounded", () => {
  const a = createGame(), b = createGame();
  stepGame(a, { right: true }, 0.05);
  stepGame(b, { right: true, down: true }, 0.05);
  assert.ok(Math.abs(a.player.x - 66 - Math.hypot(b.player.x - 66, b.player.y - 260)) < 0.001);
  b.player.x = 20;
  stepGame(b, { left: true }, 0.05);
  assert.equal(b.player.x, 20);
});
test("obstacles block the player", () => {
  const game = createGame();
  game.player.x = 190; game.player.y = 150;
  stepGame(game, { right: true }, 0.05);
  assert.equal(game.player.x, 190);
});
test("collecting an echo emits its original tone and wakes the soundwell", () => {
  const game = createGame();
  for (const echo of game.echoes) {
    game.player.x = echo.x; game.player.y = echo.y;
    stepGame(game, {}, 0);
    assert.equal(game.lastTone, echo.tone);
  }
  assert.equal(game.collected, 4);
  assert.equal(isWellAwake(game), true);
});
test("soundwell completes only after all echoes are found", () => {
  const game = createGame();
  game.player.x = game.well.x; game.player.y = game.well.y;
  stepGame(game, {}, 0);
  assert.equal(game.mode, "playing");
  for (const echo of game.echoes) echo.active = false;
  game.collected = game.echoes.length;
  stepGame(game, {}, 0);
  assert.equal(game.mode, "won");
});
