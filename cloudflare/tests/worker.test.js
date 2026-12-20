import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

const password = "a-long-test-password-12345";
function request(path, options = {}, auth = true) {
  const headers = new Headers(options.headers || {});
  if (auth) headers.set("authorization", "Basic " + btoa("jarvis:" + password));
  return new Request("https://jarvis.test" + path, { ...options, headers });
}
const env = { ADMIN_PASSWORD: password, DB: {}, AI: {} };

test("does not expose the app when the password secret is missing", async () => {
  const response = await worker.fetch(new Request("https://jarvis.test/"), {});
  assert.equal(response.status, 503);
});

test("requires authentication", async () => {
  const response = await worker.fetch(request("/api/health", {}, false), env);
  assert.equal(response.status, 401);
  assert.match(response.headers.get("www-authenticate"), /Basic/);
});

test("rejects an incorrect password", async () => {
  const req = new Request("https://jarvis.test/api/health", {
    headers: { authorization: "Basic " + btoa("jarvis:wrong-password") }
  });
  const response = await worker.fetch(req, env);
  assert.equal(response.status, 401);
});

test("serves the authenticated health endpoint", async () => {
  const response = await worker.fetch(request("/api/health"), env);
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.ok, true);
  assert.equal(body.service, "Jarvis Cloud Workshop");
});

test("rejects unsupported HTTP methods", async () => {
  const response = await worker.fetch(new Request("https://jarvis.test/api/health", {
    method: "DELETE",
    headers: { authorization: "Basic " + btoa("jarvis:" + password) }
  }), env);
  assert.equal(response.status, 405);
});
