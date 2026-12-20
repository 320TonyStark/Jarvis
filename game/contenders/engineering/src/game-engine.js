export const WORLD=Object.freeze({width:960,height:600});
const RELIC_STARTS=[
 {x:250,y:135},{x:430,y:480},{x:620,y:145},{x:790,y:430},{x:850,y:250},
];
export const ROCKS=Object.freeze([
 {x:180,y:240,r:27},{x:510,y:300,r:34},{x:740,y:310,r:25},
]);
export const GRAVITY_WELLS=Object.freeze([
 {x:330,y:340,pull:5200},{x:650,y:270,pull:6400},
]);
export function createGame(){
 return{
  mode:"playing",elapsed:0,collected:0,
  craft:{x:85,y:300,vx:0,vy:0,angle:0,radius:12,fuel:100},
  relics:RELIC_STARTS.map((point,index)=>({...point,active:true,id:index})),
  gate:{x:900,y:300,radius:34},
  rocks:ROCKS.map(rock=>({...rock})),
  wells:GRAVITY_WELLS.map(well=>({...well})),
 };
}
export function gateOpen(game){return Boolean(game&&game.collected===game.relics.length);}
function wrap(value,max){if(value<0)return value+max;if(value>=max)return value-max;return value;}
export function stepGame(game,input,dtValue){
 if(!game||game.mode!=="playing")return game;
 const dt=Math.max(0,Math.min(Number(dtValue)||0,.05));
 game.elapsed+=dt;
 const craft=game.craft;
 if(input?.left)craft.angle-=2.8*dt;
 if(input?.right)craft.angle+=2.8*dt;
 if(input?.thrust&&craft.fuel>0){
  craft.vx+=Math.cos(craft.angle)*230*dt;
  craft.vy+=Math.sin(craft.angle)*230*dt;
  craft.fuel=Math.max(0,craft.fuel-13*dt);
 }
 if(input?.brake){craft.vx*=Math.pow(.88,dt*60);craft.vy*=Math.pow(.88,dt*60);}
 for(const well of game.wells){
  const dx=well.x-craft.x,dy=well.y-craft.y;
  const distanceSquared=Math.max(900,dx*dx+dy*dy);
  const force=Math.min(48,well.pull/distanceSquared);
  const distance=Math.sqrt(distanceSquared);
  craft.vx+=(dx/distance)*force*dt;
  craft.vy+=(dy/distance)*force*dt;
 }
 const drag=Math.pow(.997,dt*60);
 craft.vx*=drag;craft.vy*=drag;
 craft.x=wrap(craft.x+craft.vx*dt,WORLD.width);
 craft.y=wrap(craft.y+craft.vy*dt,WORLD.height);

 for(const rock of game.rocks){
  const dx=craft.x-rock.x,dy=craft.y-rock.y,distance=Math.hypot(dx,dy);
  const minimum=craft.radius+rock.r;
  if(distance<minimum){
   const nx=distance===0?1:dx/distance,ny=distance===0?0:dy/distance;
   craft.x=wrap(rock.x+nx*(minimum+1),WORLD.width);
   craft.y=wrap(rock.y+ny*(minimum+1),WORLD.height);
   const toward=craft.vx*nx+craft.vy*ny;
   if(toward<0){craft.vx-=1.65*toward*nx;craft.vy-=1.65*toward*ny;}
  }
 }
 for(const relic of game.relics){
  if(relic.active&&Math.hypot(craft.x-relic.x,craft.y-relic.y)<craft.radius+17){
   relic.active=false;game.collected+=1;craft.fuel=Math.min(100,craft.fuel+12);
  }
 }
 if(gateOpen(game)&&Math.hypot(craft.x-game.gate.x,craft.y-game.gate.y)<craft.radius+game.gate.radius)game.mode="won";
 return game;
}
