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
  await page.waitForFunction(() => window.__ECHO_GARDEN__?.getScreen() === "playing");
  const startX = await page.evaluate(() => window.__ECHO_GARDEN__.getState().player.x);
  await page.keyboard.down("ArrowRight");
  await page.waitForTimeout(300);
  await page.keyboard.up("ArrowRight");
  const movedX = await page.evaluate(() => window.__ECHO_GARDEN__.getState().player.x);
  if (movedX <= startX) throw new Error("Keyboard movement did not move the player");

  await page.locator("#pause").click();
  await page.waitForFunction(() => window.__ECHO_GARDEN__?.getScreen() === "paused");
  const pausedX = await page.evaluate(() => window.__ECHO_GARDEN__.getState().player.x);
  await page.waitForTimeout(160);
  const stillX = await page.evaluate(() => window.__ECHO_GARDEN__.getState().player.x);
  if (Math.abs(stillX - pausedX) > 0.001) throw new Error("Player moved while paused");
  await page.locator("#pause").click();
  await page.waitForFunction(() => window.__ECHO_GARDEN__?.getScreen() === "playing");

  await page.locator("#mute").click();
  let settings = await page.evaluate(() => window.__ECHO_GARDEN__.getAudioSettings());
  if (!settings.muted) throw new Error("Mute control did not mute sound");
  await page.locator("#mute").click();
  await page.locator("#volume").evaluate(element => { element.value = "0.7"; element.dispatchEvent(new Event("input", { bubbles: true })); });
  settings = await page.evaluate(() => window.__ECHO_GARDEN__.getAudioSettings());
  if (settings.muted || Math.abs(settings.volume - 0.7) > 0.001) throw new Error("Sound controls did not update");
  await page.locator("#restart").click();
  const reset = await page.evaluate(() => ({
    screen: window.__ECHO_GARDEN__.getScreen(),
    collected: window.__ECHO_GARDEN__.getState().collected,
  }));
  if (reset.screen !== "playing" || reset.collected !== 0) throw new Error("Restart did not reset the game");
  if (errors.length) throw new Error("Browser errors: " + errors.join(" | "));
  console.log("PASS: start, movement, pause/resume, mute, volume, restart, and offline request guard.");
} finally {
  await browser.close();
}
