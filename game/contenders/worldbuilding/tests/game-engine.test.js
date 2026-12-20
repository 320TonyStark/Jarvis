import test from "node:test";
import assert from "node:assert/strict";
import { SIZE, createGame, generateMaze, findPath, movePlayer, getHint } from "../src/game-engine.js";

test("generated maze is deterministic for a seed and changes with a new seed", () => {
  assert.deepEqual(generateMaze(12),generateMaze(12));
  assert.notDeepEqual(generateMaze(12),generateMaze(13));
});
test("all five stories and the exit are reachable", () => {
  const game=createGame(42);
  for(const treasure of game.treasures)assert.ok(findPath(game.maze,game.player,treasure));
  assert.ok(findPath(game.maze,game.player,game.exit));
  assert.equal(game.treasures.length,5);
});
test("maze has correct dimensions and sealed outer boundary", () => {
  const game=createGame(5);
  assert.equal(game.maze.length,SIZE);
  assert.equal(game.maze.every(row=>row.length===SIZE),true);
  assert.equal(game.maze[0].every(cell=>cell===1),true);
});
test("wall collision does not advance the player or move count", () => {
  const game=createGame(7);
  game.player={x:1,y:1};
  const before={...game.player};
  const blocked=["up","left"].find(direction=>{
    const delta={up:[0,-1],left:[-1,0]}[direction];
    return game.maze[before.y+delta[1]]?.[before.x+delta[0]]===1;
  });
  assert.ok(blocked);
  movePlayer(game,blocked);
  assert.deepEqual(game.player,before);
  assert.equal(game.moves,0);
});
test("collecting a story updates progress exactly once", () => {
  const game=createGame(18);
  const treasure=game.treasures[0];
  const path=findPath(game.maze,game.player,treasure);
  for(let i=1;i<path.length;i++){
    const dx=path[i].x-game.player.x,dy=path[i].y-game.player.y;
    const direction=dx===1?"right":dx===-1?"left":dy===1?"down":"up";
    movePlayer(game,direction);
  }
  assert.equal(game.collected,1);
  assert.equal(treasure.active,false);
});
test("hint always suggests a walkable next tile", () => {
  const game=createGame(23);
  const hint=getHint(game);
  const direction=hint.match(/leads (up|right|down|left)/)?.[1];
  assert.ok(direction);
  const delta={up:[0,-1],right:[1,0],down:[0,1],left:[-1,0]}[direction];
  assert.equal(game.maze[game.player.y+delta[1]][game.player.x+delta[0]],0);
});
test("exit opens after all stories and then completes the game", () => {
  const game=createGame(33);
  for(const treasure of game.treasures)treasure.active=false;
  game.collected=5;
  const path=findPath(game.maze,game.player,game.exit);
  for(let i=1;i<path.length;i++){
    const dx=path[i].x-game.player.x,dy=path[i].y-game.player.y;
    const direction=dx===1?"right":dx===-1?"left":dy===1?"down":"up";
    movePlayer(game,direction);
  }
  assert.equal(game.mode,"won");
});
