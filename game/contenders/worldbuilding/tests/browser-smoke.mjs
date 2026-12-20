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
 await page.waitForFunction(()=>window.__MAZE_OF_LEGENDS__?.getScreen()==="playing");
 let state=await page.evaluate(()=>window.__MAZE_OF_LEGENDS__.getState());
 if(state.maze.length!==15||await page.locator(".cell").count()!==225)throw new Error("Maze grid did not render 15 by 15");
 const choices=[["up",0,-1,"ArrowUp"],["right",1,0,"ArrowRight"],["down",0,1,"ArrowDown"],["left",-1,0,"ArrowLeft"]];
 const move=choices.find(([name,dx,dy])=>state.maze[state.player.y+dy]?.[state.player.x+dx]===0);
 if(!move)throw new Error("Start cell has no open neighbor");
 await page.keyboard.press(move[3]);
 state=await page.evaluate(()=>window.__MAZE_OF_LEGENDS__.getState());
 if(state.moves!==1)throw new Error("Keyboard movement did not advance");
 await page.locator("#hint").click();
 if(!(await page.locator("#hint-text").textContent()).includes("lantern trail leads"))throw new Error("Lantern hint did not render");
 const seed=state.seed;
 await page.locator("#restart").click();
 state=await page.evaluate(()=>window.__MAZE_OF_LEGENDS__.getState());
 if(state.seed===seed||state.moves!==0)throw new Error("New maze did not reset with a new seed");
 if(errors.length)throw new Error("Browser errors: "+errors.join(" | "));
 console.log("PASS: maze generation, movement, hints, new-seed restart, and offline request guard.");
}finally{await browser.close();}
