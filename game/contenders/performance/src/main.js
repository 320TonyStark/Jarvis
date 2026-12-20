import { WORLD, PLATFORMS, CLOUD_GATES, createGame, stepGame, isFinishOpen, cameraX } from "./game-engine.js";

const canvas=document.querySelector("#game"),ctx=canvas.getContext("2d");
const overlay=document.querySelector("#overlay"),overlayTitle=document.querySelector("#overlay-title"),overlayText=document.querySelector("#overlay-text"),startButton=document.querySelector("#start");
const pauseButton=document.querySelector("#pause"),progress=document.querySelector("#progress"),timer=document.querySelector("#timer"),fpsLabel=document.querySelector("#fps"),status=document.querySelector("#status");
canvas.width=WORLD.width;canvas.height=WORLD.height;
let game=createGame(),screen="title",lastTime=0,accumulator=0,fps=60,fpsFrames=0,fpsElapsed=0,previousCollected=0;
const FIXED_STEP=1/60,MAX_STEPS=5,held=new Set();
const stars=Array.from({length:180},(_,i)=>({x:(i*137.3)%WORLD.width,y:(i*79.1)%WORLD.height,r:.6+(i%4)*.35,alpha:.2+(i%5)*.1,depth:.15+(i%4)*.08}));
class ParticlePool{
 constructor(size){this.items=Array.from({length:size},()=>({x:0,y:0,vx:0,vy:0,life:0,maxLife:0,size:0}));this.cursor=0;}
 burst(x,y,count){for(let i=0;i<count;i++){const p=this.items[this.cursor];this.cursor=(this.cursor+1)%this.items.length;const a=(i/count)*Math.PI*2;p.x=x;p.y=y;p.vx=Math.cos(a)*(35+(i%4)*15);p.vy=Math.sin(a)*(35+(i%4)*15);p.life=.45;p.maxLife=.45;p.size=2+(i%3);}}
 update(dt){for(const p of this.items){if(p.life<=0)continue;p.life=Math.max(0,p.life-dt);p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=45*dt;}}
 draw(camera){for(const p of this.items){if(p.life<=0||p.x<camera-10||p.x>camera+WORLD.width+10)continue;ctx.globalAlpha=p.life/p.maxLife;ctx.fillStyle="#fff0a6";ctx.beginPath();ctx.arc(p.x-camera,p.y,p.size,0,Math.PI*2);ctx.fill();}ctx.globalAlpha=1;}
}
const particles=new ParticlePool(160);
const input={jump:false};
function showOverlay(h,p,label,fn){overlayTitle.textContent=h;overlayText.textContent=p;startButton.textContent=label;startButton.onclick=fn;overlay.hidden=false;}
function startGame(){game=createGame();screen="playing";previousCollected=0;accumulator=0;pauseButton.textContent="Pause";overlay.hidden=true;status.textContent="Collect eight sparks and reach the finish beacon.";lastTime=performance.now();}
function togglePause(){if(screen==="playing"){screen="paused";pauseButton.textContent="Resume";showOverlay("Pause","The skyway is holding your place.","Resume",togglePause);}else if(screen==="paused"){screen="playing";pauseButton.textContent="Pause";overlay.hidden=true;lastTime=performance.now();}}
function readInput(){input.jump=held.has(" ")||held.has("ArrowUp")||held.has("w")||held.has("W");return input;}
function rounded(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function drawBackground(time,camera){
 const g=ctx.createLinearGradient(0,0,0,WORLD.height);g.addColorStop(0,"#101a39");g.addColorStop(.62,"#294b70");g.addColorStop(1,"#7ca4b2");ctx.fillStyle=g;ctx.fillRect(0,0,WORLD.width,WORLD.height);
 for(const s of stars){const x=(s.x-camera*s.depth+WORLD.width*10)%WORLD.width;ctx.globalAlpha=s.alpha+Math.sin(time*.001+s.x)*.04;ctx.fillStyle="#f0fbff";ctx.beginPath();ctx.arc(x,s.y*.72,s.r,0,Math.PI*2);ctx.fill();}ctx.globalAlpha=1;
 ctx.fillStyle="rgba(206,237,244,.07)";for(let i=0;i<7;i++){const x=((i*190-camera*.3+WORLD.width*4)%WORLD.width);ctx.beginPath();ctx.ellipse(x,350+(i%3)*34,90,17,0,0,Math.PI*2);ctx.fill();}
}
function drawPlatform(p,camera){
 const x=p.x-camera;if(x+p.w<-40||x>WORLD.width+40)return;
 ctx.save();ctx.shadowColor="#0007";ctx.shadowBlur=12;ctx.shadowOffsetY=6;
 const g=ctx.createLinearGradient(0,p.y,0,p.y+80);g.addColorStop(0,"#b3d8d1");g.addColorStop(.15,"#5f9aa5");g.addColorStop(1,"#284765");
 rounded(x,p.y,p.w,80,10);ctx.fillStyle=g;ctx.fill();ctx.shadowBlur=0;ctx.fillStyle="rgba(236,255,242,.48)";rounded(x+8,p.y+5,p.w-16,4,2);ctx.fill();ctx.restore();
}
function drawGate(gate,camera,time){
 const x=gate.x-camera;if(x+gate.w<-30||x>WORLD.width+30)return;
 ctx.save();ctx.shadowColor="#a9dff2";ctx.shadowBlur=13;ctx.fillStyle="#739bb1";rounded(x,gate.y,gate.w,gate.h,14);ctx.fill();ctx.shadowBlur=0;ctx.strokeStyle="#d9f4f5";ctx.lineWidth=2;ctx.stroke();ctx.fillStyle="#d9fff4";ctx.globalAlpha=.45+Math.sin(time*.004)*.12;ctx.beginPath();ctx.arc(x+gate.w/2,gate.y+gate.h/2,5,0,Math.PI*2);ctx.fill();ctx.restore();
}
function drawSpark(spark,camera,time){
 if(!spark.active)return;const x=spark.x-camera;if(x<-30||x>WORLD.width+30)return;
 ctx.save();ctx.translate(x,spark.y+Math.sin(time*.003+spark.phase)*4);ctx.rotate(time*.0008+spark.phase);ctx.shadowColor="#ffe7a0";ctx.shadowBlur=20;ctx.fillStyle="#fff0b5";ctx.beginPath();ctx.moveTo(0,-12);ctx.lineTo(8,0);ctx.lineTo(0,12);ctx.lineTo(-8,0);ctx.closePath();ctx.fill();ctx.restore();
}
function drawPlayer(camera){
 const p=game.player;ctx.save();ctx.shadowColor="#b7f4ff";ctx.shadowBlur=16;const g=ctx.createLinearGradient(p.x-camera,p.y,p.x-camera+p.w,p.y+p.h);g.addColorStop(0,"#fff");g.addColorStop(.5,"#9beaff");g.addColorStop(1,"#4c9bc8");rounded(p.x-camera,p.y,p.w,p.h,9);ctx.fillStyle=g;ctx.fill();ctx.shadowBlur=0;ctx.fillStyle="#173957";ctx.fillRect(p.x-camera+7,p.y+11,3,4);ctx.fillRect(p.x-camera+18,p.y+11,3,4);ctx.restore();
}
function drawFinish(camera,time){
 const x=WORLD.length-camera-95,open=isFinishOpen(game);ctx.save();ctx.translate(x,440);ctx.shadowColor=open?"#a5f5d9":"#b7d2e8";ctx.shadowBlur=open?24:8;ctx.strokeStyle=open?"#a5f5d9":"#8ba9c4";ctx.lineWidth=8;ctx.beginPath();ctx.arc(0,0,30+Math.sin(time*.003)*2,Math.PI,Math.PI*2);ctx.stroke();ctx.fillStyle=open?"rgba(165,245,217,.25)":"rgba(139,169,196,.15)";ctx.fillRect(-25,0,50,48);ctx.restore();
}
function formatTime(value){return String(Math.floor(value/60)).padStart(2,"0")+":"+String(Math.floor(value%60)).padStart(2,"0");}
function draw(time){
 const camera=cameraX(game);drawBackground(time,camera);PLATFORMS.forEach(p=>drawPlatform(p,camera));CLOUD_GATES.forEach(g=>drawGate(g,camera,time));game.sparks.forEach(s=>drawSpark(s,camera,time));drawFinish(camera,time);particles.draw(camera);drawPlayer(camera);
 progress.textContent=game.collected+" / 8 sparks";timer.textContent=formatTime(game.elapsed);status.textContent=isFinishOpen(game)?"The finish beacon is ready. Keep moving!":"Keep your rhythm, clear the cloud gates, and collect every spark.";
 if(game.mode==="won"&&screen!=="won"){screen="won";showOverlay("Skyway complete",`You delivered every spark in ${formatTime(game.elapsed)}.`,"Run it again",startGame);}
}
function frame(time){
 if(!lastTime)lastTime=time;let delta=Math.min((time-lastTime)/1000,.1);lastTime=time;
 fpsFrames++;fpsElapsed+=delta;if(fpsElapsed>=.5){fps=fpsFrames/fpsElapsed;fpsFrames=0;fpsElapsed=0;}fpsLabel.textContent=Math.round(fps)+" FPS";
 if(screen==="playing"){
  accumulator=Math.min(accumulator+delta,FIXED_STEP*MAX_STEPS);
  let steps=0;
  while(accumulator>=FIXED_STEP&&steps<MAX_STEPS){
   const before=game.collected;stepGame(game,readInput(),FIXED_STEP);particles.update(FIXED_STEP);
   if(game.collected>before)particles.burst(game.player.x+game.player.w/2,game.player.y+game.player.h/2,14);
   accumulator-=FIXED_STEP;steps++;
  }
 }
 draw(time);requestAnimationFrame(frame);
}
document.addEventListener("keydown",e=>{if(["ArrowLeft","ArrowRight","ArrowUp"," "].includes(e.key))e.preventDefault();held.add(e.key);if(e.key==="Enter"&&(screen==="title"||screen==="won"))startGame();if((e.key==="Escape"||e.key.toLowerCase()==="p")&&(screen==="playing"||screen==="paused"))togglePause();if(e.key.toLowerCase()==="r")startGame();});
document.addEventListener("keyup",e=>held.delete(e.key));window.addEventListener("blur",()=>held.clear());
pauseButton.addEventListener("click",togglePause);document.querySelector("#restart").addEventListener("click",startGame);
const jumpButton=document.querySelector("[data-jump]");jumpButton.addEventListener("pointerdown",e=>{e.preventDefault();held.add(" ");});for(const eventName of ["pointerup","pointerleave","pointercancel"])jumpButton.addEventListener(eventName,e=>{e.preventDefault();held.delete(" ");});
window.__CLOUD_COURIER__={getState:()=>game,getScreen:()=>screen,getFps:()=>fps};
showOverlay("Cloud Courier","A long skyway, eight bright sparks, and one finish beacon. Keep moving and time your jumps.","Start delivery",startGame);
lastTime=performance.now();requestAnimationFrame(frame);
