import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import {
  buildArena, buildMaze, buildPlatformer, createRandom,
  generateGameBlueprint, hashSeed, toWorldPoint, isTextInputTarget
} from "./game-studio.mjs";

const html=readFileSync(new URL("./index.html",import.meta.url),"utf8");
const assistant=readFileSync(new URL("./assistant.html",import.meta.url),"utf8");
const sw=readFileSync(new URL("./sw.js",import.meta.url),"utf8");
const forge=readFileSync(new URL("./game-studio.mjs",import.meta.url),"utf8");
const manifest=JSON.parse(readFileSync(new URL("./manifest.webmanifest",import.meta.url),"utf8"));

assert.ok(html.includes("Dream it."),"Game Studio is the browser home screen");
assert.ok(html.includes('id="game-prompt"'),"game prompt input exists");
assert.ok(html.includes('id="forge-button"'),"Forge action exists");
assert.ok(html.includes('id="game-canvas"'),"playable canvas exists");
assert.ok(html.includes('data-game-mode="platformer"'),"platformer selector exists");
assert.ok(html.includes('data-game-mode="arena"'),"arena selector exists");
assert.ok(html.includes('data-game-mode="explorer"'),"explorer selector exists");
assert.ok(html.includes('import { mountGameStudio } from "./game-studio.mjs"'),"runtime is loaded as a local module");
assert.ok(html.includes('href="./assistant.html"'),"the local chat remains available separately");
assert.ok(html.includes('id="assistant-link"'),"the assistant navigation target expected by the runtime exists");
assert.ok(html.includes('id="saved-worlds"'),"saved worlds can be selected");
assert.ok(html.includes('id="load-world-button"'),"saved worlds can be loaded");
assert.ok(html.includes('id="save-world-button"'),"current worlds can be saved");
assert.ok(html.includes('id="share-world-button"'),"current worlds can be shared");
for(const id of new Set([...forge.matchAll(/\$\("([^"]+)"\)/g)].map(match=>match[1]))){
  assert.ok(html.includes('id="'+id+'"'),"runtime references an existing DOM element: "+id);
}
assert.ok(assistant.includes("@mlc-ai/web-llm@0.2.89"),"the secondary assistant uses the refreshed WebLLM runtime");
assert.ok(assistant.includes('href="./index.html"'),"the secondary assistant links back to Game Studio");
assert.ok(assistant.includes('id="send"'),"the assistant message composer remains available");
assert.equal(manifest.display,"standalone","PWA remains installable");
assert.ok(sw.includes("game-studio.mjs"),"service worker pre-caches the game runtime");
assert.ok(sw.includes("assistant.html"),"service worker pre-caches the secondary assistant");
assert.ok(sw.includes("jarvis-v1.2-pwa-shell-v5"),"PWA cache was invalidated for the new home screen");
assert.ok(forge.includes("requestAnimationFrame(frame)"),"game runtime has a live frame loop");
assert.ok(forge.includes("pointerdown"),"mobile controls use pointer input");
assert.equal(isTextInputTarget({tagName:"TEXTAREA"}),true,"keyboard controls do not consume prompt text entry");
assert.equal(isTextInputTarget({tagName:"INPUT"}),true,"keyboard controls do not consume input text entry");
assert.equal(isTextInputTarget({tagName:"DIV",isContentEditable:true}),true,"keyboard controls respect editable content");
assert.equal(isTextInputTarget({tagName:"BUTTON"}),false,"game controls still work when buttons are focused");
assert.ok(forge.includes("if(isTextInputTarget(e.target))return;"),"global game controls ignore text-entry focus");
assert.ok(forge.includes("localStorage.setItem(SAVE_KEY"),"worlds are saved locally on the device");
assert.ok(forge.includes("navigator.share"),"worlds can be shared using the native share sheet when available");
assert.ok(forge.includes("new URLSearchParams(location.search)"),"shared world links recreate the same seed");
const sharedParams=new URLSearchParams("prompt=neon%20forest&mode=arena&serial=12");
const sharedBlueprint=generateGameBlueprint(sharedParams.get("prompt"),Number(sharedParams.get("serial")),sharedParams.get("mode"));
assert.equal(sharedBlueprint.seed,generateGameBlueprint("neon forest",12,"arena").seed,"a shared URL reproduces the same world seed");
assert.ok(forge.includes("buildMaze"),"procedural explorer generator exists");
assert.ok(forge.includes("buildPlatformer"),"procedural platformer generator exists");
assert.ok(forge.includes("buildArena"),"procedural arena generator exists");

const prompt="A neon underwater parkour world";
const a=generateGameBlueprint(prompt,7,"auto");
const same=generateGameBlueprint(prompt,7,"auto");
const different=generateGameBlueprint(prompt,8,"auto");
assert.equal(a.seed,same.seed,"same prompt and serial produce a deterministic seed");
assert.equal(a.title,same.title,"same seed produces the same title");
assert.deepEqual(a.world,same.world,"same seed produces the same playable layout");
assert.notEqual(a.id,different.id,"new forge serial produces a fresh world seed");
assert.equal(a.themeKey,"cyber","theme follows prompt intent");
assert.equal(a.mode,"platformer","parkour prompts choose platformer mode");
assert.equal(generateGameBlueprint("a forest maze",1,"auto").themeKey,"forest");
assert.equal(generateGameBlueprint("an ice arena survival game",1,"auto").mode,"arena");
assert.equal(generateGameBlueprint("a dungeon adventure",1,"auto").mode,"explorer");
assert.equal(generateGameBlueprint("anything",1,"arena").mode,"arena");

const maze=buildMaze(createRandom(12345),31,21);
function mazeReachable(map,start){
  const seen=new Set([start.x+","+start.y]),queue=[start];
  for(let i=0;i<queue.length;i++){
    const p=queue[i];
    for(const d of [[1,0],[-1,0],[0,1],[0,-1]]){
      const x=p.x+d[0],y=p.y+d[1],key=x+","+y;
      if(map[y]?.[x]===1&&!seen.has(key)){seen.add(key);queue.push({x,y});}
    }
  }
  return seen;
}
const reachable=mazeReachable(maze.map,maze.start);
assert.ok(reachable.has(maze.exit.x+","+maze.exit.y),"maze exit is reachable");
assert.equal(maze.relics.length,6,"explorer game always has six objectives");
for(const point of [...maze.relics,...maze.enemies])assert.equal(maze.map[point.y][point.x],1,"maze entity is placed on a walkable tile");

const arena=buildArena(createRandom(6789));
function circleHitsRect(x,y,r,o){
  const px=Math.max(o.x,Math.min(x,o.x+o.w)),py=Math.max(o.y,Math.min(y,o.y+o.h));
  return Math.hypot(x-px,y-py)<r;
}
assert.equal(arena.relics.length,9,"arena has nine objectives");
for(const point of [arena.center,arena.exit,...arena.relics,...arena.enemies]){
  assert.ok(!arena.obstacles.some(o=>circleHitsRect(point.x,point.y,18,o)),"arena spawn/objective/exit avoids solid obstacles");
}

const platformer=buildPlatformer(createRandom(2468));
assert.ok(platformer.platforms.length>=18,"platformer has a sequence of platforms and a final landing");
assert.ok(platformer.exit.x>=platformer.platforms.at(-1).x&&platformer.exit.x<=platformer.platforms.at(-1).x+platformer.platforms.at(-1).w,"platformer exit sits on its final platform");
for(let i=1;i<platformer.platforms.length;i++){
  const previous=platformer.platforms[i-1],current=platformer.platforms[i];
  const gap=current.x-(previous.x+previous.w);
  assert.ok(gap>=0&&gap<=101,"platform gaps remain within the designed jump range");
}
const mazeItem=toWorldPoint("explorer",{x:3,y:7,id:"sigil"});
assert.deepEqual(mazeItem,{x:112,y:240,id:"sigil"},"maze relics and enemies are converted from cells to world pixels");
const arenaItem=toWorldPoint("arena",{x:123,y:456});
assert.deepEqual(arenaItem,{x:123,y:456},"arena entities stay in world coordinates");
assert.ok(forge.includes('function forge(restartCurrent=false,savedWorld=null)'),"forge supports both deterministic restart and saved-world loading");
assert.ok(forge.includes('const worldSerial=restartCurrent&&game?game.serial:'),"restart reuses the current world serial instead of generating a new one");
assert.ok(forge.includes('serial=Math.max(serial,worldSerial)'),"loading a saved world keeps later generated serials fresh");
assert.ok(forge.includes('addEventListener("click",()=>forge(true))'),"restart action replays the same world");
// Exercise many independent seeds so random layouts do not rely on one lucky fixture.
for(let seed=1;seed<=40;seed++){
  const generatedMaze=buildMaze(createRandom(seed*7919),31,21);
  const seen=mazeReachable(generatedMaze.map,generatedMaze.start);
  assert.ok(seen.has(generatedMaze.exit.x+","+generatedMaze.exit.y),`maze exit remains reachable for seed ${seed}`);
  assert.equal(generatedMaze.relics.length,6,`maze objectives remain complete for seed ${seed}`);
  for(const point of [...generatedMaze.relics,...generatedMaze.enemies]){
    assert.equal(generatedMaze.map[point.y][point.x],1,`maze actors remain on walkable tiles for seed ${seed}`);
  }

  const generatedArena=buildArena(createRandom(seed*15401));
  for(const point of [generatedArena.center,generatedArena.exit,...generatedArena.relics,...generatedArena.enemies]){
    assert.ok(!generatedArena.obstacles.some(o=>circleHitsRect(point.x,point.y,18,o)),`arena placement remains unobstructed for seed ${seed}`);
  }

  const generatedPlatformer=buildPlatformer(createRandom(seed*31337));
  assert.ok(generatedPlatformer.exit.x>=generatedPlatformer.platforms.at(-1).x&&
    generatedPlatformer.exit.x<=generatedPlatformer.platforms.at(-1).x+generatedPlatformer.platforms.at(-1).w,
    `platformer exit remains on the final platform for seed ${seed}`);
  for(let i=1;i<generatedPlatformer.platforms.length;i++){
    const previous=generatedPlatformer.platforms[i-1],current=generatedPlatformer.platforms[i];
    const gap=current.x-(previous.x+previous.w);
    assert.ok(gap>=0&&gap<=101,`platform jump gap remains in range for seed ${seed}`);
    assert.ok(Math.abs(current.y-previous.y)<=48,`platform height change remains manageable for seed ${seed}`);
  }
}
assert.equal(hashSeed("jarvis"),hashSeed("jarvis"),"seed hashing is stable");

async function simulateServiceWorker(){
  const handlers={},stored=new Map(),cacheNames=new Set(["jarvis-old-cache"]);
  const cache={
    async addAll(paths){for(const path of paths)stored.set(new URL(path,"https://demo.test/Jarvis/sw.js").href,new Response("pre-cached"));},
    async put(request,response){stored.set(request.url,response.clone());}
  };
  const caches={
    async open(name){cacheNames.add(name);return cache;},
    async keys(){return [...cacheNames];},
    async delete(name){return cacheNames.delete(name);},
    async match(request){return stored.get(request.url)?.clone();}
  };
  let networkCalls=0;
  const self={location:{origin:"https://demo.test"},clients:{async claim(){}},skipWaiting(){},addEventListener(name,fn){handlers[name]=fn;}};
  vm.runInNewContext(sw,{self,caches,fetch:async()=>{networkCalls++;return new Response("network",{status:200});},URL,Promise,Response});
  const install=[];handlers.install({waitUntil(p){install.push(p);}});await Promise.all(install);
  assert.ok(stored.has("https://demo.test/Jarvis/"),"app entry is precached");
  assert.ok(stored.has("https://demo.test/Jarvis/game-studio.mjs"),"game engine is precached for repeat launches");
  assert.ok(stored.has("https://demo.test/Jarvis/assistant.html"),"assistant page is precached");
  const activate=[];handlers.activate({waitUntil(p){activate.push(p);}});await Promise.all(activate);
  assert.ok(!cacheNames.has("jarvis-old-cache"),"old Jarvis cache is removed");
  let responsePromise;
  handlers.fetch({request:{method:"GET",url:"https://demo.test/Jarvis/",mode:"navigate"},respondWith(p){responsePromise=p;}});
  assert.equal(await (await responsePromise).text(),"pre-cached","cached home screen is served offline");
  assert.equal(networkCalls,0,"offline navigation does not hit network");
  let cross=false;handlers.fetch({request:{method:"GET",url:"https://cdn.example/model.bin",mode:"cors"},respondWith(){cross=true;}});
  assert.equal(cross,false,"cross-origin model traffic is not intercepted");
  let post=false;handlers.fetch({request:{method:"POST",url:"https://demo.test/Jarvis/api",mode:"cors"},respondWith(){post=true;}});
  assert.equal(post,false,"POST requests are not intercepted");
}
for(let i=0;i<20;i++)await simulateServiceWorker();
console.log("Jarvis Game Studio checks passed: deterministic generation, connected mazes, safe arena placements, reachable platformer layout, mobile controls, and 20 PWA cache/offline cycles.");
