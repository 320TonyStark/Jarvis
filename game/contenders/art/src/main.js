import { WORLD, createGame, rotateMirror, alignedCount } from "./game-engine.js";
const canvas=document.querySelector("#game"),ctx=canvas.getContext("2d");
const overlay=document.querySelector("#overlay"),overlayTitle=document.querySelector("#overlay-title"),overlayText=document.querySelector("#overlay-text"),startButton=document.querySelector("#start");
const status=document.querySelector("#status"),progress=document.querySelector("#progress"),movesLabel=document.querySelector("#moves");
let game=createGame(),screen="title";
canvas.width=WORLD.width;canvas.height=WORLD.height;
const stars=Array.from({length:90},(_,i)=>({x:(i*137.5)%WORLD.width,y:(i*83.1)%WORLD.height,r:.6+(i%4)*.35,a:.2+(i%5)*.1}));
function showOverlay(h,p,label,fn){overlayTitle.textContent=h;overlayText.textContent=p;startButton.textContent=label;startButton.onclick=fn;overlay.hidden=false;}
function startGame(){game=createGame();screen="playing";overlay.hidden=true;render(performance.now());}
function resetGame(){game=createGame();screen="playing";overlay.hidden=true;render(performance.now());}
function rotate(index){if(screen!=="playing")return;rotateMirror(game,index);render(performance.now());}
function rounded(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function drawBackground(time){
 const g=ctx.createLinearGradient(0,0,WORLD.width,WORLD.height);g.addColorStop(0,"#10172e");g.addColorStop(.55,"#26294b");g.addColorStop(1,"#49345b");ctx.fillStyle=g;ctx.fillRect(0,0,WORLD.width,WORLD.height);
 for(const s of stars){ctx.globalAlpha=s.a+Math.sin(time*.001+s.x)*.06;ctx.fillStyle="#f5eaff";ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,Math.PI*2);ctx.fill();}ctx.globalAlpha=1;
}
function cellCenter(point){return{x:(point.x+.5)*WORLD.cell,y:(point.y+.5)*WORLD.cell};}
function drawBoard(){
 for(let y=0;y<WORLD.rows;y++)for(let x=0;x<WORLD.columns;x++){
  const px=x*WORLD.cell,py=y*WORLD.cell;
  ctx.fillStyle=(x+y)%2?"rgba(180,180,225,.055)":"rgba(230,210,255,.035)";
  rounded(px+3,py+3,WORLD.cell-6,WORLD.cell-6,13);ctx.fill();
  ctx.strokeStyle="rgba(230,220,255,.08)";ctx.stroke();
 }
}
function drawBeam(){
 const path=game.beam.path;
 if(path.length<2)return;
 ctx.save();ctx.lineCap="round";ctx.lineJoin="round";
 ctx.strokeStyle="rgba(255,221,148,.25)";ctx.lineWidth=19;ctx.shadowColor="#ffe5a3";ctx.shadowBlur=25;
 ctx.beginPath();path.forEach((point,index)=>{const c=cellCenter(point);if(index===0)ctx.moveTo(c.x,c.y);else ctx.lineTo(c.x,c.y);});ctx.stroke();
 ctx.strokeStyle="#fff0b9";ctx.lineWidth=4;ctx.shadowBlur=8;ctx.beginPath();path.forEach((point,index)=>{const c=cellCenter(point);if(index===0)ctx.moveTo(c.x,c.y);else ctx.lineTo(c.x,c.y);});ctx.stroke();ctx.restore();
}
function drawSource(time){
 const c=cellCenter(game.source);ctx.save();ctx.translate(c.x,c.y);ctx.shadowColor="#91eaff";ctx.shadowBlur=24;ctx.fillStyle="#b9f4ff";ctx.beginPath();ctx.arc(0,0,15+Math.sin(time*.004)*2,0,Math.PI*2);ctx.fill();ctx.strokeStyle="#efffff";ctx.lineWidth=3;ctx.stroke();ctx.restore();
}
function drawTarget(time){
 const c=cellCenter(game.target),won=game.mode==="won";ctx.save();ctx.translate(c.x,c.y);ctx.shadowColor=won?"#b6ffd9":"#d9a6ff";ctx.shadowBlur=won?32:12;ctx.strokeStyle=won?"#b6ffd9":"#bd9bd8";ctx.lineWidth=7;ctx.beginPath();ctx.arc(0,0,23+Math.sin(time*.003)*2,0,Math.PI*2);ctx.stroke();ctx.fillStyle=won?"rgba(158,255,208,.35)":"rgba(185,142,218,.18)";ctx.beginPath();ctx.arc(0,0,15,0,Math.PI*2);ctx.fill();ctx.restore();
}
function drawMirror(mirror,time){
 const c=cellCenter(mirror);ctx.save();ctx.translate(c.x,c.y);ctx.rotate(time*.00015+mirror.id*.4);
 ctx.shadowColor="#a8e7ff";ctx.shadowBlur=20;const g=ctx.createLinearGradient(-23,-23,23,23);g.addColorStop(0,"#f5f0ff");g.addColorStop(.5,"#a6dff1");g.addColorStop(1,"#8f81c4");
 ctx.fillStyle=g;ctx.beginPath();ctx.moveTo(0,-29);ctx.lineTo(27,0);ctx.lineTo(0,29);ctx.lineTo(-27,0);ctx.closePath();ctx.fill();ctx.shadowBlur=0;
 ctx.rotate(-time*.00015-mirror.id*.4);ctx.strokeStyle="#23334e";ctx.lineWidth=7;ctx.lineCap="round";ctx.beginPath();if(mirror.orientation==="/"){ctx.moveTo(-15,15);ctx.lineTo(15,-15);}else{ctx.moveTo(-15,-15);ctx.lineTo(15,15);}ctx.stroke();ctx.restore();
}
function render(time){
 drawBackground(time);drawBoard();drawBeam();drawSource(time);drawTarget(time);game.mirrors.forEach(m=>drawMirror(m,time));
 progress.textContent=alignedCount(game)+" / 4 prisms aligned";movesLabel.textContent=game.moves+" rotations";status.textContent=game.message;
 if(game.mode==="won"&&screen!=="won"){screen="won";showOverlay("Prism Weave","The light crossed the whole pattern and reached the bloom.","Weave again",resetGame);}
}
canvas.addEventListener("click",event=>{
 if(screen!=="playing")return;const rect=canvas.getBoundingClientRect();const x=Math.floor((event.clientX-rect.left)/rect.width*WORLD.width/WORLD.cell),y=Math.floor((event.clientY-rect.top)/rect.height*WORLD.height/WORLD.cell);
 const mirror=game.mirrors.find(item=>item.x===x&&item.y===y);if(mirror)rotate(mirror.id);
});
document.addEventListener("keydown",event=>{
 if(event.key>="1"&&event.key<="4")rotate(Number(event.key)-1);
 if(event.key.toLowerCase()==="r")resetGame();
 if(event.key==="Enter"&&screen==="title")startGame();
});
document.querySelectorAll("[data-mirror]").forEach(button=>button.addEventListener("click",()=>rotate(Number(button.dataset.mirror))));
document.querySelector("#reset").addEventListener("click",resetGame);
window.__PRISM_WEAVE__={getState:()=>game,getScreen:()=>screen};
showOverlay("Prism Weave","Turn four prisms to guide a ribbon of light through the ancient pattern and into the bloom.","Begin weaving",startGame);
render(0);
