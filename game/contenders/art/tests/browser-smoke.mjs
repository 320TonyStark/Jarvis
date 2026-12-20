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
 await page.waitForFunction(()=>window.__PRISM_WEAVE__?.getScreen()==="playing");
 for(let i=0;i<4;i++)await page.locator('[data-mirror="'+i+'"]').click();
 let state=await page.evaluate(()=>window.__PRISM_WEAVE__.getState());
 if(state.mode!=="won"||!state.beam.reachedTarget||state.moves!==4)throw new Error("The solved prism pattern did not light the bloom");
 await page.locator("#reset").click();
 state=await page.evaluate(()=>window.__PRISM_WEAVE__.getState());
 if(state.mode!=="playing"||state.moves!==0||state.beam.reachedTarget)throw new Error("Reset did not restore the unsolved pattern");
 if(errors.length)throw new Error("Browser errors: "+errors.join(" | "));
 console.log("PASS: start, four prism rotations, beam solution, reset, and offline request guard.");
}finally{await browser.close();}
