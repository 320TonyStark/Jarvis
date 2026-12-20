import test from "node:test";
import assert from "node:assert/strict";
import { createGame, build, assignJob, advanceDay, trade, updateWin } from "../src/game-engine.js";

test("starts with a stable resource and population state", () => {
  const game = createGame();
  assert.equal(game.population, 10);
  assert.equal(game.resources.wood, 140);
  assert.equal(game.buildings.market, 0);
});
test("building a farm spends materials and increases production capacity", () => {
  const game = createGame();
  build(game, "farm");
  assert.equal(game.resources.wood, 115);
  assert.equal(game.resources.stone, 90);
  assert.equal(game.buildings.farm, 1);
});
test("cannot build without the required materials", () => {
  const game = createGame();
  game.resources.wood = 0;
  build(game, "house");
  assert.equal(game.buildings.house, 0);
  assert.equal(game.housing, 10);
});
test("job assignments cannot exceed available population", () => {
  const game = createGame();
  assignJob(game, "farmers", 1);
  for (let i = 0; i < 20; i++) assignJob(game, "artisans", 1);
  assert.equal(game.jobs.farmers + game.jobs.artisans, game.population);
  assert.equal(game.jobs.artisans, 7);
});
test("advancing a day applies deterministic production and consumption", () => {
  const game = createGame();
  build(game, "farm");
  const before = game.resources.food;
  advanceDay(game);
  assert.equal(game.day, 2);
  assert.equal(game.resources.food, before + 4 + 4 - 10);
});
test("fixed-rate trades require a market and sufficient resources", () => {
  const game = createGame();
  trade(game, "foodForCoins");
  assert.equal(game.resources.food, 100);
  build(game, "market");
  trade(game, "foodForCoins");
  assert.equal(game.resources.food, 90);
  assert.equal(game.resources.coins, 56);
});
test("the citadel wins only after all growth conditions are met", () => {
  const game = createGame();
  game.population = 20;
  game.happiness = 80;
  build(game, "market");
  assert.equal(game.mode, "won");
  const unfinished = createGame();
  unfinished.population = 20;
  unfinished.happiness = 79;
  updateWin(unfinished);
  assert.equal(unfinished.mode, "playing");
});
