import { chromium } from "playwright";

const errors = [];
const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") errors.push(message.text());
  });
  await page.route("**/*", route => {
    const host = new URL(route.request().url()).hostname;
    if (host === "127.0.0.1" || host === "localhost") return route.continue();
    return route.abort();
  });

  await page.goto("http://127.0.0.1:8000", { waitUntil: "networkidle" });
  await page.locator("#start").click();
  await page.waitForFunction(() => window.__LUMENFALL__?.getScreen() === "playing");
  if (!(await page.locator("#overlay").isHidden())) throw new Error("Start overlay did not close");

  const startX = await page.evaluate(() => window.__LUMENFALL__.getState().player.x);
  await page.keyboard.down("ArrowRight");
  await page.waitForTimeout(350);
  await page.keyboard.up("ArrowRight");
  const movedX = await page.evaluate(() => window.__LUMENFALL__.getState().player.x);
  if (movedX <= startX) throw new Error("Keyboard movement did not move the player");

  await page.locator("#pause").click();
  await page.waitForFunction(() => window.__LUMENFALL__?.getScreen() === "paused");
  const pausedX = await page.evaluate(() => window.__LUMENFALL__.getState().player.x);
  await page.waitForTimeout(200);
  const stillPausedX = await page.evaluate(() => window.__LUMENFALL__.getState().player.x);
  if (Math.abs(stillPausedX - pausedX) > 0.001) throw new Error("Player moved while paused");

  await page.locator("#pause").click();
  await page.waitForFunction(() => window.__LUMENFALL__?.getScreen() === "playing");
  await page.locator("#restart").click();
  const reset = await page.evaluate(() => ({
    screen: window.__LUMENFALL__.getScreen(),
    collected: window.__LUMENFALL__.getState().collected,
    x: window.__LUMENFALL__.getState().player.x,
  }));
  if (reset.screen !== "playing" || reset.collected !== 0 || reset.x !== 88) {
    throw new Error("Restart did not reset the game state");
  }
  if (errors.length) throw new Error("Browser errors: " + errors.join(" | "));
  console.log("PASS: start, movement, pause/resume, restart, and offline request guard.");
} finally {
  await browser.close();
}
