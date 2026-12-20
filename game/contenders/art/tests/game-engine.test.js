import test from "node:test";
import assert from "node:assert/strict";
import { createGame, rotateMirror, traceBeam, alignedCount } from "../src/game-engine.js";

test("starts with four prisms and a beam that has not reached the bloom",()=>{
 const game=createGame();
 assert.equal(game.mirrors.length,4);
 assert.equal(game.beam.reachedTarget,false);
 assert.equal(alignedCount(game),0);
});
test("each prism rotates between its two orientations",()=>{
 const game=createGame(),before=game.mirrors[0].orientation;
 rotateMirror(game,0);
 assert.notEqual(game.mirrors[0].orientation,before);
 assert.equal(game.moves,1);
});
test("the intended prism arrangement routes light to the target",()=>{
 const game=createGame();
 for(let i=0;i<4;i++)rotateMirror(game,i);
 assert.equal(game.beam.reachedTarget,true);
 assert.equal(game.mode,"won");
 assert.equal(alignedCount(game),4);
});
test("invalid prism identifiers do not change the puzzle",()=>{
 const game=createGame();
 rotateMirror(game,99);
 assert.equal(game.moves,0);
 assert.equal(game.beam.reachedTarget,false);
});
test("beam tracing never exceeds its bounded path length",()=>{
 const game=createGame();
 const result=traceBeam(game);
 assert.ok(result.path.length<=120);
 assert.equal(result.loop,false);
});
