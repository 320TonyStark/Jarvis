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
  await page.waitForFunction(() => window.__DRIFTLINE__?.getScreen() === "playing");

  const beforeMove = await page.evaluate(() => window.__DRIFTLINE__.getState().player.x);
  await page.keyboard.down("ArrowRight");
  await page.waitForTimeout(300);
  await page.keyboard.up("ArrowRight");
  const afterMove = await page.evaluate(() => window.__DRIFTLINE__.getState().player.x);
  if (afterMove <= beforeMove) throw new Error("Horizontal movement did not work");

  await page.keyboard.press("p");
  await page.waitForFunction(() => window.__DRIFTLINE__?.getScreen() === "paused");
  const pausedX = await page.evaluate(() => window.__DRIFTLINE__.getState().player.x);
  await page.waitForTimeout(160);
  const stillX = await page.evaluate(() => window.__DRIFTLINE__.getState().player.x);
  if (Math.abs(stillX - pausedX) > 0.001) throw new Error("Player moved while paused");
  await page.keyboard.press("p");
  await page.waitForFunction(() => window.__DRIFTLINE__?.getScreen() === "playing");

  await page.waitForFunction(() => window.__DRIFTLINE__.getState().player.grounded);
  const beforeJump = await page.evaluate(() => window.__DRIFTLINE__.getState().player.y);
  await page.keyboard.down("Space");
  await page.waitForTimeout(180);
  await page.keyboard.up("Space");
  const afterJump = await page.evaluate(() => window.__DRIFTLINE__.getState().player.y);
  if (afterJump >= beforeJump) {
    const details = await page.evaluate(() => window.__DRIFTLINE__.getState().player);
    throw new Error("Jump input did not launch the player: " + JSON.stringify(details));
  }

  await page.locator("#restart").click();
  const reset = await page.evaluate(() => ({
    screen: window.__DRIFTLINE__.getScreen(),
    collected: window.__DRIFTLINE__.getState().collected,
    x: window.__DRIFTLINE__.getState().player.x,
  }));
  if (reset.screen !== "playing" || reset.collected !== 0 || reset.x !== 54) {
    throw new Error("Restart did not reset the game");
  }
  if (errors.length) throw new Error("Browser errors: " + errors.join(" | "));
  console.log("PASS: start, movement, jump, pause/resume, restart, and offline request guard.");
} finally {
  await browser.close();
}
