import test from "node:test";
import assert from "node:assert/strict";
import { createGame, stepGame, isPortalOpen } from "../src/game-engine.js";

test("starts with five fragments and a dormant portal", () => {
  const game = createGame();
  assert.equal(game.shards.length, 5);
  assert.equal(game.collected, 0);
  assert.equal(isPortalOpen(game), false);
});

test("moves the player and normalizes diagonal speed", () => {
  const horizontal = createGame();
  const diagonal = createGame();
  stepGame(horizontal, { right: true }, 0.05);
  stepGame(diagonal, { right: true, down: true }, 0.05);
  const straightDistance = horizontal.player.x - 88;
  const diagonalDistance = Math.hypot(diagonal.player.x - 88, diagonal.player.y - 88);
  assert.ok(Math.abs(diagonalDistance - straightDistance) < 0.001);
});

test("stone formations block movement", () => {
  const game = createGame();
  game.player.x = 225;
  game.player.y = 160;
  stepGame(game, { right: true }, 0.05);
  assert.equal(game.player.x, 225);
});

test("collects each fragment once and opens the portal", () => {
  const game = createGame();
  for (const shard of game.shards) {
    game.player.x = shard.x;
    game.player.y = shard.y;
    stepGame(game, {}, 0);
    stepGame(game, {}, 0);
  }
  assert.equal(game.collected, 5);
  assert.equal(isPortalOpen(game), true);
  assert.equal(game.shards.every(shard => !shard.active), true);
});

test("the portal completes the game only after all fragments are collected", () => {
  const game = createGame();
  game.player.x = game.portal.x;
  game.player.y = game.portal.y;
  stepGame(game, {}, 0);
  assert.equal(game.mode, "playing");
  for (const shard of game.shards) shard.active = false;
  game.collected = game.shards.length;
  stepGame(game, {}, 0);
  assert.equal(game.mode, "won");
});

test("movement is bounded by the garden edge", () => {
  const game = createGame();
  game.player.x = 27;
  game.player.y = 88;
  stepGame(game, { left: true }, 0.05);
  assert.equal(game.player.x, 27);
});
