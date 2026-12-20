export const WORLD = Object.freeze({ width: 768, height: 512, tile: 64, columns: 12, rows: 8 });
const LEVEL = {
  start: { x: 1, y: 1 },
  exit: { x: 10, y: 6 },
  nodes: [{x:3,y:1},{x:8,y:1},{x:8,y:5},{x:2,y:6}],
  walls: [
    [5,1],[5,2],[5,3],
    [2,4],[3,4],[4,4],
    [7,2],[7,3],[7,4],
    [9,4],[9,5],
  ],
};
export function createGame() {
  return {
    mode: "playing",
    player: { ...LEVEL.start },
    exit: { ...LEVEL.exit },
    nodes: LEVEL.nodes.map((node,index)=>({ ...node, active:true, id:index })),
    walls: new Set(LEVEL.walls.map(([x,y])=>`${x},${y}`)),
    moves: 0,
    history: [],
    message: "Activate all four circuit seeds, then reach the bloom gate.",
  };
}
export function isExitOpen(game) {
  return Boolean(game && game.nodes.every(node => !node.active));
}
export function movePlayer(game, direction) {
  if (!game || game.mode !== "playing") return game;
  const vector = {
    up: {x:0,y:-1}, down:{x:0,y:1}, left:{x:-1,y:0}, right:{x:1,y:0},
  }[direction];
  if (!vector) return game;
  const x = game.player.x + vector.x;
  const y = game.player.y + vector.y;
  if (x < 0 || y < 0 || x >= WORLD.columns || y >= WORLD.rows || game.walls.has(`${x},${y}`)) {
    game.message = "That path is blocked. Try another route.";
    return game;
  }
  if (x === game.exit.x && y === game.exit.y && !isExitOpen(game)) {
    game.message = "The bloom gate needs all four circuit seeds.";
    return game;
  }
  game.history.push({
    x: game.player.x, y: game.player.y, moves: game.moves,
    active: game.nodes.map(node => node.active),
  });
  game.player.x = x;
  game.player.y = y;
  game.moves += 1;
  let recovered = false;
  for (const node of game.nodes) {
    if (node.active && node.x === x && node.y === y) {
      node.active = false;
      recovered = true;
    }
  }
  if (x === game.exit.x && y === game.exit.y && isExitOpen(game)) {
    game.mode = "won";
    game.message = "All circuits are blooming. You restored the garden!";
  } else if (recovered) {
    game.message = `Circuit seed restored — ${game.nodes.length - game.nodes.filter(n=>n.active).length} of 4.`;
  } else {
    game.message = "Follow the open paths and find every circuit seed.";
  }
  return game;
}
export function undoMove(game) {
  if (!game || game.mode !== "playing" || game.history.length === 0) return game;
  const previous = game.history.pop();
  game.player.x = previous.x;
  game.player.y = previous.y;
  game.moves = previous.moves;
  game.nodes.forEach((node,index)=>{ node.active = previous.active[index]; });
  game.message = "Last move undone.";
  return game;
}
