export const BUILDINGS = Object.freeze({
  farm: { label: "Farm", wood: 25, stone: 10, description: "Produces 4 food each day." },
  workshop: { label: "Workshop", wood: 30, stone: 20, description: "Produces 2 coins each day." },
  house: { label: "House", wood: 40, stone: 15, description: "Adds 5 housing capacity." },
  market: { label: "Market", wood: 35, stone: 30, description: "Unlocks fixed-rate resource trades and produces 3 coins each day." },
});
export function createGame() {
  return {
    mode: "playing",
    day: 1,
    resources: { wood: 140, stone: 100, food: 100, coins: 50 },
    population: 10,
    housing: 10,
    happiness: 72,
    jobs: { farmers: 2, artisans: 1 },
    buildings: { farm: 0, workshop: 0, house: 0, market: 0 },
    log: ["A small settlement is ready. Plan carefully and grow sustainably."],
  };
}
function note(game, message) {
  game.log.unshift(message);
  game.log = game.log.slice(0, 6);
}
export function build(game, type) {
  if (!game || game.mode !== "playing" || !BUILDINGS[type]) return game;
  const cost = BUILDINGS[type];
  if (game.resources.wood < cost.wood || game.resources.stone < cost.stone) {
    note(game, "Not enough materials for that building.");
    return game;
  }
  game.resources.wood -= cost.wood;
  game.resources.stone -= cost.stone;
  game.buildings[type] += 1;
  if (type === "house") game.housing += 5;
  note(game, `${cost.label} completed. ${cost.description}`);
  updateWin(game);
  return game;
}
export function assignJob(game, job, change) {
  if (!game || game.mode !== "playing" || !["farmers","artisans"].includes(job)) return game;
  const next = game.jobs[job] + Math.sign(change);
  const other = job === "farmers" ? "artisans" : "farmers";
  if (next < 0 || next + game.jobs[other] > game.population) {
    note(game, "There are not enough available workers for that assignment.");
    return game;
  }
  game.jobs[job] = next;
  note(game, job === "farmers" ? "A worker joined the farms." : "A worker joined the workshops.");
  return game;
}
export function advanceDay(game) {
  if (!game || game.mode !== "playing") return game;
  const foodProduced = game.buildings.farm * 4 + game.jobs.farmers * 2;
  const foodConsumed = game.population;
  const coinProduced = game.buildings.workshop * 2 + game.jobs.artisans * 2 + game.buildings.market * 3;
  game.resources.food = Math.max(0, game.resources.food + foodProduced - foodConsumed);
  game.resources.coins += coinProduced;
  if (game.resources.food >= game.population * 2 && game.population < game.housing && game.day % 2 === 0) {
    game.population += 1;
    game.happiness = Math.min(100, game.happiness + 2);
    note(game, "A new family joined the settlement.");
  } else if (game.resources.food < game.population) {
    game.happiness = Math.max(0, game.happiness - 5);
    note(game, "Food is running low. Improve production before growing.");
  } else {
    game.happiness = Math.min(100, game.happiness + 1);
    note(game, "The settlement completed another steady day.");
  }
  game.day += 1;
  updateWin(game);
  return game;
}
export function trade(game, offer) {
  if (!game || game.mode !== "playing" || game.buildings.market < 1) {
    if (game) note(game, "Build a market to unlock resource exchange.");
    return game;
  }
  const deals = {
    foodForCoins: { give: "food", amount: 10, receive: "coins", gain: 6 },
    coinsForWood: { give: "coins", amount: 8, receive: "wood", gain: 10 },
    woodForStone: { give: "wood", amount: 12, receive: "stone", gain: 6 },
  };
  const deal = deals[offer];
  if (!deal) return game;
  if (game.resources[deal.give] < deal.amount) {
    note(game, "Not enough resources for that exchange.");
    return game;
  }
  game.resources[deal.give] -= deal.amount;
  game.resources[deal.receive] += deal.gain;
  note(game, `Exchange complete: ${deal.amount} ${deal.give} for ${deal.gain} ${deal.receive}.`);
  return game;
}
export function updateWin(game) {
  if (game.population >= 20 && game.happiness >= 80 && game.buildings.market > 0) {
    game.mode = "won";
    note(game, "Your citadel is thriving. You built a balanced, happy settlement!");
  }
  return game;
}
