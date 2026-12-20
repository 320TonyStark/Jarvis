export const SIZE = 15;
const LORE = [
  "The first cartographer drew not borders, but promises.",
  "A lantern is a small sun that remembers a home.",
  "The river beneath the stone carries every lost name.",
  "The old mapmakers charted stars so travelers could find their way.",
  "The vault was built to protect stories, not gold.",
];
const DIRECTIONS = [
  { name:"up", dx:0, dy:-1 }, { name:"right", dx:1, dy:0 },
  { name:"down", dx:0, dy:1 }, { name:"left", dx:-1, dy:0 },
];
function randomFrom(seed) {
  let value = seed >>> 0;
  return () => {
    value += 0x6D2B79F5;
    let t = value;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(values, random) {
  const copy = values.slice();
  for (let i=copy.length-1;i>0;i--) {
    const j=Math.floor(random()*(i+1));
    [copy[i],copy[j]]=[copy[j],copy[i]];
  }
  return copy;
}
export function generateMaze(seed=1) {
  const maze=Array.from({length:SIZE},()=>Array(SIZE).fill(1));
  const random=randomFrom(seed);
  const stack=[{x:1,y:1}];
  maze[1][1]=0;
  while(stack.length){
    const current=stack[stack.length-1];
    const choices=shuffle([{x:0,y:-2},{x:2,y:0},{x:0,y:2},{x:-2,y:0}],random);
    let carved=false;
    for(const direction of choices){
      const nx=current.x+direction.x,ny=current.y+direction.y;
      if(nx<=0||ny<=0||nx>=SIZE-1||ny>=SIZE-1||maze[ny][nx]===0)continue;
      maze[current.y+direction.y/2][current.x+direction.x/2]=0;
      maze[ny][nx]=0;
      stack.push({x:nx,y:ny});
      carved=true;
      break;
    }
    if(!carved)stack.pop();
  }
  return maze;
}
export function findPath(maze,start,goal) {
  const queue=[{x:start.x,y:start.y,path:[{x:start.x,y:start.y}]}];
  const seen=new Set([`${start.x},${start.y}`]);
  for(let head=0;head<queue.length;head++){
    const current=queue[head];
    if(current.x===goal.x&&current.y===goal.y)return current.path;
    for(const direction of DIRECTIONS){
      const x=current.x+direction.dx,y=current.y+direction.dy,key=`${x},${y}`;
      if(x<0||y<0||x>=SIZE||y>=SIZE||maze[y][x]!==0||seen.has(key))continue;
      seen.add(key);
      queue.push({x,y,path:[...current.path,{x,y}]});
    }
  }
  return null;
}
export function createGame(seed=1) {
  const maze=generateMaze(seed);
  const candidates=[];
  for(let y=1;y<SIZE-1;y++)for(let x=1;x<SIZE-1;x++){
    if(maze[y][x]===0&&!(x===1&&y===1)&&!(x===SIZE-2&&y===SIZE-2))candidates.push({x,y});
  }
  const random=randomFrom(seed*7919+17);
  const treasures=shuffle(candidates,random).slice(0,5).map((point,index)=>({
    ...point,id:index,active:true,lore:LORE[index],
  }));
  return {
    seed,maze,player:{x:1,y:1},exit:{x:SIZE-2,y:SIZE-2},treasures,
    collected:0,moves:0,mode:"playing",
    message:"Find five lost stories. The vault opens when every fragment is restored.",
  };
}
export function movePlayer(game,directionName) {
  if(!game||game.mode!=="playing")return game;
  const direction=DIRECTIONS.find(item=>item.name===directionName);
  if(!direction)return game;
  const x=game.player.x+direction.dx,y=game.player.y+direction.dy;
  if(x<0||y<0||x>=SIZE||y>=SIZE||game.maze[y][x]!==0){
    game.message="The old stone is sealed. Follow another passage.";
    return game;
  }
  game.player={x,y};
  game.moves+=1;
  const treasure=game.treasures.find(item=>item.active&&item.x===x&&item.y===y);
  if(treasure){
    treasure.active=false;
    game.collected+=1;
    game.message=treasure.lore;
  }else if(x===game.exit.x&&y===game.exit.y&&game.collected===game.treasures.length){
    game.mode="won";
    game.message="The five stories are home. The Lantern Vault is open.";
  }else if(x===game.exit.x&&y===game.exit.y){
    game.message="The vault door waits for all five stories.";
  }else{
    game.message="The maze remembers every traveler. Keep exploring.";
  }
  return game;
}
export function getHint(game) {
  if(!game||game.mode!=="playing")return "The journey is complete.";
  const remaining=game.treasures.filter(item=>item.active);
  const targets=remaining.length?remaining:[game.exit];
  let best=null;
  for(const target of targets){
    const path=findPath(game.maze,game.player,target);
    if(path&&(!best||path.length<best.path.length))best={target,path};
  }
  if(!best||best.path.length<2)return "You are at the destination.";
  const next=best.path[1];
  const dx=next.x-game.player.x,dy=next.y-game.player.y;
  const direction=DIRECTIONS.find(item=>item.dx===dx&&item.dy===dy)?.name;
  return `A faint lantern trail leads ${direction}. Follow it toward the nearest lost story.`;
}
