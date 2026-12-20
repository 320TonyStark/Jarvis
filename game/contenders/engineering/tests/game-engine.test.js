import test from "node:test";
import assert from "node:assert/strict";
import { WORLD, createGame, stepGame, gateOpen } from "../src/game-engine.js";

test("starts with five relics and a closed gate",()=>{
 const game=createGame();assert.equal(game.relics.length,5);assert.equal(gateOpen(game),false);assert.equal(game.craft.fuel,100);
});
test("thrust accelerates the craft and consumes fuel",()=>{
 const game=createGame();stepGame(game,{thrust:true},.05);assert.ok(game.craft.vx>0);assert.ok(game.craft.fuel<100);
});
test("turning changes the craft heading",()=>{
 const game=createGame();stepGame(game,{right:true},.05);assert.ok(game.craft.angle>0);
});
test("gravity wells gently alter drift without thrust",()=>{
 const game=createGame();game.craft.x=300;game.craft.y=340;stepGame(game,{},.05);assert.ok(game.craft.vx>0);
});
test("relics can be collected once and restore fuel",()=>{
 const game=createGame();game.craft.x=game.relics[0].x;game.craft.y=game.relics[0].y;game.craft.fuel=50;stepGame(game,{},0);assert.equal(game.collected,1);assert.equal(game.craft.fuel,62);stepGame(game,{},0);assert.equal(game.collected,1);
});
test("gate completes the journey only after all relics are collected",()=>{
 const game=createGame();game.craft.x=game.gate.x;game.craft.y=game.gate.y;stepGame(game,{},0);assert.equal(game.mode,"playing");for(const relic of game.relics)relic.active=false;game.collected=5;stepGame(game,{},0);assert.equal(game.mode,"won");
});
test("world edges wrap smoothly",()=>{
 const game=createGame();game.craft.x=WORLD.width-1;game.craft.vx=100;stepGame(game,{},.05);assert.ok(game.craft.x<5);
});
test("rock contact pushes the craft away from the obstacle",()=>{
 const game=createGame();game.craft.x=180;game.craft.y=240;game.craft.vx=10;stepGame(game,{},.01);assert.ok(Math.hypot(game.craft.x-180,game.craft.y-240)>game.craft.radius);
});
