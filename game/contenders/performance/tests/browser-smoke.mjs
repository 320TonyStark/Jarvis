import { chromium } from "playwright";
const errors = [];
const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
  await page.route("**/*", route => {
    const host = new URL(route.request().url()).hostname;
    if (host === "127.0.0.1" || host === "localhost") return route.continue();
    return route.abort();
  });
  await page.goto("http://127.0.0.1:8000", { waitUntil: "networkidle" });
  await page.locator("#start").click();
  await page.waitForFunction(() => window.__CLOUD_COURIER__?.getScreen() === "playing");
  const before = await page.evaluate(() => window.__CLOUD_COURIER__.getState().player.x);
  try {
    await page.waitForFunction(() => window.__CLOUD_COURIER__.getState().player.x > 70, { timeout: 3000 });
  } catch {
    const diagnostic = await page.evaluate(() => ({
      screen: window.__CLOUD_COURIER__?.getScreen(),
      state: window.__CLOUD_COURIER__?.getState(),
      fps: window.__CLOUD_COURIER__?.getFps(),
    }));
    throw new Error("Auto-run movement did not advance: " + JSON.stringify(diagnostic) + "; page errors: " + errors.join(" | "));
  }
  const after = await page.evaluate(() => window.__CLOUD_COURIER__.getState().player.x);
  if (after <= before) throw new Error("Auto-run movement did not advance");

  await page.keyboard.down("Space");
  await page.waitForTimeout(120);
  await page.keyboard.up("Space");
  const airborne = await page.evaluate(() => window.__CLOUD_COURIER__.getState().player.y);
  if (airborne >= 482) throw new Error("Jump did not move the runner upward");

  await page.keyboard.press("p");
  await page.waitForFunction(() => window.__CLOUD_COURIER__?.getScreen() === "paused");
  const pausedX = await page.evaluate(() => window.__CLOUD_COURIER__.getState().player.x);
  await page.waitForTimeout(160);
  const stillX = await page.evaluate(() => window.__CLOUD_COURIER__.getState().player.x);
  if (Math.abs(stillX - pausedX) > 0.001) throw new Error("Runner advanced while paused");
  await page.keyboard.press("p");
  await page.waitForFunction(() => window.__CLOUD_COURIER__?.getScreen() === "playing");

  await page.locator("#restart").click();
  const reset = await page.evaluate(() => ({
    screen: window.__CLOUD_COURIER__.getScreen(),
    x: window.__CLOUD_COURIER__.getState().player.x,
    collected: window.__CLOUD_COURIER__.getState().collected,
    fps: window.__CLOUD_COURIER__.getFps(),
  }));
  if (reset.screen !== "playing" || reset.x !== 70 || reset.collected !== 0 || reset.fps <= 0) {
    throw new Error("Restart or performance HUD failed");
  }
  if (errors.length) throw new Error("Browser errors: " + errors.join(" | "));
  console.log("PASS: auto-run, jump, pause/resume, restart, FPS HUD, and offline request guard.");
} finally {
  await browser.close();
}
