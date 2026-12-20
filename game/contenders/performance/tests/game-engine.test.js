import test from "node:test";
import assert from "node:assert/strict";
import { createGame, stepGame, isFinishOpen, cameraX } from "../src/game-engine.js";

test("starts with eight sparks and a locked finish", () => {
  const game = createGame();
  assert.equal(game.sparks.length, 8);
  assert.equal(isFinishOpen(game), false);
});
test("runner advances with fixed-step movement", () => {
  const game = createGame();
  const start = game.player.x;
  stepGame(game, {}, 1 / 60);
  assert.ok(game.player.x > start);
});
test("jump gives the player upward velocity", () => {
  const game = createGame();
  stepGame(game, { jump: true }, 1 / 60);
  assert.ok(game.player.vy < 0);
  assert.equal(game.player.grounded, false);
});
test("collectibles can be recovered and open the finish", () => {
  const game = createGame();
  for (const spark of game.sparks) {
    game.player.x = spark.x - game.player.w / 2;
    game.player.y = spark.y - game.player.h / 2;
    game.player.vy = 0;
    stepGame(game, {}, 0);
  }
  assert.equal(game.collected, 8);
  assert.equal(isFinishOpen(game), true);
});
test("camera follows the runner but remains inside the world", () => {
  const game = createGame();
  game.player.x = 2000;
  assert.ok(cameraX(game) > 0);
  game.player.x = 5000;
  assert.equal(cameraX(game), 4200 - 960);
});
test("falling into a gap returns the runner to the last checkpoint", () => {
  const game = createGame();
  game.player.x = 920;
  game.player.y = 700;
  stepGame(game, {}, 1 / 30);
  assert.equal(game.player.x, 1050);
  assert.equal(game.misses, 1);
});
