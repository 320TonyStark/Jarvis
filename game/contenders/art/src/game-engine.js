export const WORLD=Object.freeze({width:900,height:630,cell:90,columns:9,rows:7});
const SOURCE=Object.freeze({x:0,y:3});
const TARGET=Object.freeze({x:3,y:4});
const MIRROR_LAYOUT=[
 {x:2,y:3,orientation:"\\",solution:"/"},
 {x:2,y:1,orientation:"\\",solution:"/"},
 {x:6,y:1,orientation:"/",solution:"\\"},
 {x:6,y:4,orientation:"\\",solution:"/"},
];
const VECTORS={right:{x:1,y:0},down:{x:0,y:1},left:{x:-1,y:0},up:{x:0,y:-1}};
function reflect(direction,orientation){
 const slash={right:"up",up:"right",left:"down",down:"left"};
 const backslash={right:"down",down:"right",left:"up",up:"left"};
 return (orientation==="/" ? slash : backslash)[direction];
}
export function traceBeam(game){
 let x=SOURCE.x,y=SOURCE.y,direction="right";
 const path=[],visited=new Set();
 for(let steps=0;steps<120;steps++){
  if(x<0||y<0||x>=WORLD.columns||y>=WORLD.rows)return {path,reachedTarget:false,loop:false};
  const key=`${x},${y},${direction}`;
  if(visited.has(key))return {path,reachedTarget:false,loop:true};
  visited.add(key);
  path.push({x,y});
  if(x===TARGET.x&&y===TARGET.y)return {path,reachedTarget:true,loop:false};
  const mirror=game.mirrors.find(item=>item.x===x&&item.y===y);
  if(mirror)direction=reflect(direction,mirror.orientation);
  const vector=VECTORS[direction];
  x+=vector.x;y+=vector.y;
 }
 return {path,reachedTarget:false,loop:true};
}
export function createGame(){
 const game={
  mode:"playing",moves:0,
  mirrors:MIRROR_LAYOUT.map((mirror,index)=>({...mirror,id:index})),
  source:{...SOURCE},target:{...TARGET},
  message:"Rotate the four prisms to weave the light into the bloom.",
 };
 game.beam=traceBeam(game);
 return game;
}
export function rotateMirror(game,index){
 if(!game||game.mode!=="playing")return game;
 const mirror=game.mirrors.find(item=>item.id===index);
 if(!mirror)return game;
 mirror.orientation=mirror.orientation==="/"? "\\" : "/";
 game.moves+=1;
 game.beam=traceBeam(game);
 if(game.beam.reachedTarget){
  game.mode="won";
  game.message="The light found its way. The whole garden is glowing.";
 }else if(game.beam.loop){
  game.message="The light is circling. Try a different prism angle.";
 }else{
  game.message="The beam is still searching for a clear path.";
 }
 return game;
}
export function alignedCount(game){
 return game?game.mirrors.filter(mirror=>mirror.orientation===mirror.solution).length:0;
}
