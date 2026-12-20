import { WORLD, createGame, movePlayer, undoMove, isExitOpen } from "./game-engine.js";

const canvas=document.querySelector("#game"),ctx=canvas.getContext("2d");
const overlay=document.querySelector("#overlay"),title=document.querySelector("#overlay-title"),description=document.querySelector("#overlay-text"),startButton=document.querySelector("#start");
const status=document.querySelector("#status"),progress=document.querySelector("#progress"),movesLabel=document.querySelector("#moves");
let game=createGame(),screen="title";
canvas.width=WORLD.width;canvas.height=WORLD.height;
const directions={ArrowUp:"up",w:"up",W:"up",ArrowDown:"down",s:"down",S:"down",ArrowLeft:"left",a:"left",A:"left",ArrowRight:"right",d:"right",D:"right"};
function showOverlay(h,p,label,fn){title.textContent=h;description.textContent=p;startButton.textContent=label;startButton.onclick=fn;overlay.hidden=false;}
function startGame(){game=createGame();screen="playing";overlay.hidden=true;draw();}
function act(direction){if(screen!=="playing")return;movePlayer(game,direction);draw();}
function undo(){if(screen!=="playing")return;undoMove(game);draw();}
function restart(){game=createGame();screen="playing";overlay.hidden=true;draw();}
function roundRect(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function draw(){
 const tile=WORLD.tile;
 const bg=ctx.createLinearGradient(0,0,WORLD.width,WORLD.height);bg.addColorStop(0,"#132440");bg.addColorStop(1,"#1c3d4b");ctx.fillStyle=bg;ctx.fillRect(0,0,WORLD.width,WORLD.height);
 for(let y=0;y<WORLD.rows;y++)for(let x=0;x<WORLD.columns;x++){
  const px=x*tile,py=y*tile,key=x+","+y;
  ctx.fillStyle=game.walls.has(key)?"#38556b":"rgba(164,208,207,.07)";
  roundRect(px+2,py+2,tile-4,tile-4,9);ctx.fill();
  ctx.strokeStyle="rgba(194,232,225,.09)";ctx.stroke();
  if(game.walls.has(key)){ctx.fillStyle="rgba(211,239,226,.15)";ctx.fillRect(px+14,py+17,tile-28,3);}
 }
 for(const node of game.nodes){
  if(!node.active)continue;
  const x=node.x*tile+tile/2,y=node.y*tile+tile/2;
  ctx.save();ctx.shadowColor="#a5f3ce";ctx.shadowBlur=18;ctx.fillStyle="#aaf2d2";ctx.beginPath();ctx.arc(x,y,13,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;ctx.strokeStyle="#f0fff6";ctx.lineWidth=3;ctx.stroke();ctx.restore();
 }
 const ex=game.exit.x*tile+tile/2,ey=game.exit.y*tile+tile/2,open=isExitOpen(game);
 ctx.save();ctx.shadowColor=open?"#9ff2d5":"#9cb8ce";ctx.shadowBlur=open?24:8;ctx.strokeStyle=open?"#a7f2d7":"#8ea5ba";ctx.lineWidth=8;ctx.beginPath();ctx.arc(ex,ey,21,0,Math.PI*2);ctx.stroke();ctx.fillStyle=open?"rgba(151,242,213,.3)":"rgba(142,165,186,.16)";ctx.beginPath();ctx.arc(ex,ey,13,0,Math.PI*2);ctx.fill();ctx.restore();
 const px=game.player.x*tile+tile/2,py=game.player.y*tile+tile/2;
 ctx.save();ctx.shadowColor="#8ee7ff";ctx.shadowBlur=17;const playerGradient=ctx.createRadialGradient(px-5,py-6,2,px,py,21);playerGradient.addColorStop(0,"#fff");playerGradient.addColorStop(.45,"#a8edff");playerGradient.addColorStop(1,"#4e9ac3");ctx.fillStyle=playerGradient;ctx.beginPath();ctx.arc(px,py,19,0,Math.PI*2);ctx.fill();ctx.restore();
 const collected=game.nodes.length-game.nodes.filter(n=>n.active).length;
 progress.textContent=collected+" / 4 seeds";movesLabel.textContent=game.moves+" moves";status.textContent=game.message;
 if(game.mode==="won"&&screen!=="won"){screen="won";showOverlay("Circuit Bloom","Every seed is connected. The garden is alive again.","Play again",restart);}
}
document.addEventListener("keydown",event=>{
 if(directions[event.key]){event.preventDefault();if(!event.repeat)act(directions[event.key]);}
 if(event.key==="Backspace"){event.preventDefault();undo();}
 if(event.key.toLowerCase()==="r")restart();
 if(event.key==="Enter"&&screen==="title")startGame();
});
document.querySelector("#undo").addEventListener("click",undo);
document.querySelector("#restart").addEventListener("click",restart);
for(const button of document.querySelectorAll("[data-direction]"))button.addEventListener("click",()=>act(button.dataset.direction));
window.__CIRCUIT_BLOOM__={getState:()=>game,getScreen:()=>screen};
showOverlay("Circuit Bloom","Explore the garden maze, activate four circuit seeds, then reach the bloom gate. Every move is undoable.","Begin puzzle",startGame);
draw();
