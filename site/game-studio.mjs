import { interpretGamePrompt, buildPromptObjective } from "./game-intent.mjs";
import { createGameSpec } from "./game-spec.mjs";
import { createDetailedGameSpec, createBuildPlan } from "./game-planner.mjs";
const TAU = Math.PI * 2;
const THEMES = {
  forest:{name:"Lumenwood",sky:"#071b1b",floor:"#12372f",wall:"#1c5848",glow:"#78f0b2",accent:"#d4ff9b",hazard:"#ff8d72"},
  cyber:{name:"Neon Circuit",sky:"#080b25",floor:"#151b42",wall:"#343c82",glow:"#62dcff",accent:"#f79aff",hazard:"#ff6fae"},
  ocean:{name:"Abyssal Reach",sky:"#061c32",floor:"#0e4260",wall:"#176587",glow:"#61e6ed",accent:"#b5fff5",hazard:"#ff987d"},
  desert:{name:"Solar Wastes",sky:"#281528",floor:"#76502f",wall:"#a96b3a",glow:"#ffd36b",accent:"#fff0a1",hazard:"#ff766e"},
  ice:{name:"Frostfall",sky:"#101d36",floor:"#34587b",wall:"#5a82a8",glow:"#a8e6ff",accent:"#efffff",hazard:"#ff9bb6"},
  ember:{name:"Emberwild",sky:"#220d16",floor:"#5c2528",wall:"#963d38",glow:"#ffb45e",accent:"#ffe19b",hazard:"#ff6c61"},
  cosmic:{name:"Outer Rim",sky:"#03091c",floor:"#101a35",wall:"#273b67",glow:"#70d7ff",accent:"#e1f7ff",hazard:"#ff70a6"},
  haunt:{name:"Hollow Manor",sky:"#100b20",floor:"#261d3b",wall:"#49355f",glow:"#b79cff",accent:"#f0e3ff",hazard:"#ff8da7"},
  royal:{name:"Crownlands",sky:"#171028",floor:"#342548",wall:"#644b7b",glow:"#d4a9ff",accent:"#ffe3a3",hazard:"#ff7e80"}
};
export function hashSeed(value){
  let h=2166136261;const text=String(value);
  for(let i=0;i<text.length;i++){h^=text.charCodeAt(i);h=Math.imul(h,16777619);}
  return h>>>0;
}
export function createRandom(seed){
  let a=seed>>>0;
  return function(){
    a+=0x6D2B79F5;let t=a;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);
    return ((t^(t>>>14))>>>0)/4294967296;
  };
}
const pick=(rng,items)=>items[Math.floor(rng()*items.length)];
const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
export function toWorldPoint(mode,point,cellSize=32){
  return mode==="explorer"?{...point,x:point.x*cellSize+cellSize/2,y:point.y*cellSize+cellSize/2}:{...point};
}

export function findMazePathWaypoint(map,from,to,cellSize=32){
  if(!Array.isArray(map)||!map.length||!Array.isArray(map[0]))return null;
  const height=map.length,width=map[0].length;
  const startX=Math.floor(from.x/cellSize),startY=Math.floor(from.y/cellSize);
  const goalX=Math.floor(to.x/cellSize),goalY=Math.floor(to.y/cellSize);
  if(startX<0||startY<0||goalX<0||goalY<0||startX>=width||goalX>=width||startY>=height||goalY>=height)return null;
  if(map[startY][startX]!==1||map[goalY][goalX]!==1)return null;
  const start=startY*width+startX,goal=goalY*width+goalX;
  if(start===goal)return {x:to.x,y:to.y};
  const previous=new Int32Array(width*height);previous.fill(-1);
  const queue=new Int32Array(width*height);let head=0,tail=0;queue[tail++]=start;previous[start]=start;
  const directions=[[1,0],[-1,0],[0,1],[0,-1]];
  while(head<tail&&previous[goal]===-1){
    const current=queue[head++],x=current%width,y=Math.floor(current/width);
    for(const [dx,dy] of directions){
      const nx=x+dx,ny=y+dy;
      if(nx<0||ny<0||nx>=width||ny>=height||map[ny][nx]!==1)continue;
      const next=ny*width+nx;if(previous[next]!==-1)continue;
      previous[next]=current;queue[tail++]=next;
      if(next===goal)break;
    }
  }
  if(previous[goal]===-1)return null;
  let step=goal;
  while(previous[step]!==start)step=previous[step];
  return {x:(step%width)*cellSize+cellSize/2,y:Math.floor(step/width)*cellSize+cellSize/2};
}
function reachable(map,start){
  const h=map.length,w=map[0].length,seen=Array.from({length:h},()=>Array(w).fill(false)),queue=[start],out=[];
  seen[start.y][start.x]=true;
  for(let i=0;i<queue.length;i++){
    const p=queue[i];out.push(p);
    for(const d of [[1,0],[-1,0],[0,1],[0,-1]]){
      const x=p.x+d[0],y=p.y+d[1];
      if(x<0||y<0||x>=w||y>=h||map[y][x]===0||seen[y][x])continue;
      seen[y][x]=true;queue.push({x,y});
    }
  }
  return out;
}
export function buildMaze(rng,width=31,height=21){
  width=Math.max(9,(width|1));height=Math.max(9,(height|1));
  const map=Array.from({length:height},()=>Array(width).fill(0));
  const start={x:1,y:1},stack=[start];map[1][1]=1;
  while(stack.length){
    const cur=stack[stack.length-1];
    const choices=[[2,0],[-2,0],[0,2],[0,-2]].map(d=>({x:cur.x+d[0],y:cur.y+d[1],dx:d[0],dy:d[1]}))
      .filter(p=>p.x>0&&p.y>0&&p.x<width-1&&p.y<height-1&&map[p.y][p.x]===0);
    if(!choices.length){stack.pop();continue;}
    const n=pick(rng,choices);map[cur.y+n.dy/2][cur.x+n.dx/2]=1;map[n.y][n.x]=1;stack.push({x:n.x,y:n.y});
  }
  const points=reachable(map,start);
  const exit=points.reduce((best,p)=>Math.abs(p.x-start.x)+Math.abs(p.y-start.y)>Math.abs(best.x-start.x)+Math.abs(best.y-start.y)?p:best,start);
  const candidates=points.filter(p=>dist(p,start)>4&&dist(p,exit)>2);
  for(let i=candidates.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[candidates[i],candidates[j]]=[candidates[j],candidates[i]];}
  const relics=candidates.slice(0,6);
  const occupied=new Set([start.x+","+start.y,exit.x+","+exit.y].concat(relics.map(p=>p.x+","+p.y)));
  const enemies=points.filter(p=>Math.abs(p.x-start.x)+Math.abs(p.y-start.y)>10&&!occupied.has(p.x+","+p.y)).slice(0,3);
  return {map,start,exit,relics,enemies};
}
export function buildArena(rng){
  const width=1800,height=1180,center={x:900,y:590},obstacles=[];
  for(let i=0;i<23;i++){
    let placed=false;
    for(let tries=0;tries<120&&!placed;tries++){
      const w=55+rng()*95,h=48+rng()*90;
      const x=100+rng()*(width-w-200),y=100+rng()*(height-h-200);
      const clearOfCenter=Math.hypot(x+w/2-center.x,y+h/2-center.y)>=245;
      const clearOfProps=!obstacles.some(o=>x<o.x+o.w+26&&x+w+26>o.x&&y<o.y+o.h+26&&y+h+26>o.y);
      if(clearOfCenter&&clearOfProps){obstacles.push({x,y,w,h});placed=true;}
    }
  }
  function freePoint(avoid){
    const isFree=p=>
      !obstacles.some(o=>p.x>o.x-28&&p.x<o.x+o.w+28&&p.y>o.y-28&&p.y<o.y+o.h+28)&&
      avoid.every(a=>dist(a,p)>=100);
    for(let i=0;i<250;i++){
      const p={x:80+rng()*(width-160),y:80+rng()*(height-160)};
      if(isFree(p))return p;
    }
    // Deterministic fallback: scan the map rather than returning a possibly blocked point.
    for(let y=80;y<=height-80;y+=40){
      for(let x=80;x<=width-80;x+=40){
        const p={x,y};
        if(isFree(p))return p;
      }
    }
    throw new Error("Could not place a safe arena spawn or objective.");
  }
  const relics=[];for(let i=0;i<9;i++)relics.push(freePoint([center].concat(relics)));
  const enemies=[];for(let i=0;i<4;i++)enemies.push(freePoint([center].concat(relics,enemies)));
  const exit=freePoint([center].concat(relics,enemies));
  return {width,height,center,obstacles,relics,enemies,exit};
}
export function buildPlatformer(rng){
  const platforms=[];let x=0,y=470;
  for(let i=0;i<18;i++){
    const w=i===0?300:190+rng()*90;
    if(i>0){x=platforms[i-1].x+platforms[i-1].w+55+rng()*45;y=Math.max(320,Math.min(510,y+(rng()-.5)*95));}
    platforms.push({x,y,w,h:26});
  }
  const relics=platforms.slice(1,-1).filter((p,i)=>i%2===0).map((p,i)=>({x:p.x+p.w*(.35+(i%2)*.3),y:p.y-45-(i%3)*12}));
  const enemies=platforms.slice(3,-1).filter((p,i)=>i%3===0).map((p,i)=>({x:p.x+p.w/2,y:p.y-24,minX:p.x+22,maxX:p.x+p.w-22,dir:i%2?-1:1}));
  const lastPlatform=platforms[platforms.length-1];
  const finalX=lastPlatform.x+lastPlatform.w;
  platforms.push({x:finalX,y:lastPlatform.y,w:300,h:26});
  return {width:finalX+300,height:700,platforms,relics,enemies,exit:{x:finalX+150,y:lastPlatform.y}};
}
export function generateGameBlueprint(description,serial=1,requestedMode="auto"){
  const prompt=String(description||"A mysterious adventure").trim().slice(0,500),seed=hashSeed(prompt+"|"+serial),rng=createRandom(seed);
  const intent=interpretGamePrompt(prompt,requestedMode);
  const themeKey=intent.themeKey,mode=intent.mode,theme=THEMES[themeKey];
  const world=mode==="explorer"?buildMaze(rng):mode==="arena"?buildArena(rng):buildPlatformer(rng);
  const objective=buildPromptObjective(intent,world.relics.length);
  const spec=createGameSpec(prompt,{seed});
  const planningSpec=createDetailedGameSpec(prompt,{seed});
  const buildPlan=createBuildPlan(planningSpec);
  return {id:seed.toString(16).padStart(8,"0"),seed,prompt,mode,themeKey,theme,title:intent.title,objective,intent,spec,planningSpec,buildPlan,world};
}
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export function isTextInputTarget(target){
  const tag=String(target?.tagName||"").toUpperCase();
  return Boolean(target?.isContentEditable)||["INPUT","TEXTAREA","SELECT"].includes(tag);
}
function circleRect(x,y,r,o){
  const px=clamp(x,o.x,o.x+o.w),py=clamp(y,o.y,o.y+o.h);
  return Math.hypot(x-px,y-py)<r;
}

export function mountGameStudio(){
  const $=id=>document.getElementById(id),canvas=$("game-canvas");
  if(!canvas)return;
  const ctx=canvas.getContext("2d");if(!ctx)throw new Error("This browser cannot create a 2D canvas context.");
  const W=960,H=540,keys=new Set(),touch=new Set(),SAVE_KEY="jarvis-game-studio-worlds-v1";
  let mode="auto",serial=0,game=null,last=0,jumpQueued=false;
  const validModes=new Set(["auto","explorer","platformer","arena"]);
  function status(text){$("game-status").textContent=text;}
  function refreshPromptUnderstanding(){
    const preview=$("prompt-understanding");if(!preview)return;
    const spec=createDetailedGameSpec($("game-prompt").value);
    const plan=createBuildPlan(spec);
    const systems=spec.design.systems.map(system=>system.id+" ("+system.verbs.join(", ")+")");
    const environments=spec.design.world.environment.map(item=>item.id);
    const summary=[
      systems.length?"Requested systems: "+systems.join("; "):"No explicit gameplay verbs detected yet.",
      "Camera: "+spec.design.camera.perspective,
      "World signals: "+(environments.join(", ")||"not specified"),
      "Requirements: "+spec.requirements.length+" · Build tasks: "+plan.tasks.length,
      spec.capabilityReport.partial.length?"Partial support: "+spec.capabilityReport.partial.join(", "):"No partial capabilities detected.",
      spec.capabilityReport.unsupported.length?"Not implemented: "+spec.capabilityReport.unsupported.join(", "):"No unsupported capabilities detected."
    ];
    preview.textContent=summary.join(" · ");
    preview.classList.toggle("warning",spec.capabilityReport.unsupported.length>0);
  }
  function readSavedWorlds(){
    try{
      const parsed=JSON.parse(localStorage.getItem(SAVE_KEY)||"[]");
      if(!Array.isArray(parsed))return [];
      return parsed.filter(item=>item&&typeof item.prompt==="string"&&item.prompt.length<=500&&
        /^[a-f0-9]{8}$/i.test(item.id)&&Number.isSafeInteger(item.serial)&&item.serial>0&&
        validModes.has(item.requestedMode)).slice(0,30);
    }catch{return [];}
  }
  function refreshSavedWorlds(){
    const select=$("saved-worlds"),selected=select.value,worlds=readSavedWorlds();
    select.replaceChildren();
    if(!worlds.length){
      const option=document.createElement("option");option.value="";option.textContent="No saved worlds yet";select.append(option);
    }else{
      for(const world of worlds){
        const option=document.createElement("option");option.value=world.id;
        option.textContent=world.title+" · "+world.id.toUpperCase();select.append(option);
      }
      select.value=worlds.some(world=>world.id===selected)?selected:worlds[0].id;
    }
    $("load-world-button").disabled=!worlds.length;
  }
  function saveCurrentWorld(){
    if(!game)return;
    const record={id:game.blueprint.id,prompt:game.blueprint.prompt,serial:game.serial,
      requestedMode:game.requestedMode,title:game.blueprint.title,savedAt:Date.now()};
    try{
      const worlds=readSavedWorlds().filter(world=>world.id!==record.id);
      worlds.unshift(record);localStorage.setItem(SAVE_KEY,JSON.stringify(worlds.slice(0,30)));
      refreshSavedWorlds();$("saved-worlds").value=record.id;status("WORLD SAVED ON THIS DEVICE");
    }catch{status("SAVE UNAVAILABLE · BROWSER STORAGE IS BLOCKED");}
  }
  function loadSavedWorld(){
    const id=$("saved-worlds").value,record=readSavedWorlds().find(world=>world.id===id);
    if(!record){status("CHOOSE A SAVED WORLD FIRST");return;}
    $("game-prompt").value=record.prompt;setMode(record.requestedMode);forge(false,record);
  }
  async function shareCurrentWorld(){
    if(!game)return;
    const url=new URL(location.href);
    url.search="";url.searchParams.set("prompt",game.blueprint.prompt);
    url.searchParams.set("mode",game.requestedMode);url.searchParams.set("serial",String(game.serial));
    try{
      if(typeof navigator.share==="function"){
        await navigator.share({title:game.blueprint.title,text:"Play this Jarvis-created world:",url:url.href});
        status("WORLD SHARE LINK READY");
      }else if(navigator.clipboard&&typeof navigator.clipboard.writeText==="function"){
        await navigator.clipboard.writeText(url.href);status("WORLD LINK COPIED");
      }else status("COPY THIS PAGE URL TO SHARE YOUR WORLD");
    }catch(error){if(error?.name!=="AbortError")status("SHARE UNAVAILABLE · COPY THE PAGE URL");}
  }
  function hud(){
    if(!game)return;
    $("hud-title").textContent=game.blueprint.title;
    $("hud-mode").textContent=game.blueprint.intent.styleLabel.toUpperCase()+" · "+game.blueprint.mode.toUpperCase();
    $("hud-relics").textContent=game.collected+"/"+game.blueprint.world.relics.length;
    $("hud-lives").textContent="♥".repeat(Math.max(0,game.player.lives))+"♡".repeat(Math.max(0,3-game.player.lives));
    $("hud-objective").textContent=game.blueprint.objective;
  }
  function exportBuildPlan(){
    if(!game?.blueprint?.planningSpec||!game?.blueprint?.buildPlan)return;
    const payload={gameSpec:game.blueprint.planningSpec,buildPlan:game.blueprint.buildPlan};
    const blob=new Blob([JSON.stringify(payload,null,2)],{type:"application/json"});
    const url=URL.createObjectURL(blob);
    const link=document.createElement("a");
    link.href=url;
    link.download="Jarvis-GameSpec-BuildPlan-"+game.blueprint.id+".json";
    document.body.append(link);link.click();link.remove();
    window.setTimeout(()=>URL.revokeObjectURL(url),1000);
    status("UNREAL GENERATION INPUT EXPORTED");
  }
  function exportGameSpec(){
    if(!game?.blueprint?.spec)return;
    const json=JSON.stringify(game.blueprint.spec,null,2);
    const blob=new Blob([json],{type:"application/json"});
    const url=URL.createObjectURL(blob);
    const link=document.createElement("a");
    link.href=url;
    link.download="Jarvis-GameSpec-"+game.blueprint.id+".json";
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(()=>URL.revokeObjectURL(url),1000);
    status("UNREAL GAME SPEC EXPORTED");
  }
  function forge(restartCurrent=false,savedWorld=null){
    const prompt=restartCurrent&&game?game.blueprint.prompt:(savedWorld?.prompt||$("game-prompt").value.trim()||"A mysterious adventure through an ancient world");
    const requestedMode=restartCurrent&&game?game.requestedMode:(savedWorld?.requestedMode||mode);
    const savedSerial=Number.isSafeInteger(savedWorld?.serial)&&savedWorld.serial>0?savedWorld.serial:null;
    const worldSerial=restartCurrent&&game?game.serial:(savedSerial??(serial+1));
    serial=Math.max(serial,worldSerial);
    const b=generateGameBlueprint(prompt,worldSerial,requestedMode),w=b.world;
    const specOutput=$("game-spec-output");if(specOutput)specOutput.textContent=JSON.stringify(b.planningSpec||b.spec,null,2);
    const exportButton=$("export-game-spec-button");if(exportButton)exportButton.disabled=false;
    const planButton=$("export-build-plan-button");if(planButton)planButton.disabled=false;
    const player=b.mode==="platformer"
      ?{x:70,y:w.platforms[0].y-34,w:23,h:34,vx:0,vy:0,grounded:false,lives:3,invuln:0}
      :{x:b.mode==="explorer"?w.start.x*32+16:w.center.x,y:b.mode==="explorer"?w.start.y*32+16:w.center.y,r:12,lives:3,invuln:0,dash:0};
    const worldPoint=e=>toWorldPoint(b.mode,e,32);
    game={blueprint:b,serial:worldSerial,requestedMode,player,playerStart:{x:player.x,y:player.y},collected:0,state:"playing",elapsed:0,enemies:w.enemies.map((e,i)=>{
        const point=worldPoint(e);return {...point,homeX:point.x,homeY:point.y,phase:i*1.73,alert:false,r:b.mode==="platformer"?13:12,speed:b.mode==="arena"?80+i*8:b.mode==="explorer"?42+i*7:50};
      }),relics:w.relics.map((e,i)=>({...worldPoint(e),active:true,phase:i*1.7})),particles:[],camera:{x:0,y:0},dashCooldown:0,hitFlash:0,paused:false,message:""};
    $("game-placeholder").hidden=true;$("game-hud").hidden=false;$("game-actions").hidden=false;$("touch-controls").hidden=false;
    $("game-title").textContent=b.title;$("forge-button").textContent="FORGE ANOTHER";$("game-stage").classList.add("active");
    hud();status("WORLD FORGED · "+b.intent.styleLabel.toUpperCase()+" · SEED "+b.id.toUpperCase()+(b.intent.unsupported.length?" · APPROXIMATION":""));$("game-stage").scrollIntoView({behavior:"smooth",block:"nearest"});last=0;render(0);
  }
  function solid(x,y,r){
    const w=game.blueprint.world;
    if(game.blueprint.mode==="explorer"){
      const cell=32,map=w.map;
      for(const d of [[-r,-r],[r,-r],[-r,r],[r,r]]){
        const tx=Math.floor((x+d[0])/cell),ty=Math.floor((y+d[1])/cell);
        if(!map[ty]||map[ty][tx]!==1)return true;
      }
      return false;
    }
    if(game.blueprint.mode==="arena"){
      if(x<r||y<r||x>w.width-r||y>w.height-r)return true;
      return w.obstacles.some(o=>circleRect(x,y,r,o));
    }
    return false;
  }
  function hasLineOfSight(ax,ay,bx,by){
    const distance=Math.hypot(bx-ax,by-ay),steps=Math.ceil(distance/8);
    for(let i=1;i<steps;i++){
      const x=ax+(bx-ax)*i/steps,y=ay+(by-ay)*i/steps;
      if(solid(x,y,2))return false;
    }
    return true;
  }
  function hurt(){
    if(game.player.invuln>0||game.state!=="playing")return;
    const p=game.player;p.lives--;p.invuln=1.2;game.hitFlash=.18;
    if(p.lives<=0){game.state="lost";game.message="The world got the better of you. Forge a new run and try a different route.";}
    else{p.x=game.playerStart.x;p.y=game.playerStart.y;if(game.blueprint.mode==="platformer"){p.vx=0;p.vy=0;}}
    hud();
  }
  function collectItems(p){
    for(const item of game.relics){
      if(!item.active)continue;
      const dx=game.blueprint.mode==="platformer"?p.x+p.w/2-item.x:p.x-item.x;
      const dy=game.blueprint.mode==="platformer"?p.y+p.h/2-item.y:p.y-item.y;
      if(Math.hypot(dx,dy)<(game.blueprint.mode==="platformer"?28:23)){
        item.active=false;game.collected++;hud();
        if(game.particles.length<100)for(let i=0;i<7;i++)game.particles.push({x:item.x,y:item.y,vx:(Math.random()-.5)*110,vy:(Math.random()-.5)*110,life:.5});
      }
    }
  }
  function update(dt){
    if(!game||game.state!=="playing"||game.paused)return;
    const p=game.player,w=game.blueprint.world,m=game.blueprint.mode,b=game.blueprint;
    game.elapsed+=dt;p.invuln=Math.max(0,p.invuln-dt);game.hitFlash=Math.max(0,game.hitFlash-dt);
    const dx=(keys.has("ArrowRight")||keys.has("KeyD")||touch.has("right")?1:0)-(keys.has("ArrowLeft")||keys.has("KeyA")||touch.has("left")?1:0);
    const dy=(keys.has("ArrowDown")||keys.has("KeyS")||touch.has("down")?1:0)-(keys.has("ArrowUp")||keys.has("KeyW")||touch.has("up")?1:0);
    if(m!=="platformer"){
      const length=Math.hypot(dx,dy)||1, dashing=(keys.has("ShiftLeft")||keys.has("ShiftRight")||touch.has("dash"));
      if(dashing&&game.dashCooldown<=0){p.dash=.16;game.dashCooldown=1.1;}
      const speed=(m==="arena"?220:190)*(p.dash>0?3.1:1),step=speed*dt;
      if(!solid(p.x+dx/length*step,p.y,p.r))p.x+=dx/length*step;
      if(!solid(p.x,p.y+dy/length*step,p.r))p.y+=dy/length*step;
      p.dash=Math.max(0,(p.dash||0)-dt);game.dashCooldown=Math.max(0,game.dashCooldown-dt);
      let spotted=false;
      for(const enemy of game.enemies){
        const toPlayerX=p.x-enemy.x,toPlayerY=p.y-enemy.y,distance=Math.hypot(toPlayerX,toPlayerY)||1;
        let vx=toPlayerX,vy=toPlayerY,speed=enemy.speed;
        if(m==="explorer"&&(b.intent.style!=="stealth"||enemy.alert)){
          const waypoint=findMazePathWaypoint(w.map,enemy,p);
          if(waypoint){vx=waypoint.x-enemy.x;vy=waypoint.y-enemy.y;}
        }
        if(b.intent.style==="stealth"){
          enemy.alert=distance<174&&hasLineOfSight(enemy.x,enemy.y,p.x,p.y);spotted=spotted||enemy.alert;
          if(!enemy.alert){
            const patrolRadius=m==="explorer"?4:22;
            const targetX=enemy.homeX+Math.cos(game.elapsed*.9+enemy.phase)*patrolRadius;
            const targetY=enemy.homeY+Math.sin(game.elapsed*.9+enemy.phase)*patrolRadius*.8;
            vx=targetX-enemy.x;vy=targetY-enemy.y;speed*=.62;
          }else speed*=1.25;
        }
        const len=Math.hypot(vx,vy)||1,ex=vx/len*speed*dt,ey=vy/len*speed*dt;
        if(!solid(enemy.x+ex,enemy.y,enemy.r))enemy.x+=ex;
        if(!solid(enemy.x,enemy.y+ey,enemy.r))enemy.y+=ey;
        if(Math.hypot(p.x-enemy.x,p.y-enemy.y)<p.r+enemy.r)hurt();
      }
      collectItems(p);
      const exit=m==="explorer"?{x:w.exit.x*32+16,y:w.exit.y*32+16}:w.exit;
      if(Math.hypot(p.x-exit.x,p.y-exit.y)<32){
        if(game.collected>=w.relics.length){game.state="won";game.message="Gate unlocked. You made it through this world.";}
        else game.message="The gate needs "+(w.relics.length-game.collected)+" more spark(s).";
      }else game.message="";
      if(b.intent.style==="stealth"&&spotted&&game.state==="playing"&&!game.message)game.message="SPOTTED · BREAK LINE OF SIGHT";
    }else{
      p.vx=dx*250;if(jumpQueued&&p.grounded){p.vy=-650;p.grounded=false;}jumpQueued=false;
      const previousBottom=p.y+p.h;p.x=clamp(p.x+p.vx*dt,0,w.width-p.w);p.vy=Math.min(900,p.vy+1650*dt);p.y+=p.vy*dt;p.grounded=false;
      for(const platform of w.platforms){
        if(p.vy>=0&&previousBottom<=platform.y+8&&p.y+p.h>=platform.y&&p.x+p.w>platform.x+3&&p.x<platform.x+platform.w-3){
          p.y=platform.y-p.h;p.vy=0;p.grounded=true;
        }
      }
      for(const enemy of game.enemies){
        enemy.x+=enemy.dir*enemy.speed*dt;
        if(enemy.x<enemy.minX){enemy.x=enemy.minX;enemy.dir=1;}
        if(enemy.x>enemy.maxX){enemy.x=enemy.maxX;enemy.dir=-1;}
        if(Math.abs(p.x+p.w/2-enemy.x)<24&&Math.abs(p.y+p.h/2-enemy.y)<26)hurt();
      }
      collectItems(p);
      if(p.y>w.height+120)hurt();
      if(p.x+p.w>w.exit.x-16&&p.y+p.h<w.exit.y+60&&p.y+p.h>w.exit.y-90){
        if(game.collected>=w.relics.length){game.state="won";game.message="Beacon reached. The sky is yours.";}
        else game.message="Find "+(w.relics.length-game.collected)+" more sky shard(s).";
      }else game.message="";
    }
    game.particles=game.particles.filter(q=>q.life>0);
    for(const q of game.particles){q.x+=q.vx*dt;q.y+=q.vy*dt;q.life-=dt;}
    hud();
  }
  function rounded(x,y,w,h,r,fill,stroke){
    ctx.beginPath();ctx.roundRect(x,y,w,h,r);
    if(fill){ctx.fillStyle=fill;ctx.fill();}
    if(stroke){ctx.strokeStyle=stroke;ctx.stroke();}
  }
  function crystal(x,y,size,color,time){
    const key=game.blueprint.themeKey;ctx.save();ctx.translate(x,y);ctx.rotate(Math.sin(time*2+y)*.12);ctx.shadowColor=color;ctx.shadowBlur=18;ctx.fillStyle=color;
    if(key==="ocean"){
      const pearl=ctx.createRadialGradient(-size*.3,-size*.35,1,0,0,size*1.2);pearl.addColorStop(0,"#fff");pearl.addColorStop(.45,color);pearl.addColorStop(1,"#14506a");ctx.fillStyle=pearl;ctx.beginPath();ctx.arc(0,0,size*.82,0,TAU);ctx.fill();ctx.strokeStyle="rgba(255,255,255,.55)";ctx.lineWidth=1;ctx.beginPath();ctx.arc(0,0,size*.55,0,TAU);ctx.stroke();
    }else if(key==="cyber"){
      ctx.beginPath();ctx.roundRect(-size*.8,-size*.8,size*1.6,size*1.6,3);ctx.fill();ctx.shadowBlur=0;ctx.strokeStyle="#fff";ctx.lineWidth=1.4;ctx.strokeRect(-size*.38,-size*.38,size*.76,size*.76);
    }else if(key==="haunt"){
      ctx.beginPath();ctx.roundRect(-size*.58,-size*.7,size*1.16,size*1.4,3);ctx.fill();ctx.shadowBlur=0;ctx.fillStyle="#342346";ctx.fillRect(-size*.34,-size*.35,size*.68,size*.7);ctx.fillStyle="#fff0c4";ctx.beginPath();ctx.arc(0,0,size*.18,0,TAU);ctx.fill();
    }else if(key==="royal"){
      ctx.beginPath();ctx.moveTo(0,-size);ctx.lineTo(size*.82,-size*.35);ctx.lineTo(size*.62,size*.62);ctx.lineTo(0,size);ctx.lineTo(-size*.62,size*.62);ctx.lineTo(-size*.82,-size*.35);ctx.closePath();ctx.fill();ctx.shadowBlur=0;ctx.fillStyle="#fff2c9";ctx.beginPath();ctx.arc(0,0,size*.23,0,TAU);ctx.fill();
    }else if(key==="forest"){
      ctx.beginPath();ctx.ellipse(0,0,size*.55,size,Math.PI/4,0,TAU);ctx.fill();ctx.shadowBlur=0;ctx.strokeStyle="#eaffc9";ctx.lineWidth=1.4;ctx.beginPath();ctx.moveTo(-size*.35,size*.45);ctx.lineTo(size*.35,-size*.45);ctx.stroke();
    }else{
      ctx.beginPath();ctx.moveTo(0,-size);ctx.lineTo(size*.7,0);ctx.lineTo(0,size);ctx.lineTo(-size*.7,0);ctx.closePath();ctx.fill();ctx.shadowBlur=0;ctx.fillStyle="rgba(255,255,255,.75)";ctx.beginPath();ctx.moveTo(0,-size*.55);ctx.lineTo(size*.25,0);ctx.lineTo(0,size*.35);ctx.lineTo(-size*.25,0);ctx.closePath();ctx.fill();
    }
    ctx.restore();
  }
  function actor(x,y,r,time,enemy){
    const b=game.blueprint,t=b.theme,c=enemy?t.hazard:t.glow;
    ctx.save();ctx.translate(x,y);ctx.shadowColor=c;ctx.shadowBlur=enemy?14:18;
    if(enemy){
      if(b.themeKey==="haunt"){
        ctx.fillStyle=c;ctx.beginPath();ctx.moveTo(0,-r);ctx.bezierCurveTo(r*1.2,-r*.8,r*1.1,r*.3,r*.7,r);ctx.lineTo(r*.25,r*.62);ctx.lineTo(-r*.2,r);ctx.lineTo(-r*.6,r*.62);ctx.bezierCurveTo(-r*1.1,r*.1,-r*1.1,-r*.8,0,-r);ctx.fill();
        ctx.shadowBlur=0;ctx.fillStyle="#26172f";ctx.beginPath();ctx.arc(-r*.3,-r*.1,2,0,TAU);ctx.arc(r*.3,-r*.1,2,0,TAU);ctx.fill();
      }else if(b.themeKey==="ocean"){
        ctx.fillStyle=c;ctx.beginPath();ctx.ellipse(0,-r*.18,r*.78,r*.72,0,Math.PI,TAU);ctx.lineTo(r*.78,r*.25);ctx.quadraticCurveTo(0,r*1.12,-r*.78,r*.25);ctx.closePath();ctx.fill();
        ctx.strokeStyle=c;ctx.lineWidth=2;for(let i=-1;i<=1;i++){ctx.beginPath();ctx.moveTo(i*r*.42,r*.25);ctx.quadraticCurveTo(i*r*.6,r*.7,i*r*.38,r*1.1);ctx.stroke();}
        ctx.fillStyle="#10283a";ctx.beginPath();ctx.arc(-r*.27,-r*.13,2,0,TAU);ctx.arc(r*.27,-r*.13,2,0,TAU);ctx.fill();
      }else if(b.themeKey==="forest"){
        ctx.fillStyle=c;ctx.beginPath();ctx.ellipse(-r*.55,-r*.1,r*.58,r*.35,-.5,0,TAU);ctx.ellipse(r*.55,-r*.1,r*.58,r*.35,.5,0,TAU);ctx.fill();
        ctx.fillStyle="#23372c";ctx.beginPath();ctx.ellipse(0,0,r*.38,r*.75,0,0,TAU);ctx.fill();ctx.fillStyle=t.accent;ctx.beginPath();ctx.arc(-r*.13,-r*.1,1.8,0,TAU);ctx.arc(r*.13,-r*.1,1.8,0,TAU);ctx.fill();
      }else{
        ctx.rotate(time*1.25);ctx.fillStyle=c;ctx.beginPath();
        for(let i=0;i<8;i++){const a=i*TAU/8,rad=i%2?r*.72:r;const px=Math.cos(a)*rad,py=Math.sin(a)*rad;i?ctx.lineTo(px,py):ctx.moveTo(px,py);}
        ctx.closePath();ctx.fill();ctx.rotate(-time*1.25);ctx.shadowBlur=0;ctx.fillStyle="#152238";ctx.beginPath();ctx.roundRect(-r*.48,-r*.18,r*.96,r*.36,3);ctx.fill();ctx.fillStyle=t.accent;ctx.fillRect(-r*.2,-1,r*.4,2);
      }
    }else{
      ctx.fillStyle="rgba(0,0,0,.32)";ctx.beginPath();ctx.ellipse(0,r*.88,r*.85,r*.25,0,0,TAU);ctx.fill();
      ctx.shadowBlur=8;ctx.fillStyle="#243b54";ctx.beginPath();ctx.roundRect(-r*.58,-r*.15,r*1.16,r*1.05,5);ctx.fill();
      ctx.fillStyle=t.accent;ctx.fillRect(-r*.8,r*.35,r*.42,r*.55);ctx.fillRect(r*.38,r*.35,r*.42,r*.55);
      ctx.fillStyle="#dceeff";ctx.beginPath();ctx.arc(0,-r*.55,r*.54,0,TAU);ctx.fill();
      ctx.fillStyle=t.glow;ctx.beginPath();ctx.ellipse(0,-r*.53,r*.39,r*.22,0,0,TAU);ctx.fill();
      ctx.fillStyle="#20354d";ctx.fillRect(-r*.9,-r*.1,r*.28,r*.66);ctx.fillRect(r*.62,-r*.1,r*.28,r*.66);
      ctx.fillStyle="#fff";ctx.fillRect(-r*.12,-r*.62,r*.09,r*.09);
    }
    ctx.restore();
  }
  function portal(x,y,time,open){
    ctx.save();ctx.translate(x,y);ctx.rotate(time*.5);ctx.strokeStyle=open?game.blueprint.theme.accent:"rgba(180,195,220,.35)";
    ctx.lineWidth=5;ctx.shadowColor=game.blueprint.theme.accent;ctx.shadowBlur=open?24:5;ctx.beginPath();ctx.ellipse(0,0,17,25,0,0,TAU);ctx.stroke();
    ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(0,0,9,18,0,0,TAU);ctx.stroke();ctx.restore();
  }
  function background(theme,time){
    const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,theme.sky);g.addColorStop(1,"#080d18");ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
    const key=game?.blueprint?.themeKey||"cyber";
    ctx.save();ctx.globalAlpha=.2;ctx.fillStyle=theme.wall;ctx.strokeStyle=theme.glow;ctx.lineWidth=2;
    if(key==="forest"){
      for(let i=0;i<8;i++){const x=i*145-24,h=110+(i%3)*42;ctx.fillRect(x+48,H-h*.6,13,h*.6);ctx.beginPath();ctx.arc(x+54,H-h*.6,h*.42,0,TAU);ctx.fill();}
      ctx.globalAlpha=.08;ctx.fillStyle=theme.glow;for(let i=0;i<7;i++){ctx.beginPath();ctx.arc((i*163+40)%W,130+(i%3)*66,28+i%2*16,0,TAU);ctx.fill();}
    }else if(key==="ocean"){
      ctx.globalAlpha=.12;ctx.fillStyle=theme.glow;
      for(let i=0;i<28;i++){const x=(i*83+time*5)%W,y=90+(i*71)%380;ctx.beginPath();ctx.arc(x,y,2+(i%4),0,TAU);ctx.fill();}
      ctx.globalAlpha=.18;ctx.strokeStyle=theme.glow;
      for(let i=0;i<7;i++){const x=i*158+24;ctx.beginPath();ctx.moveTo(x,H);ctx.bezierCurveTo(x-22,H-70,x+26,H-110,x+4,H-160);ctx.stroke();ctx.beginPath();ctx.moveTo(x+4,H-80);ctx.lineTo(x-22,H-112);ctx.moveTo(x+2,H-110);ctx.lineTo(x+28,H-146);ctx.stroke();}
    }else if(key==="desert"){
      ctx.globalAlpha=.18;ctx.fillStyle=theme.accent;ctx.beginPath();ctx.arc(760,142,55,0,TAU);ctx.fill();
      ctx.globalAlpha=.22;ctx.fillStyle=theme.wall;
      for(let i=0;i<3;i++){ctx.beginPath();ctx.moveTo(0,370+i*58);ctx.quadraticCurveTo(220,270+i*62,460,370+i*58);ctx.quadraticCurveTo(720,470+i*42,960,340+i*58);ctx.lineTo(960,540);ctx.lineTo(0,540);ctx.fill();}
    }else if(key==="ice"){
      ctx.globalAlpha=.2;ctx.fillStyle=theme.wall;
      for(let i=0;i<7;i++){const x=i*165-30,h=100+(i%3)*72;ctx.beginPath();ctx.moveTo(x,H);ctx.lineTo(x+62,H-h);ctx.lineTo(x+118,H);ctx.closePath();ctx.fill();}
      ctx.globalAlpha=.26;ctx.strokeStyle=theme.accent;ctx.lineWidth=3;
      for(let i=0;i<8;i++){const x=i*132+22;ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x+Math.sin(time+i)*12,65+(i%3)*28);ctx.stroke();}
    }else if(key==="ember"){
      ctx.globalAlpha=.22;ctx.fillStyle=theme.wall;
      for(let i=0;i<5;i++){const x=i*230-80,h=120+(i%2)*95;ctx.beginPath();ctx.moveTo(x,H);ctx.lineTo(x+95,H-h);ctx.lineTo(x+190,H);ctx.closePath();ctx.fill();}
      ctx.globalAlpha=.32;ctx.strokeStyle=theme.glow;ctx.lineWidth=3;
      for(let i=0;i<5;i++){ctx.beginPath();ctx.moveTo(i*210+20,H);ctx.bezierCurveTo(i*210+80,H-35,i*210+80,H-70,i*210+160,H-92);ctx.stroke();}
    }else if(key==="cosmic"){
      ctx.globalAlpha=.17;ctx.fillStyle=theme.glow;ctx.beginPath();ctx.arc(760,170,95,0,TAU);ctx.fill();
      ctx.globalAlpha=.28;ctx.strokeStyle=theme.accent;ctx.lineWidth=4;ctx.beginPath();ctx.ellipse(760,170,145,36,-.32,0,TAU);ctx.stroke();
      ctx.globalAlpha=.2;ctx.fillStyle=theme.accent;for(let i=0;i<12;i++){ctx.beginPath();ctx.arc((i*137+31)%W,(i*89+41)%H,2+(i%3),0,TAU);ctx.fill();}
    }else if(key==="haunt"){
      ctx.globalAlpha=.18;ctx.fillStyle=theme.wall;
      for(let i=0;i<6;i++){const x=i*180+12;ctx.fillRect(x,H-180,52,180);ctx.beginPath();ctx.moveTo(x-16,H-180);ctx.lineTo(x+26,H-255);ctx.lineTo(x+68,H-180);ctx.closePath();ctx.fill();}
      ctx.globalAlpha=.22;ctx.strokeStyle=theme.glow;ctx.lineWidth=2;
      for(let i=0;i<5;i++){const x=i*220+80;ctx.beginPath();ctx.arc(x,230,42,Math.PI,TAU);ctx.stroke();ctx.fillRect(x-42,230,84,110);}
    }else if(key==="royal"){
      ctx.globalAlpha=.19;ctx.fillStyle=theme.wall;
      for(let i=0;i<4;i++){const x=i*245+10;ctx.fillRect(x,H-142,155,142);ctx.fillRect(x+28,H-205,38,63);ctx.fillRect(x+96,H-185,34,43);ctx.beginPath();ctx.moveTo(x+16,H-205);ctx.lineTo(x+47,H-260);ctx.lineTo(x+78,H-205);ctx.fill();ctx.beginPath();ctx.moveTo(x+87,H-185);ctx.lineTo(x+113,H-230);ctx.lineTo(x+139,H-185);ctx.fill();}
    }else{
      ctx.globalAlpha=.16;ctx.strokeStyle=theme.glow;ctx.lineWidth=1;
      for(let y=80;y<H;y+=42){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
      for(let x=32;x<W;x+=52){ctx.beginPath();ctx.moveTo(x,65);ctx.lineTo(x,H);ctx.stroke();}
    }
    ctx.restore();
    ctx.save();ctx.globalAlpha=.3;ctx.fillStyle=theme.glow;
    for(let i=0;i<54;i++){const x=(i*173+Math.sin(time*.14+i)*22)%W,y=(i*97)%H;ctx.beginPath();ctx.arc(x,y,(i%3)+.7,0,TAU);ctx.fill();}
    ctx.restore();
  }
  function drawFloorDetail(x,y,cell,key,seed){
    const code=(seed^Math.imul(x,73856093)^Math.imul(y,19349663))>>>0;
    if(code%17!==0)return;
    ctx.save();ctx.translate(x+cell/2,y+cell/2);ctx.globalAlpha=.28;ctx.lineWidth=1.4;
    if(key==="forest"){
      ctx.fillStyle=game.blueprint.theme.glow;
      for(let i=0;i<3;i++){ctx.beginPath();ctx.ellipse((i-1)*5,Math.abs(i-1)*2,4,2.5,(i-1)*.65,0,TAU);ctx.fill();}
      ctx.strokeStyle=game.blueprint.theme.accent;ctx.beginPath();ctx.moveTo(-5,4);ctx.lineTo(5,-4);ctx.stroke();
    }else if(key==="ocean"){
      ctx.strokeStyle=game.blueprint.theme.glow;
      for(let i=0;i<3;i++){ctx.beginPath();ctx.arc((i-1)*4,(i%2)*3,2+i*.5,0,TAU);ctx.stroke();}
    }else if(key==="desert"){
      ctx.fillStyle=game.blueprint.theme.accent;ctx.beginPath();ctx.moveTo(-7,4);ctx.lineTo(-3,-3);ctx.lineTo(2,-1);ctx.lineTo(7,4);ctx.closePath();ctx.fill();
    }else if(key==="ice"){
      ctx.fillStyle=game.blueprint.theme.accent;ctx.beginPath();ctx.moveTo(0,-7);ctx.lineTo(4,1);ctx.lineTo(1,6);ctx.lineTo(-4,1);ctx.closePath();ctx.fill();
    }else if(key==="ember"){
      ctx.strokeStyle=game.blueprint.theme.glow;ctx.beginPath();ctx.moveTo(-7,-2);ctx.lineTo(-2,1);ctx.lineTo(1,-4);ctx.lineTo(7,3);ctx.stroke();
    }else if(key==="cosmic"){
      ctx.fillStyle=game.blueprint.theme.accent;ctx.beginPath();ctx.moveTo(0,-6);ctx.lineTo(2,-1);ctx.lineTo(7,0);ctx.lineTo(2,2);ctx.lineTo(0,7);ctx.lineTo(-2,2);ctx.lineTo(-7,0);ctx.lineTo(-2,-1);ctx.closePath();ctx.fill();
    }else if(key==="haunt"){
      ctx.fillStyle=game.blueprint.theme.glow;ctx.fillRect(-3,-5,6,10);ctx.fillStyle="#fff1c8";ctx.beginPath();ctx.arc(0,-6,2,0,TAU);ctx.fill();
    }else if(key==="royal"){
      ctx.strokeStyle=game.blueprint.theme.accent;ctx.beginPath();ctx.moveTo(-6,-4);ctx.lineTo(0,-1);ctx.lineTo(6,-4);ctx.lineTo(4,5);ctx.lineTo(-4,5);ctx.closePath();ctx.stroke();
    }else{
      ctx.strokeStyle=game.blueprint.theme.glow;ctx.strokeRect(-5,-5,10,10);ctx.fillRect(-1,-1,2,2);
    }
    ctx.restore();
  }
  function drawPlatformBackdrop(worldWidth,theme,key,time){
    ctx.save();ctx.globalAlpha=.19;ctx.fillStyle=theme.wall;ctx.strokeStyle=theme.glow;ctx.lineWidth=3;
    for(let x=0,index=0;x<worldWidth+420;x+=420,index++){
      const base=320+(index%3)*20;
      if(key==="forest"){
        for(let i=0;i<3;i++){const tx=x+i*86+30,h=100+(i%2)*56;ctx.fillRect(tx,base-h*.58,12,h*.58);ctx.beginPath();ctx.arc(tx+6,base-h*.58,h*.38,0,TAU);ctx.fill();}
      }else if(key==="ocean"){
        for(let i=0;i<3;i++){const tx=x+i*105+20;ctx.beginPath();ctx.moveTo(tx,base);ctx.bezierCurveTo(tx-22,base-70,tx+24,base-100,tx+5,base-155);ctx.stroke();}
        ctx.globalAlpha=.1;for(let i=0;i<4;i++){ctx.beginPath();ctx.arc(x+35+i*80,90+i%2*48,8+i%3*4,0,TAU);ctx.fill();}ctx.globalAlpha=.19;
      }else if(key==="desert"||key==="royal"){
        ctx.beginPath();ctx.moveTo(x,base);ctx.lineTo(x+90,base-145-(index%2)*40);ctx.lineTo(x+180,base);ctx.closePath();ctx.fill();
        if(key==="royal"){ctx.fillRect(x+215,base-110,78,110);ctx.fillRect(x+230,base-150,18,40);ctx.fillRect(x+258,base-135,18,25);}
      }else if(key==="ice"||key==="ember"){
        ctx.beginPath();ctx.moveTo(x,base);ctx.lineTo(x+80,base-100-(index%2)*45);ctx.lineTo(x+150,base);ctx.closePath();ctx.fill();
        if(key==="ember"){ctx.strokeStyle=theme.glow;ctx.beginPath();ctx.moveTo(x+75,base-95);ctx.lineTo(x+82,base-58);ctx.lineTo(x+90,base-25);ctx.stroke();}
      }else if(key==="cosmic"){
        ctx.beginPath();ctx.arc(x+150,115+(index%2)*60,45+(index%3)*12,0,TAU);ctx.fill();
        ctx.beginPath();ctx.ellipse(x+150,115+(index%2)*60,72,17,-.25,0,TAU);ctx.stroke();
      }else if(key==="haunt"){
        ctx.fillRect(x+40,base-150,45,150);ctx.beginPath();ctx.moveTo(x+24,base-150);ctx.lineTo(x+62,base-218);ctx.lineTo(x+101,base-150);ctx.closePath();ctx.fill();
        ctx.fillRect(x+130,base-100,28,100);ctx.beginPath();ctx.arc(x+144,base-100,14,Math.PI,TAU);ctx.fill();
      }else{
        ctx.beginPath();ctx.arc(x+150,base-80,55,Math.PI,TAU);ctx.fill();
      }
    }
    ctx.restore();
  }
  function drawWorld(time){
    const b=game.blueprint,w=b.world,t=b.theme,p=game.player;let camX=0,camY=0;
    if(b.mode==="explorer"){camX=clamp(p.x-W/2,0,w.map[0].length*32-W);camY=clamp(p.y-H/2,0,w.map.length*32-H);}
    if(b.mode==="arena"){camX=clamp(p.x-W/2,0,w.width-W);camY=clamp(p.y-H/2,0,w.height-H);}
    if(b.mode==="platformer")camX=clamp(p.x-W*.35,0,w.width-W);
    game.camera={x:camX,y:camY};ctx.save();ctx.translate(-camX,-camY);
    if(b.mode==="explorer"){
      const cell=32;
      for(let y=0;y<w.map.length;y++)for(let x=0;x<w.map[y].length;x++){
        const px=x*cell,py=y*cell;
        if(w.map[y][x]===0){
          const wall=ctx.createLinearGradient(px,py,px+cell,py+cell);wall.addColorStop(0,t.wall);wall.addColorStop(1,"#080d18");ctx.fillStyle=wall;ctx.fillRect(px,py,cell,cell);
          ctx.strokeStyle="rgba(255,255,255,.09)";ctx.strokeRect(px+2,py+2,cell-4,cell-4);ctx.fillStyle="rgba(255,255,255,.07)";ctx.fillRect(px+4,py+4,cell-8,3);
        }else{
          const floor=ctx.createLinearGradient(px,py,px+cell,py+cell);floor.addColorStop(0,t.floor);floor.addColorStop(1,"#09121a");ctx.fillStyle=floor;ctx.fillRect(px,py,cell,cell);
          ctx.strokeStyle="rgba(255,255,255,.045)";ctx.strokeRect(px+.5,py+.5,cell-1,cell-1);
          drawFloorDetail(px,py,cell,b.themeKey,b.seed);
        }
      }
      portal(w.exit.x*cell+16,w.exit.y*cell+16,time,game.collected>=w.relics.length);
      for(const r of game.relics)if(r.active)crystal(r.x,r.y,9,t.accent,time+r.phase);
    }else if(b.mode==="arena"){
      ctx.fillStyle=t.floor;ctx.fillRect(0,0,w.width,w.height);ctx.strokeStyle="rgba(255,255,255,.06)";
      for(let x=0;x<w.width;x+=64){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,w.height);ctx.stroke();}
      for(let y=0;y<w.height;y+=64){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w.width,y);ctx.stroke();}
      for(const o of w.obstacles){
        const prop=ctx.createLinearGradient(o.x,o.y,o.x+o.w,o.y+o.h);prop.addColorStop(0,t.wall);prop.addColorStop(1,"#080d18");
        if(b.themeKey==="forest"){
          rounded(o.x+o.w*.2,o.y+o.h*.25,o.w*.6,o.h*.72,8,"#302b23","rgba(220,240,190,.25)");
          ctx.fillStyle=t.glow;ctx.globalAlpha=.52;
          for(const part of [[.25,.25,.31],[.5,.1,.36],[.75,.27,.29]]){ctx.beginPath();ctx.arc(o.x+o.w*part[0],o.y+o.h*part[1],Math.min(o.w,o.h)*part[2],0,TAU);ctx.fill();}
          ctx.globalAlpha=1;
        }else if(b.themeKey==="ocean"){
          ctx.fillStyle=prop;rounded(o.x+o.w*.22,o.y+o.h*.22,o.w*.56,o.h*.78,9,prop,"rgba(180,255,255,.25)");
          ctx.strokeStyle=t.glow;ctx.lineWidth=4;
          for(let i=0;i<3;i++){const xx=o.x+o.w*(.35+i*.15);ctx.beginPath();ctx.moveTo(xx,o.y+o.h*.8);ctx.quadraticCurveTo(xx-9,o.y+o.h*.4,xx+4,o.y+o.h*.16);ctx.stroke();}
        }else if(b.themeKey==="desert"||b.themeKey==="ice"||b.themeKey==="ember"){
          ctx.fillStyle=prop;ctx.beginPath();ctx.moveTo(o.x,o.y+o.h);ctx.lineTo(o.x+o.w*.18,o.y+o.h*.3);ctx.lineTo(o.x+o.w*.48,o.y);ctx.lineTo(o.x+o.w*.78,o.y+o.h*.25);ctx.lineTo(o.x+o.w,o.y+o.h);ctx.closePath();ctx.fill();
          ctx.strokeStyle=b.themeKey==="ember"?t.glow:"rgba(255,255,255,.3)";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(o.x+o.w*.5,o.y+o.h*.22);ctx.lineTo(o.x+o.w*.43,o.y+o.h*.58);ctx.lineTo(o.x+o.w*.57,o.y+o.h*.8);ctx.stroke();
        }else if(b.themeKey==="haunt"||b.themeKey==="royal"){
          rounded(o.x+o.w*.17,o.y+o.h*.1,o.w*.66,o.h*.9,5,prop,"rgba(255,255,255,.24)");
          ctx.fillStyle="#10101a";ctx.fillRect(o.x+o.w*.37,o.y+o.h*.48,o.w*.26,o.h*.52);
          ctx.strokeStyle=t.accent;ctx.strokeRect(o.x+o.w*.37,o.y+o.h*.48,o.w*.26,o.h*.52);
        }else{
          rounded(o.x,o.y,o.w,o.h,12,prop,"rgba(255,255,255,.2)");
          ctx.fillStyle=t.glow;ctx.globalAlpha=.42;ctx.fillRect(o.x+o.w*.14,o.y+o.h*.16,o.w*.72,4);ctx.globalAlpha=1;
          ctx.strokeStyle=t.accent;ctx.strokeRect(o.x+o.w*.22,o.y+o.h*.3,o.w*.56,o.h*.42);
        }
      }
      portal(w.exit.x,w.exit.y,time,game.collected>=w.relics.length);
      for(const r of game.relics)if(r.active)crystal(r.x,r.y,10,t.accent,time+r.phase);
    }else{
      ctx.fillStyle=t.floor;ctx.fillRect(0,0,w.width,H);
      drawPlatformBackdrop(w.width,t,b.themeKey,time);
      ctx.fillStyle="rgba(255,255,255,.06)";
      for(let i=0;i<9;i++){const x=i*420+80;ctx.beginPath();ctx.arc(x,170+(i%3)*55,70+(i%2)*25,Math.PI,TAU);ctx.fill();}
      for(const q of w.platforms){
        const slab=ctx.createLinearGradient(q.x,q.y,q.x,q.y+q.h);slab.addColorStop(0,t.glow);slab.addColorStop(.18,t.wall);slab.addColorStop(1,"#090f1a");
        rounded(q.x,q.y,q.w,q.h,8,slab,"rgba(255,255,255,.24)");ctx.fillStyle=t.accent;ctx.globalAlpha=.8;ctx.fillRect(q.x+9,q.y+2,q.w-18,3);ctx.globalAlpha=1;
      }
      portal(w.exit.x,w.exit.y,time,game.collected>=w.relics.length);
      for(const r of game.relics)if(r.active)crystal(r.x,r.y,10,t.accent,time+r.x);
    }
    for(const e of game.enemies)actor(e.x,e.y,e.r,time,true);
    if(b.mode==="platformer")actor(p.x+p.w/2,p.y+p.h/2,14,time,false);else actor(p.x,p.y,p.r,time,false);
    ctx.restore();
    if(game.particles.length){ctx.save();for(const q of game.particles){ctx.globalAlpha=clamp(q.life*2,0,1);ctx.fillStyle=t.accent;ctx.beginPath();ctx.arc(q.x-camX,q.y-camY,3,0,TAU);ctx.fill();}ctx.restore();}
    if(game.message){rounded(250,18,460,38,12,"rgba(4,10,18,.82)");ctx.fillStyle="#fff";ctx.font="600 15px system-ui";ctx.textAlign="center";ctx.fillText(game.message,480,43);}
    if(game.hitFlash>0){ctx.fillStyle="rgba(255,70,100,"+(game.hitFlash*.55)+")";ctx.fillRect(0,0,W,H);}
    if(game.state!=="playing"||game.paused){
      ctx.fillStyle="rgba(4,8,16,.76)";ctx.fillRect(0,0,W,H);ctx.textAlign="center";
      if(game.paused){ctx.fillStyle="#fff";ctx.font="800 42px system-ui";ctx.fillText("PAUSED",480,270);}
      else{ctx.fillStyle=game.state==="won"?t.accent:"#fff";ctx.font="800 46px system-ui";ctx.fillText(game.state==="won"?"WORLD CLEARED":"RUN COMPLETE",480,220);
        ctx.fillStyle="#d7e6f2";ctx.font="18px system-ui";ctx.fillText(game.message,480,264);ctx.font="14px system-ui";ctx.fillStyle="#9eb2c7";ctx.fillText("Forge another world to keep exploring.",480,310);
        status(game.state==="won"?"WORLD CLEARED · READY FOR YOUR NEXT CREATION":"RUN OVER · TRY A NEW WORLD");}
    }
  }
  function render(time){
    ctx.clearRect(0,0,W,H);
    if(!game){background({sky:"#081322",glow:"#5ddcff"},time);return;}
    background(game.blueprint.theme,time);drawWorld(time);
  }
  function frame(now){
    if(!last)last=now;const dt=Math.min(.04,(now-last)/1000||0);last=now;update(dt);render(now/1000);requestAnimationFrame(frame);
  }
  function resize(){
    const dpr=Math.min(2,window.devicePixelRatio||1);
    canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);render(0);
  }
  function setMode(value){
    mode=value;document.querySelectorAll("[data-game-mode]").forEach(b=>b.classList.toggle("selected",b.dataset.gameMode===value));refreshPromptUnderstanding();
  }
  function pause(){if(game&&game.state==="playing"){game.paused=!game.paused;status(game.paused?"GAME PAUSED":"BACK IN THE WORLD");}}
  document.querySelectorAll("[data-game-mode]").forEach(b=>b.addEventListener("click",()=>setMode(b.dataset.gameMode)));
  $("forge-button").addEventListener("click",()=>forge(false));$("new-seed-button").addEventListener("click",()=>forge(false));$("restart-button").addEventListener("click",()=>forge(true));$("pause-button").addEventListener("click",pause);
  $("save-world-button").addEventListener("click",saveCurrentWorld);
  $("export-game-spec-button").addEventListener("click",exportGameSpec);
  $("export-build-plan-button").addEventListener("click",exportBuildPlan);
  $("share-world-button").addEventListener("click",shareCurrentWorld);
  $("load-world-button").addEventListener("click",loadSavedWorld);
  $("assistant-link").addEventListener("click",()=>{location.href="./assistant.html";});
  window.addEventListener("keydown",e=>{
    if(isTextInputTarget(e.target))return;
    if(["ArrowUp","ArrowDown","ArrowLeft","ArrowRight","Space"].includes(e.code))e.preventDefault();
    if(e.code==="Escape"||e.code==="KeyP"){pause();return;}if(e.code==="Space")jumpQueued=true;keys.add(e.code);
  },{passive:false});
  window.addEventListener("keyup",e=>keys.delete(e.code));window.addEventListener("blur",()=>{keys.clear();touch.clear();});
  document.querySelectorAll("[data-touch]").forEach(b=>{
    const key=b.dataset.touch;
    const down=e=>{e.preventDefault();try{b.setPointerCapture(e.pointerId);}catch{}touch.add(key);if(key==="jump")jumpQueued=true;};
    const up=e=>{e.preventDefault();touch.delete(key);};
    b.addEventListener("pointerdown",down);b.addEventListener("pointerup",up);b.addEventListener("pointercancel",up);b.addEventListener("lostpointercapture",up);
  });
  $("game-prompt").addEventListener("input",refreshPromptUnderstanding);
  setMode("auto");refreshSavedWorlds();resize();window.addEventListener("resize",resize);
  document.addEventListener("visibilitychange",()=>{
    last=0;keys.clear();touch.clear();
    if(document.hidden&&game&&game.state==="playing"){game.paused=true;status("GAME PAUSED · TAB HIDDEN");}
  });
  const shared=new URLSearchParams(location.search),sharedPrompt=shared.get("prompt"),sharedMode=shared.get("mode"),sharedSerial=Number(shared.get("serial"));
  if(sharedPrompt&&sharedPrompt.length<=500&&validModes.has(sharedMode)&&Number.isSafeInteger(sharedSerial)&&sharedSerial>0){
    $("game-prompt").value=sharedPrompt;setMode(sharedMode);
    forge(false,{prompt:sharedPrompt,requestedMode:sharedMode,serial:sharedSerial});
  }else status("READY · DESCRIBE A GAME AND FORGE IT");
  render(0);requestAnimationFrame(frame);
}
