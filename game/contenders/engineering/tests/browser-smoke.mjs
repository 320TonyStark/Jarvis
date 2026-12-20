import { chromium } from "playwright";
const errors=[];
const browser=await chromium.launch({headless:true});
try{
 const page=await browser.newPage({viewport:{width:1280,height:900}});
 page.on("pageerror",error=>errors.push(error.message));
 page.on("console",message=>{if(message.type()==="error")errors.push(message.text());});
 await page.route("**/*",route=>{
  const host=new URL(route.request().url()).hostname;
  if(host==="127.0.0.1"||host==="localhost")return route.continue();
  return route.abort();
 });
 await page.goto("http://127.0.0.1:8000",{waitUntil:"networkidle"});
 await page.locator("#start").click();
 await page.waitForFunction(()=>window.__ECHOES_OF_ANCIENTS__?.getScreen()==="playing");
 await page.keyboard.down("ArrowUp");
 await page.waitForTimeout(300);
 await page.keyboard.up("ArrowUp");
 let state=await page.evaluate(()=>window.__ECHOES_OF_ANCIENTS__.getState());
 if(state.craft.vx<=0||state.craft.fuel>=100)throw new Error("Thrust or fuel consumption failed");
 await page.keyboard.press("p");
 await page.waitForFunction(()=>window.__ECHOES_OF_ANCIENTS__?.getScreen()==="paused");
 const elapsed=await page.evaluate(()=>window.__ECHOES_OF_ANCIENTS__.getState().elapsed);
 await page.waitForTimeout(180);
 const still=await page.evaluate(()=>window.__ECHOES_OF_ANCIENTS__.getState().elapsed);
 if(Math.abs(still-elapsed)>.001)throw new Error("Simulation advanced while paused");
 await page.keyboard.press("p");
 await page.waitForFunction(()=>window.__ECHOES_OF_ANCIENTS__?.getScreen()==="playing");
 await page.locator("#restart").click();
 state=await page.evaluate(()=>window.__ECHOES_OF_ANCIENTS__.getState());
 if(state.craft.fuel!==100||state.collected!==0||state.craft.x!==85)throw new Error("Restart did not reset the craft");
 if(errors.length)throw new Error("Browser errors: "+errors.join(" | "));
 console.log("PASS: start, thrust, fuel, pause/resume, restart, and offline request guard.");
}finally{await browser.close();}
