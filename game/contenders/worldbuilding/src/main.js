import { SIZE, createGame, movePlayer, getHint } from "./game-engine.js";

let seed=1;
let game=createGame(seed);
let screen="title";
const maze=document.querySelector("#maze"),overlay=document.querySelector("#overlay");
const overlayTitle=document.querySelector("#overlay-title"),overlayText=document.querySelector("#overlay-text"),startButton=document.querySelector("#start");
const status=document.querySelector("#status"),progress=document.querySelector("#progress"),moves=document.querySelector("#moves"),seedLabel=document.querySelector("#seed"),hintText=document.querySelector("#hint-text");
const keyDirections={ArrowUp:"up",w:"up",W:"up",ArrowDown:"down",s:"down",S:"down",ArrowLeft:"left",a:"left",A:"left",ArrowRight:"right",d:"right",D:"right"};
function showOverlay(title,text,label,action){overlayTitle.textContent=title;overlayText.textContent=text;startButton.textContent=label;startButton.onclick=action;overlay.hidden=false;}
function startGame(){screen="playing";overlay.hidden=true;render();}
function restartGame(){seed+=1;game=createGame(seed);screen="playing";overlay.hidden=true;hintText.textContent="A new maze has been woven.";render();}
function act(direction){if(screen!=="playing")return;movePlayer(game,direction);render();}
function showHint(){if(screen!=="playing")return;hintText.textContent=getHint(game);}
function render(){
 maze.replaceChildren();
 maze.style.gridTemplateColumns=`repeat(${SIZE}, minmax(0, 1fr))`;
 const fragment=document.createDocumentFragment();
 for(let y=0;y<SIZE;y++)for(let x=0;x<SIZE;x++){
  const cell=document.createElement("div");
  cell.className=game.maze[y][x]===1?"cell wall":"cell path";
  cell.setAttribute("role","gridcell");
  let label=game.maze[y][x]===1?"Stone wall":"Open passage";
  if(x===game.player.x&&y===game.player.y){cell.classList.add("player");cell.textContent="●";label="You are here";}
  else if(x===game.exit.x&&y===game.exit.y){cell.classList.add("exit");cell.textContent="⌂";label="Lantern Vault exit";}
  else{
   const treasure=game.treasures.find(item=>item.active&&item.x===x&&item.y===y);
   if(treasure){cell.classList.add("treasure");cell.textContent="✦";label="Lost story";}
  }
  cell.setAttribute("aria-label",label);
  fragment.append(cell);
 }
 maze.append(fragment);
 progress.textContent=game.collected+" / 5 stories";
 moves.textContent=game.moves+" steps";
 seedLabel.textContent="#"+game.seed;
 status.textContent=game.message;
 if(game.mode==="won"&&screen!=="won"){
  screen="won";
  showOverlay("The Lantern Vault","The five stories are home. A new maze is waiting.","Explore another maze",restartGame);
 }
}
document.addEventListener("keydown",event=>{
 if(keyDirections[event.key]){event.preventDefault();if(!event.repeat)act(keyDirections[event.key]);}
 if(event.key.toLowerCase()==="h")showHint();
 if(event.key.toLowerCase()==="r")restartGame();
 if(event.key==="Enter"&&screen==="title")startGame();
});
document.querySelector("#hint").addEventListener("click",showHint);
document.querySelector("#restart").addEventListener("click",restartGame);
for(const button of document.querySelectorAll("[data-direction]"))button.addEventListener("click",()=>act(button.dataset.direction));
window.__MAZE_OF_LEGENDS__={getState:()=>game,getScreen:()=>screen,getHint};
showOverlay("The Maze of Legends","A forgotten vault holds five stories. Find every fragment, follow the lantern hints, and reach the exit.","Enter the maze",startGame);
render();
