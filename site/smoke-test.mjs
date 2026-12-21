import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
const manifestText = readFileSync(new URL("./manifest.webmanifest", import.meta.url), "utf8");
const manifest = JSON.parse(manifestText);
const sw = readFileSync(new URL("./sw.js", import.meta.url), "utf8");
const scriptMatch = html.match(/<script type="module">([\s\S]*?)<\/script>/);
assert.ok(scriptMatch, "module script exists");
new Function(scriptMatch[1]);
assert.ok(html.includes('name="viewport"'), "responsive viewport is configured");
assert.ok(html.includes('rel="manifest"'), "PWA manifest is linked");
assert.ok(html.includes("beforeinstallprompt"), "Chrome install prompt is wired");
assert.ok(html.includes("navigator.gpu"), "WebGPU capability is checked");
assert.ok(html.includes("await engine.resetChat()"), "each generation starts from a clean WebLLM chat/KV state");
assert.ok(html.includes("history.slice(-6)"), "only recent conversation turns are replayed after resetting engine state");
assert.ok(html.includes("@mlc-ai/web-llm@0.2.89"), "WebLLM runtime is pinned to a known release");
assert.ok(html.includes("About Jarvis"), "product overview tab is present");
assert.ok(html.includes("data-prompt"), "guided demo prompts are present");
assert.ok(!html.includes("refreshBackend") && !html.includes("connectBackend"), "browser-only beta has no dead backend polling");
assert.equal(manifest.display, "standalone", "app launches in standalone mode");
assert.ok(manifest.start_url && manifest.scope, "manifest has start URL and scope");
for (const icon of manifest.icons ?? []) {
  assert.ok(existsSync(new URL(icon.src, import.meta.url)), `manifest icon exists: ${icon.src}`);
}
assert.ok(existsSync(new URL("./sw.js", import.meta.url)), "service worker file exists");
assert.ok(sw.includes('request.method !== "GET"'), "service worker ignores non-GET requests");
assert.ok(sw.includes("url.origin !== self.location.origin"), "service worker ignores cross-origin requests");

async function simulateServiceWorker() {
  const handlers = {};
  const stored = new Map();
  const cacheNames = new Set(["jarvis-old-cache"]);
  const cache = {
    async addAll(paths) {
      for (const path of paths) stored.set(new URL(path, "https://demo.test/Jarvis/sw.js").href, new Response("pre-cached"));
    },
    async match(request) { return stored.get(request.url)?.clone() ?? undefined; },
    async put(request, response) { stored.set(request.url, response.clone()); }
  };
  const caches = {
    async open(name) { cacheNames.add(name); return cache; },
    async keys() { return [...cacheNames]; },
    async delete(name) { return cacheNames.delete(name); },
    async match(request) {
      for (const value of stored.entries()) if (value[0] === request.url) return value[1].clone();
      return undefined;
    }
  };
  let networkCalls = 0;
  const self = {
    location: { origin: "https://demo.test" },
    clients: { async claim() {} },
    skipWaiting() {},
    addEventListener(name, callback) { handlers[name] = callback; }
  };
  const networkFetch = async () => {
    networkCalls++;
    return new Response("network response", { status: 200 });
  };
  vm.runInNewContext(sw, { self, caches, fetch: networkFetch, URL, Promise, Response });
  const installWaits = [];
  handlers.install({ waitUntil(promise) { installWaits.push(promise); } });
  await Promise.all(installWaits);
  assert.ok(stored.has("https://demo.test/Jarvis/"), "app entry is precached");
  const activateWaits = [];
  handlers.activate({ waitUntil(promise) { activateWaits.push(promise); } });
  await Promise.all(activateWaits);
  assert.ok(!cacheNames.has("jarvis-old-cache"), "old Jarvis cache is cleaned up");

  let responsePromise;
  handlers.fetch({
    request: { method: "GET", url: "https://demo.test/Jarvis/", mode: "navigate" },
    respondWith(promise) { responsePromise = promise; }
  });
  const offlineResponse = await responsePromise;
  assert.equal(await offlineResponse.text(), "pre-cached", "cached app shell serves offline");
  assert.equal(networkCalls, 0, "offline navigation does not hit network");

  let crossOriginIntercepted = false;
  handlers.fetch({
    request: { method: "GET", url: "https://cdn.example/model.bin", mode: "cors" },
    respondWith() { crossOriginIntercepted = true; }
  });
  assert.equal(crossOriginIntercepted, false, "cross-origin model traffic is not intercepted");

  let postIntercepted = false;
  handlers.fetch({
    request: { method: "POST", url: "https://demo.test/Jarvis/api", mode: "cors" },
    respondWith() { postIntercepted = true; }
  });
  assert.equal(postIntercepted, false, "POST requests are not intercepted");
}

for (let cycle = 1; cycle <= 4; cycle++) {
  for (let repetition = 1; repetition <= 5; repetition++) {
    await simulateServiceWorker();
  }
}
console.log("Jarvis PWA smoke simulation passed: 20 independent service-worker cycles, plus static app/manifest/script checks.");
