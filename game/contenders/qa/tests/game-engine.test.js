import test from "node:test";
import assert from "node:assert/strict";
import { createGame, movePlayer, undoMove, isExitOpen } from "../src/game-engine.js";

test("starts with four active circuit seeds and a closed gate", () => {
  const game = createGame();
  assert.equal(game.nodes.length, 4);
  assert.equal(isExitOpen(game), false);
});
test("moves one tile at a time", () => {
  const game = createGame();
  movePlayer(game, "right");
  assert.deepEqual(game.player, { x: 2, y: 1 });
  assert.equal(game.moves, 1);
});
test("walls prevent movement without incrementing move count", () => {
  const game = createGame();
  game.player = { x: 4, y: 1 };
  movePlayer(game, "right");
  assert.deepEqual(game.player, { x: 4, y: 1 });
  assert.equal(game.moves, 0);
});
test("collects a circuit seed and undo restores it", () => {
  const game = createGame();
  movePlayer(game, "right");
  movePlayer(game, "right");
  assert.equal(game.nodes[0].active, false);
  assert.equal(isExitOpen(game), false);
  undoMove(game);
  assert.deepEqual(game.player, { x: 2, y: 1 });
  assert.equal(game.nodes[0].active, true);
  assert.equal(game.moves, 1);
});
test("the bloom gate opens only after every seed is restored", () => {
  const game = createGame();
  for (const node of game.nodes) node.active = false;
  assert.equal(isExitOpen(game), true);
  game.player = { x: 9, y: 6 };
  movePlayer(game, "right");
  assert.equal(game.mode, "won");
});
test("restart state is deterministic", () => {
  const first = createGame();
  const second = createGame();
  assert.deepEqual(first.player, second.player);
  assert.deepEqual(first.nodes, second.nodes);
});
