import { BUILDINGS, createGame, build, assignJob, advanceDay, trade } from "./game-engine.js";

const state=createGame();
let screen="title";
const overlay=document.querySelector("#overlay"),overlayTitle=document.querySelector("#overlay-title"),overlayText=document.querySelector("#overlay-text"),startButton=document.querySelector("#start");
const resourceNodes={
 wood:document.querySelector("#wood"),stone:document.querySelector("#stone"),
 food:document.querySelector("#food"),coins:document.querySelector("#coins"),
};
const population=document.querySelector("#population"),housing=document.querySelector("#housing"),happiness=document.querySelector("#happiness"),day=document.querySelector("#day");
const farmers=document.querySelector("#farmers"),artisans=document.querySelector("#artisans"),city=document.querySelector("#city"),log=document.querySelector("#log"),status=document.querySelector("#status");
function showOverlay(title,text,label,action){overlayTitle.textContent=title;overlayText.textContent=text;startButton.textContent=label;startButton.onclick=action;overlay.hidden=false;}
function startGame(){screen="playing";overlay.hidden=true;render();}
function render(){
 for(const [key,node] of Object.entries(resourceNodes))node.textContent=state.resources[key];
 population.textContent=state.population;housing.textContent=state.housing;happiness.textContent=state.happiness+"%";day.textContent=state.day;
 farmers.textContent=state.jobs.farmers;artisans.textContent=state.jobs.artisans;
 city.replaceChildren();
 const visuals={farm:["🌱","Farm"],workshop:["🛠️","Workshop"],house:["🏠","Home"],market:["🏛️","Market"]};
 for(const [key,[emoji,label]] of Object.entries(visuals)){
  const card=document.createElement("div");card.className="city-building"+(state.buildings[key]?" built":"");
  const art=document.createElement("span");art.className="building-icon";art.textContent=emoji;
  const name=document.createElement("strong");name.textContent=label;
  const count=document.createElement("small");count.textContent="Built: "+state.buildings[key];
  card.append(art,name,count);city.append(card);
 }
 for(const button of document.querySelectorAll("[data-build]")){
  const cost=BUILDINGS[button.dataset.build];
  button.disabled=state.resources.wood<cost.wood||state.resources.stone<cost.stone||state.mode!=="playing";
 }
 for(const button of document.querySelectorAll("[data-job]")){
  const job=button.dataset.job,delta=Number(button.dataset.change);
  const total=state.jobs.farmers+state.jobs.artisans;
  button.disabled=state.mode!=="playing"||(delta<0&&state.jobs[job]===0)||(delta>0&&total>=state.population);
 }
 for(const button of document.querySelectorAll("[data-trade]"))button.disabled=state.mode!=="playing"||state.buildings.market===0;
 log.replaceChildren();
 for(const entry of state.log){
  const item=document.createElement("li");item.textContent=entry;log.append(item);
 }
 status.textContent=state.mode==="won"?"Citadel thriving — your settlement is complete.":"Balance materials, food, workers, and happiness as your town grows.";
 if(state.mode==="won"&&screen!=="won"){
  screen="won";
  showOverlay("Epic Citadel is thriving","Your people have a balanced, happy home.","Build another town",()=>location.reload());
 }
}
document.querySelectorAll("[data-build]").forEach(button=>button.addEventListener("click",()=>{build(state,button.dataset.build);render();}));
document.querySelectorAll("[data-job]").forEach(button=>button.addEventListener("click",()=>{assignJob(state,button.dataset.job,Number(button.dataset.change));render();}));
document.querySelectorAll("[data-trade]").forEach(button=>button.addEventListener("click",()=>{trade(state,button.dataset.trade);render();}));
document.querySelector("#advance-day").addEventListener("click",()=>{advanceDay(state);render();});
document.querySelector("#restart").addEventListener("click",()=>location.reload());
window.__EPIC_CITADEL__={getState:()=>state,getScreen:()=>screen};
showOverlay("Epic Citadel","Grow a small settlement into a thriving town. Build farms and homes, assign workers, and use the market's fixed resource exchanges.","Open the town",startGame);
render();
