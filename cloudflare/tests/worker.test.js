import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";
import { parseProjectPackage, validateProjectPackage } from "../src/artifacts.js";

const password = "a-long-test-password-12345";
function request(path, options = {}, auth = true) {
  const headers = new Headers(options.headers || {});
  if (auth) headers.set("authorization", "Basic " + btoa("jarvis:" + password));
  return new Request("https://jarvis.test" + path, { ...options, headers });
}
const env = { ADMIN_PASSWORD: password, DB: {}, AI: {} };

test("fails closed without the password secret", async () => {
  assert.equal((await worker.fetch(new Request("https://jarvis.test/"), {})).status, 503);
});
test("requires authentication", async () => {
  const response = await worker.fetch(request("/api/health", {}, false), env);
  assert.equal(response.status, 401);
  assert.match(response.headers.get("www-authenticate"), /Basic/);
});
test("rejects an incorrect password", async () => {
  const req = new Request("https://jarvis.test/api/health", { headers: { authorization: "Basic " + btoa("jarvis:wrong-password") } });
  assert.equal((await worker.fetch(req, env)).status, 401);
});
test("health endpoint reports validated file capability", async () => {
  const response = await worker.fetch(request("/api/health"), env), body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.ok, true);
  assert.equal(body.deliverables, "validated-project-files");
});
test("rejects unsupported HTTP methods", async () => {
  const req = new Request("https://jarvis.test/api/health", { method: "DELETE", headers: { authorization: "Basic " + btoa("jarvis:" + password) } });
  assert.equal((await worker.fetch(req, env)).status, 405);
});
test("accepts valid multi-file packages and measures UTF-8 bytes", () => {
  const result = validateProjectPackage({ summary: "Playable prototype", files: [{ path: "index.html", content: "<h1>Hello</h1>" }, { path: "src/main.js", content: "console.log('hi')" }] });
  assert.equal(result.ok, true);
  assert.equal(result.package.files.length, 2);
  assert.equal(result.package.files[0].size_bytes, new TextEncoder().encode("<h1>Hello</h1>").length);
});
test("rejects duplicate paths, empty packages, and too many files", () => {
  assert.equal(validateProjectPackage({ summary: "dup", files: [{ path: "index.html", content: "a" }, { path: "index.html", content: "b" }] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "empty", files: [] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "too many", files: Array.from({ length: 13 }, (_, i) => ({ path: "f" + i + ".txt", content: "x" })) }).ok, false);
});
test("enforces per-file and total byte limits", () => {
  assert.equal(validateProjectPackage({ summary: "big", files: [{ path: "big.txt", content: "x".repeat(40001) }] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "total", files: Array.from({ length: 4 }, (_, i) => ({ path: "f" + i + ".txt", content: "x".repeat(31000) })) }).ok, false);
});
test("parses plain and fenced JSON and rejects malformed output", () => {
  const source = JSON.stringify({ summary: "Ready", files: [{ path: "index.html", content: "<p>Ready</p>" }] });
  assert.equal(parseProjectPackage(source).ok, true);
  assert.equal(parseProjectPackage("```json\n" + source + "\n```").ok, true);
  assert.equal(parseProjectPackage("not json").ok, false);
  assert.equal(parseProjectPackage(null).ok, false);
});
