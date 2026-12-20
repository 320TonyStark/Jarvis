import { chromium } from "playwright";
const errors=[];
const browser=await chromium.launch({headless:true});
try{
 const page=await browser.newPage({viewport:{width:1200,height:900}});
 page.on("pageerror",error=>errors.push(error.message));
 page.on("console",message=>{if(message.type()==="error")errors.push(message.text());});
 await page.route("**/*",route=>{
  const host=new URL(route.request().url()).hostname;
  if(host==="127.0.0.1"||host==="localhost")return route.continue();
  return route.abort();
 });
 await page.goto("http://127.0.0.1:8000",{waitUntil:"networkidle"});
 await page.locator("#start").click();
 await page.waitForFunction(()=>window.__CIRCUIT_BLOOM__?.getScreen()==="playing");
 await page.keyboard.press("ArrowRight");
 let state=await page.evaluate(()=>window.__CIRCUIT_BLOOM__.getState());
 if(state.player.x!==2||state.moves!==1)throw new Error("Grid movement did not advance one tile");
 await page.locator("#undo").click();
 state=await page.evaluate(()=>window.__CIRCUIT_BLOOM__.getState());
 if(state.player.x!==1||state.moves!==0)throw new Error("Undo did not restore the previous move");
 await page.keyboard.press("ArrowRight");
 await page.keyboard.press("ArrowRight");
 state=await page.evaluate(()=>window.__CIRCUIT_BLOOM__.getState());
 if(state.nodes[0].active||state.moves!==2)throw new Error("Circuit seed was not activated");
 await page.locator("#restart").click();
 state=await page.evaluate(()=>window.__CIRCUIT_BLOOM__.getState());
 if(state.player.x!==1||state.moves!==0||!state.nodes[0].active)throw new Error("Restart did not restore the initial puzzle");
 if(errors.length)throw new Error("Browser errors: "+errors.join(" | "));
 console.log("PASS: start, grid movement, undo, seed activation, restart, and offline request guard.");
}finally{await browser.close();}
