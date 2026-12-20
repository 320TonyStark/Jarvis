import { chromium } from "playwright";
const errors=[];
const browser=await chromium.launch({headless:true});
try{
 const page=await browser.newPage({viewport:{width:1360,height:1000}});
 page.on("pageerror",error=>errors.push(error.message));
 page.on("console",message=>{if(message.type()==="error")errors.push(message.text());});
 await page.route("**/*",route=>{
  const host=new URL(route.request().url()).hostname;
  if(host==="127.0.0.1"||host==="localhost")return route.continue();
  return route.abort();
 });
 await page.goto("http://127.0.0.1:8000",{waitUntil:"networkidle"});
 await page.locator("#start").click();
 await page.waitForFunction(()=>window.__EPIC_CITADEL__?.getScreen()==="playing");
 await page.locator('[data-build="market"]').click();
 await page.locator('[data-trade="foodForCoins"]').click();
 let state=await page.evaluate(()=>window.__EPIC_CITADEL__.getState());
 if(state.buildings.market!==1||state.resources.food!==90||state.resources.coins!==56)throw new Error("Market build or fixed trade failed");
 await page.locator('[data-build="farm"]').click();
 await page.locator('[data-job="farmers"][data-change="1"]').click();
 await page.locator("#advance-day").click();
 state=await page.evaluate(()=>window.__EPIC_CITADEL__.getState());
 if(state.buildings.farm!==1||state.jobs.farmers!==3||state.day!==2||state.resources.food!==90)throw new Error("Daily economy simulation failed");
 await page.locator("#restart").click();
 state=await page.evaluate(()=>window.__EPIC_CITADEL__.getState());
 if(state.buildings.market!==0||state.day!==1||state.resources.wood!==140)throw new Error("Restart did not reset the settlement");
 if(errors.length)throw new Error("Browser errors: "+errors.join(" | "));
 console.log("PASS: start, build, jobs, fixed trade, daily simulation, restart, and offline request guard.");
}finally{await browser.close();}
