import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { interpretGamePrompt, buildPromptObjective } from "./game-intent.mjs";
import { createGameSpec, validateGameSpec } from "./game-spec.mjs";
import {
  buildArena, buildMaze, buildPlatformer, createRandom, findMazePathWaypoint,
  generateGameBlueprint, hashSeed, toWorldPoint, isTextInputTarget
} from "./game-studio.mjs";

const html=readFileSync(new URL("./index.html",import.meta.url),"utf8");
const assistant=readFileSync(new URL("./assistant.html",import.meta.url),"utf8");
const sw=readFileSync(new URL("./sw.js",import.meta.url),"utf8");
const forge=readFileSync(new URL("./game-studio.mjs",import.meta.url),"utf8");
const manifest=JSON.parse(readFileSync(new URL("./manifest.webmanifest",import.meta.url),"utf8"));

assert.ok(html.includes("Dream it."),"Game Studio is the browser home screen");
assert.ok(html.includes('id="game-prompt"'),"game prompt input exists");
assert.ok(html.includes('id="prompt-understanding"'),"the studio shows its prompt interpretation before generation");
assert.ok(html.includes('id="forge-button"'),"Forge action exists");
assert.ok(html.includes('id="game-canvas"'),"playable canvas exists");
assert.ok(!html.includes("data-game-mode="),"the user-facing fixed gameplay template selector is removed");
assert.ok(html.includes('id="game-spec-output"'),"the generated structured specification can be inspected");
assert.ok(html.includes('id="export-game-spec-button"'),"the generated specification can be exported for Unreal Engine");
assert.ok(html.includes("game/Unreal/Saved/Jarvis/GameSpec.json"),"the export handoff path is documented in the UI");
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
assert.ok(sw.includes("game-intent.mjs"),"service worker pre-caches the prompt interpreter");
assert.ok(sw.includes("game-spec.mjs"),"service worker pre-caches the structured game specification module");
assert.ok(sw.includes("assistant.html"),"service worker pre-caches the secondary assistant");
assert.ok(sw.includes("jarvis-v1.2-pwa-shell-v8"),"PWA cache was invalidated for the Unreal GameSpec export workflow");
assert.ok(forge.includes("requestAnimationFrame(frame)"),"game runtime has a live frame loop");
assert.ok(forge.includes("function exportGameSpec()"),"Game Studio can export its generated spec for UE5");
assert.ok(forge.includes("Jarvis-GameSpec-"),"exported specs have stable descriptive filenames");
assert.ok(forge.includes("function hasLineOfSight"),"stealth gameplay uses obstacle-aware line of sight");
assert.ok(forge.includes("function findMazePathWaypoint"),"maze enemy movement has corridor-aware pathfinding");
assert.ok(forge.includes("function drawPlatformBackdrop"),"platformer environments render their own scenery");
assert.ok(forge.includes("drawFloorDetail(px,py,cell,b.themeKey,b.seed)"),"exploration tiles use setting-specific visual details");
assert.ok(forge.includes("SPOTTED · BREAK LINE OF SIGHT"),"stealth detection feedback is visible to the player");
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
assert.ok(a.spec&&a.spec.schemaVersion===1,"every generated blueprint carries the structured game specification");
assert.equal(a.spec.seed,a.seed,"blueprint and specification share the same deterministic seed");
assert.equal(a.title,same.title,"same seed produces the same title");
assert.deepEqual(a.world,same.world,"same seed produces the same playable layout");
assert.notEqual(a.id,different.id,"new forge serial produces a fresh world seed");
assert.equal(a.themeKey,"ocean","specific underwater setting wins over a generic neon style");
assert.equal(a.mode,"platformer","parkour prompts choose platformer mode");
assert.equal(generateGameBlueprint("a forest maze",1,"auto").themeKey,"forest");
assert.equal(generateGameBlueprint("an ice arena survival game",1,"auto").mode,"arena");
const evasionIntent=interpretGamePrompt("A neon arena where I dodge roaming security drones","auto");
assert.equal(evasionIntent.style,"evasion","dodge prompts select the evasion gameplay style");
assert.equal(evasionIntent.mode,"arena","evasion prompts select the arena runtime");
assert.ok(buildPromptObjective(evasionIntent,9).startsWith("Dodge the roaming"),"evasion objective describes the supported gameplay loop");

assert.equal(generateGameBlueprint("a dungeon adventure",1,"auto").mode,"explorer");
assert.equal(generateGameBlueprint("anything",1,"arena").mode,"arena");

const stealthIntent=interpretGamePrompt("A stealth mystery inside a haunted mansion", "auto");
assert.equal(stealthIntent.themeKey,"haunt","haunted settings receive their own art direction");
assert.equal(stealthIntent.mode,"explorer","stealth missions use the exploration runtime");
assert.equal(stealthIntent.style,"stealth","stealth intent is not discarded");
assert.ok(stealthIntent.matchedStyles.includes("mystery"),"combined gameplay intent is retained");
assert.ok(stealthIntent.unsupported.some(value=>value.includes("case-solving")),"a secondary mystery request is not silently discarded");
assert.equal(stealthIntent.setting,"Haunted Mansion","the named setting is retained");
assert.ok(buildPromptObjective(stealthIntent,6).includes("hollow spirits"),"mission objective names the prompt-matched threat");
const cosmicIntent=interpretGamePrompt("Explore a derelict space station", "auto");
assert.equal(cosmicIntent.themeKey,"cosmic","space settings are distinct from generic cyberpunk");
assert.equal(cosmicIntent.setting,"Derelict Space Station","specific space setting is retained");
const allThemes=[
  ["a magical forest grove","forest"],["a neon city","cyber"],["a coral reef","ocean"],
  ["a desert canyon","desert"],["a winter glacier","ice"],["a volcano fortress","ember"],
  ["a derelict space station","cosmic"],["a haunted crypt","haunt"],["floating sky islands","royal"]
];
for(const [prompt,expected] of allThemes)assert.equal(interpretGamePrompt(prompt,"auto").themeKey,expected,"setting parser recognizes "+expected+" prompts");
const medievalIntent=interpretGamePrompt("A dragon adventure in a medieval castle", "auto");
assert.equal(medievalIntent.themeKey,"royal","castle and medieval prompts use the fantasy setting");
const racingIntent=interpretGamePrompt("Make a car racing game in a neon city", "auto");
assert.ok(racingIntent.unsupported.length>0,"unsupported gameplay is explicitly identified");
assert.ok(racingIntent.preview.includes("Not implemented yet"),"unsupported systems are disclosed before forging");
const puzzleIntent=interpretGamePrompt("An underwater puzzle temple", "auto");
assert.ok(puzzleIntent.unsupported.some(value=>value.includes("puzzle logic")),"puzzle prompts disclose missing multi-step puzzle mechanics");
const mysteryIntent=interpretGamePrompt("A detective mystery in a haunted mansion", "auto");
assert.ok(mysteryIntent.unsupported.some(value=>value.includes("case-solving")),"mystery prompts disclose missing investigative logic");
const rescueIntent=interpretGamePrompt("Rescue the crew in a derelict space station", "auto");
assert.ok(rescueIntent.unsupported.some(value=>value.includes("rescue")),"rescue prompts disclose missing NPC interactions");
assert.ok(buildPromptObjective(puzzleIntent,6).includes("not implemented yet"),"puzzle objective does not pretend the missing puzzle system exists");
assert.ok(buildPromptObjective(mysteryIntent,6).includes("not implemented yet"),"mystery objective does not pretend to investigate clues");
assert.ok(buildPromptObjective(rescueIntent,6).includes("not implemented yet"),"rescue objective does not pretend NPCs can be escorted");
assert.equal(interpretGamePrompt("A dragon quest in a magical kingdom","auto").themeKey,"royal","dragon fantasy prompts use fantasy art direction");
assert.equal(interpretGamePrompt("A parkour adventure", "arena").mode,"arena","a manual mode choice overrides automatic intent");
assert.ok(interpretGamePrompt("A boss fight in an open world", "auto").unsupported.some(value=>value.includes("boss fights")),"boss combat is not advertised before it exists");
assert.ok(interpretGamePrompt("A multiplayer co-op adventure", "auto").unsupported.some(value=>value.includes("multiplayer")),"networked multiplayer is disclosed as unsupported");
assert.ok(interpretGamePrompt("Ride a dragon across the kingdom", "auto").unsupported.some(value=>value.includes("flight")),"mounted flight is disclosed as unsupported");
assert.ok(buildPromptObjective(interpretGamePrompt("A parkour adventure","arena"),6).includes("Prototype approximation"),"manual mode overrides do not promise platforming mechanics");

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
const firstWaypoint=findMazePathWaypoint(maze.map,{x:maze.start.x*32+16,y:maze.start.y*32+16},{x:maze.exit.x*32+16,y:maze.exit.y*32+16});
assert.ok(firstWaypoint,"maze enemies receive a next waypoint toward their target");
assert.equal(maze.map[Math.floor(firstWaypoint.y/32)][Math.floor(firstWaypoint.x/32)],1,"maze pathfinding never routes through a wall");
assert.equal(findMazePathWaypoint([[1,0,1]],{x:16,y:16},{x:80,y:16}),null,"maze pathfinding handles disconnected targets safely");
assert.equal(maze.relics.length,6,"explorer game always has six objectives");
for(const point of [...maze.relics,...maze.enemies])assert.equal(maze.map[point.y][point.x],1,"maze entity is placed on a walkable tile");

const arena=buildArena(createRandom(6789));
function circleHitsRect(x,y,r,o){
  const px=Math.max(o.x,Math.min(x,o.x+o.w)),py=Math.max(o.y,Math.min(y,o.y+o.h));
  return Math.hypot(x-px,y-py)<r;
}

function simulatePlatformerJump(previous,next){
  const playerWidth=23,playerHeight=34,dt=1/120;
  let x=previous.x+previous.w-playerWidth-1,y=previous.y-playerHeight,vy=-650;
  for(let frame=0;frame<240;frame++){
    const previousBottom=y+playerHeight;
    x+=250*dt;vy=Math.min(900,vy+1650*dt);y+=vy*dt;
    if(vy>=0&&previousBottom<=next.y+8&&y+playerHeight>=next.y&&
      x+playerWidth>next.x+3&&x<next.x+next.w-3)return true;
    if(y>700)return false;
  }
  return false;
}
assert.equal(arena.relics.length,9,"arena has nine objectives");
for(let i=0;i<arena.obstacles.length;i++)for(let j=i+1;j<arena.obstacles.length;j++){
  const a=arena.obstacles[i],b=arena.obstacles[j];
  assert.ok(!(a.x<b.x+b.w+26&&a.x+a.w+26>b.x&&a.y<b.y+b.h+26&&a.y+a.h+26>b.y),"arena props do not overlap or crowd each other");
}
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
  assert.ok(simulatePlatformerJump(previous,current),"the player can physically clear every generated platform gap");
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
  const waypoint=findMazePathWaypoint(generatedMaze.map,{x:48,y:48},{x:generatedMaze.exit.x*32+16,y:generatedMaze.exit.y*32+16});
  assert.ok(waypoint,"maze pathfinding finds an enemy route for seed "+seed);
  assert.equal(generatedMaze.map[Math.floor(waypoint.y/32)][Math.floor(waypoint.x/32)],1,"maze pathfinding stays in corridors for seed "+seed);
  assert.equal(generatedMaze.relics.length,6,`maze objectives remain complete for seed ${seed}`);
  for(const point of [...generatedMaze.relics,...generatedMaze.enemies]){
    assert.equal(generatedMaze.map[point.y][point.x],1,`maze actors remain on walkable tiles for seed ${seed}`);
  }

  const generatedArena=buildArena(createRandom(seed*15401));
  for(let i=0;i<generatedArena.obstacles.length;i++)for(let j=i+1;j<generatedArena.obstacles.length;j++){
    const a=generatedArena.obstacles[i],b=generatedArena.obstacles[j];
    assert.ok(!(a.x<b.x+b.w+26&&a.x+a.w+26>b.x&&a.y<b.y+b.h+26&&a.y+a.h+26>b.y),`arena props remain spaced for seed ${seed}`);
  }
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
    assert.ok(simulatePlatformerJump(previous,current),"platform jump physics remain completable for seed "+seed);
  }
}
assert.equal(hashSeed("jarvis"),hashSeed("jarvis"),"seed hashing is stable");
for(const description of [
  "A stealth mystery in a haunted mansion",
  "A platformer across floating sky islands",
  "An underwater puzzle temple",
  "A survival arena in a volcanic island",
  "Explore a derelict space station",
  "A medieval castle adventure"
]){
  const first=generateGameBlueprint(description,3,"auto");
  const second=generateGameBlueprint(description,3,"auto");
  assert.equal(first.seed,second.seed,"prompt interpretation and seed remain deterministic");
  assert.ok(first.title.length>3,"every generated concept receives a readable title");
  assert.ok(first.objective.includes(first.intent.collectibleName),"mission objective reflects the selected setting");
  assert.ok(first.intent.preview.length>10,"the prompt interpretation is inspectable");
  assert.ok(["forest","cyber","ocean","desert","ice","ember","cosmic","haunt","royal"].includes(first.themeKey),"theme is a supported art direction");
}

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

const composedCity=createGameSpec("A first-person city driving game. Drive through neighborhoods, steer cars, inspect buildings, and deliver packages. Goal: deliver every package before sunset.",{seed:42});
assert.equal(composedCity.design.camera.perspective,"first-person","spec preserves requested camera perspective");
assert.ok(composedCity.design.world.environment.some(item=>item.id==="urban"),"spec infers the requested urban environment");
assert.ok(composedCity.design.systems.some(item=>item.id==="move"),"spec extracts movement mechanics");
assert.ok(composedCity.design.systems.some(item=>item.id==="interact"),"spec extracts interactions");
assert.equal(composedCity.design.objectives[0].description,"deliver every package before sunset","spec preserves explicit objective");
assert.equal("mode" in composedCity,false,"new spec is not routed through a fixed game mode");
assert.equal(validateGameSpec(composedCity).valid,true,"composed specification passes structural validation");
const composedFarm=createGameSpec("Plant crops, water fields, harvest wheat, trade goods, and manage a farm.");
const composedMystery=createGameSpec("Investigate a strange disappearance, search rooms, examine clues, and solve the case.");
assert.ok(composedFarm.design.systems.some(item=>item.id==="build"),"farming prompt produces construction and cultivation capability");
assert.ok(composedFarm.design.systems.some(item=>item.id==="manage"),"farming prompt produces management capability");
assert.ok(composedMystery.design.systems.some(item=>item.id==="investigate"),"mystery prompt produces investigation capability");
assert.notDeepEqual(composedCity.design.systems,composedFarm.design.systems,"city and farming prompts request distinct system sets");
assert.notDeepEqual(composedFarm.design.systems,composedMystery.design.systems,"farming and mystery prompts request distinct system sets");
const limitedSpec=createGameSpec("Sneak through a guarded building, investigate the archive, and escape.",{capabilityRegistry:{move:true}});
assert.ok(limitedSpec.validation.unsupportedCapabilities.includes("survive"),"unsupported mechanics are reported explicitly");
assert.ok(limitedSpec.validation.unsupportedCapabilities.includes("investigate"),"unimplemented systems are not silently claimed");
assert.deepEqual(createGameSpec("Explore a forest, climb the ridge, and discover the hidden observatory.",{seed:99}),createGameSpec("Explore a forest, climb the ridge, and discover the hidden observatory.",{seed:99}),"same prompt and seed produce deterministic specs");
assert.equal(createGameSpec("   ").validation.status,"invalid","empty prompts are rejected");

console.log("Jarvis Game Forge checks passed: semantic prompt interpretation, supported-feature warnings, themed objectives, stealth detection, corridor-aware enemy paths, connected mazes, spaced arena props across 40 seeds, physically simulated platformer jumps, mobile controls, and 20 PWA cache/offline cycles.");
