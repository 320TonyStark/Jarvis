import { WORLD, createGame, stepGame, isBeaconOpen } from "./game-engine.js";

const canvas = document.querySelector("#game");
const ctx = canvas.getContext("2d");
const overlay = document.querySelector("#overlay");
const title = document.querySelector("#overlay-title");
const message = document.querySelector("#overlay-text");
const action = document.querySelector("#start");
const pauseButton = document.querySelector("#pause");
const status = document.querySelector("#status");
const progress = document.querySelector("#progress");
const timer = document.querySelector("#timer");
canvas.width = WORLD.width; canvas.height = WORLD.height;

let game = createGame();
let screen = "title";
let previousTime = 0;
const held = new Set();
const stars = Array.from({length:85},(_,i)=>({x:(i*137.3)%WORLD.width,y:(i*73.7)%WORLD.height,r:.7+(i%3)*.45,a:.2+(i%4)*.12}));
function showOverlay(h,p,label,fn){title.textContent=h;message.textContent=p;action.textContent=label;action.onclick=fn;overlay.hidden=false;}
function startGame(){game=createGame();screen="playing";pauseButton.textContent="Pause";overlay.hidden=true;previousTime=performance.now();status.textContent="Collect six sky sparks and reach the beacon.";}
function togglePause(){if(screen==="playing"){screen="paused";pauseButton.textContent="Resume";showOverlay("Take a breather","The platforms will wait for you.","Resume",togglePause);}else if(screen==="paused"){screen="playing";pauseButton.textContent="Pause";overlay.hidden=true;previousTime=performance.now();}}
function input(){return{
 left:held.has("ArrowLeft")||held.has("a")||held.has("A"),
 right:held.has("ArrowRight")||held.has("d")||held.has("D"),
 jump:held.has(" ")||held.has("ArrowUp")||held.has("w")||held.has("W")
};}
function rounded(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function background(time){
 const g=ctx.createLinearGradient(0,0,0,WORLD.height);g.addColorStop(0,"#101a37");g.addColorStop(.7,"#243e62");g.addColorStop(1,"#3e6074");ctx.fillStyle=g;ctx.fillRect(0,0,WORLD.width,WORLD.height);
 for(const s of stars){ctx.globalAlpha=s.a+Math.sin(time*.001+s.x)*.06;ctx.fillStyle="#e5f5ff";ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,Math.PI*2);ctx.fill();}ctx.globalAlpha=1;
}
function drawPlatform(p){
 ctx.save();ctx.shadowColor="#0008";ctx.shadowBlur=14;ctx.shadowOffsetY=7;
 const g=ctx.createLinearGradient(p.x,p.y,p.x,p.y+p.h);g.addColorStop(0,p.moving?"#9ce3d2":"#6b9cb4");g.addColorStop(1,"#294c70");
 rounded(p.x,p.y,p.w,p.h,8);ctx.fillStyle=g;ctx.fill();ctx.shadowBlur=0;
 ctx.fillStyle="rgba(219,255,239,.55)";rounded(p.x+9,p.y+3,p.w-18,3,2);ctx.fill();ctx.restore();
}
function drawToken(t,time){
 if(!t.active)return;const pulse=1+Math.sin(time*.004+t.phase)*.12;ctx.save();ctx.translate(t.x,t.y);ctx.rotate(time*.0007+t.phase);ctx.scale(pulse,pulse);
 ctx.shadowColor="#ffe9a0";ctx.shadowBlur=20;ctx.fillStyle="#fff0ad";ctx.beginPath();ctx.moveTo(0,-13);ctx.lineTo(9,0);ctx.lineTo(0,13);ctx.lineTo(-9,0);ctx.closePath();ctx.fill();ctx.restore();
}
function drawBeacon(time){
 const open=isBeaconOpen(game);ctx.save();ctx.translate(game.beacon.x+18,game.beacon.y+25);ctx.rotate(time*.0002);ctx.strokeStyle=open?"#a9ffe0":"#879bb9";ctx.lineWidth=7;ctx.shadowColor=open?"#76f4ce":"#91a3c0";ctx.shadowBlur=open?25:8;ctx.beginPath();ctx.arc(0,0,24,0,Math.PI*2);ctx.stroke();ctx.restore();
}
function drawPlayer(){
 const p=game.player;ctx.save();ctx.shadowColor="#8be7ff";ctx.shadowBlur=17;
 const g=ctx.createLinearGradient(p.x,p.y,p.x+p.w,p.y+p.h);g.addColorStop(0,"#f2ffff");g.addColorStop(.5,"#83d8f0");g.addColorStop(1,"#367eb5");
 rounded(p.x,p.y,p.w,p.h,9);ctx.fillStyle=g;ctx.fill();ctx.shadowBlur=0;
 ctx.fillStyle="#153452";ctx.fillRect(p.x+7,p.y+11,3,4);ctx.fillRect(p.x+17,p.y+11,3,4);ctx.restore();
}
function fmt(s){return String(Math.floor(s/60)).padStart(2,"0")+":"+String(Math.floor(s%60)).padStart(2,"0");}
function draw(time){
 background(time);game.platforms.forEach(drawPlatform);game.tokens.forEach(t=>drawToken(t,time));drawBeacon(time);drawPlayer();
 progress.textContent=game.collected+" / 6 sparks";timer.textContent=fmt(game.elapsed);
 status.textContent=isBeaconOpen(game)?"The beacon is bright. Reach it to finish the course.":"Collect six sky sparks to open the beacon.";
 if(game.mode==="won"&&screen!=="won"){screen="won";showOverlay("A new horizon","You reached the beacon and completed Driftline.","Play again",startGame);}
}
function frame(time){const dt=previousTime?(time-previousTime)/1000:0;previousTime=time;if(screen==="playing")stepGame(game,input(),dt);draw(time);requestAnimationFrame(frame);}
document.addEventListener("keydown",e=>{if(["ArrowLeft","ArrowRight","ArrowUp"," "].includes(e.key))e.preventDefault();held.add(e.key);if(e.key==="Enter"&&(screen==="title"||screen==="won"))startGame();if((e.key==="Escape"||e.key.toLowerCase()==="p")&&(screen==="playing"||screen==="paused"))togglePause();if(e.key.toLowerCase()==="r")startGame();});
document.addEventListener("keyup",e=>held.delete(e.key));window.addEventListener("blur",()=>held.clear());
document.querySelector("#pause").addEventListener("click",togglePause);document.querySelector("#restart").addEventListener("click",startGame);
for(const button of document.querySelectorAll("[data-direction]")){const key={left:"ArrowLeft",right:"ArrowRight",jump:" "}[button.dataset.direction];const down=e=>{e.preventDefault();held.add(key);};const up=e=>{e.preventDefault();held.delete(key);};button.addEventListener("pointerdown",down);button.addEventListener("pointerup",up);button.addEventListener("pointerleave",up);button.addEventListener("pointercancel",up);}
window.__DRIFTLINE__={getState:()=>game,getScreen:()=>screen};
showOverlay("Driftline","Leap between floating platforms, collect six sky sparks, and reach the beacon.","Start the run",startGame);
previousTime=performance.now();requestAnimationFrame(frame);
