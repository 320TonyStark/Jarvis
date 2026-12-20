import test from "node:test";
import assert from "node:assert/strict";
import { createGame, stepGame, isBeaconOpen } from "../src/game-engine.js";

test("starts with six tokens and a locked beacon", () => {
  const game = createGame();
  assert.equal(game.tokens.length, 6);
  assert.equal(isBeaconOpen(game), false);
});
test("horizontal controls accelerate the player", () => {
  const game = createGame();
  stepGame(game, { right: true }, 1 / 30);
  assert.ok(game.player.x > 54);
});
test("horizontal movement still works while standing on the floor", () => {
  const game = createGame();
  game.player.y = 522;
  game.player.grounded = true;
  stepGame(game, { right: true }, 1 / 30);
  assert.ok(game.player.x > 54);
  assert.equal(game.player.grounded, true);
});
test("jump input launches the player upward from a platform", () => {
  const game = createGame();
  game.player.y = 522;
  game.player.grounded = true;
  stepGame(game, { jump: true }, 1 / 30);
  assert.ok(game.player.vy < 0);
  assert.ok(game.player.y < 522);
});
test("falling onto the floor establishes a grounded state", () => {
  const game = createGame();
  game.player.y = 530;
  game.player.vy = 400;
  stepGame(game, {}, 1 / 30);
  assert.equal(game.player.grounded, true);
  assert.equal(game.player.y + game.player.h, 560);
});
test("tokens unlock the beacon and the beacon completes the run", () => {
  const game = createGame();
  for (const token of game.tokens) {
    game.player.x = token.x - game.player.w / 2;
    game.player.y = token.y - game.player.h / 2;
    game.player.vx = 0; game.player.vy = 0;
    stepGame(game, {}, 0);
  }
  assert.equal(game.collected, 6);
  assert.equal(isBeaconOpen(game), true);
  game.player.x = game.beacon.x;
  game.player.y = game.beacon.y;
  stepGame(game, {}, 0);
  assert.equal(game.mode, "won");
});
test("falling below the level returns the player to the checkpoint", () => {
  const game = createGame();
  game.player.y = 700;
  stepGame(game, {}, 1 / 30);
  assert.equal(game.player.x, game.checkpoint.x);
  assert.equal(game.player.y, game.checkpoint.y);
});
