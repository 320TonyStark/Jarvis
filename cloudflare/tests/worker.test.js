import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";
import worker from "../src/index.js";
import { parseProjectPackage, validateProjectPackage } from "../src/artifacts.js";

const password = "a-long-test-password-12345";
function request(path, options = {}, auth = true) {
  const headers = new Headers(options.headers || {});
  if (auth) headers.set("authorization", "Basic " + btoa("jarvis:" + password));
  return new Request("https://jarvis.test" + path, { ...options, headers });
}
const env = { ADMIN_PASSWORD: password, DB: {}, AI: {} };

class MemoryStatement {
  constructor(db, sql) { this.db = db; this.sql = sql; this.values = []; }
  bind(...values) { this.values = values; return this; }
  async run() {
    const v = this.values, task = this.db.task;
    if (this.sql.includes("UPDATE tasks SET status = 'running'")) {
      if (task && task.id === v[1] && task.status === "queued") { task.status = "running"; return { meta: { changes: 1 } }; }
      return { meta: { changes: 0 } };
    }
    if (this.sql.includes("INSERT INTO artifacts")) {
      this.db.artifacts.push({ id: v[0], task_id: v[1], path: v[2], content: v[3], size_bytes: v[4], created_at: v[5] });
      return { meta: { changes: 1 } };
    }
    if (this.sql.includes("UPDATE tasks SET status = 'completed'")) {
      task.status = "completed"; task.result = v[0]; task.error = null;
      return { meta: { changes: 1 } };
    }
    if (this.sql.includes("UPDATE tasks SET status = 'failed'")) {
      task.status = "failed"; task.error = v[0];
      return { meta: { changes: 1 } };
    }
    return { meta: { changes: 0 } };
  }
  async first() {
    const v = this.values;
    if (this.sql.includes("SELECT title, studio, brief FROM tasks")) return this.db.task;
    if (this.sql.includes("SELECT status FROM tasks")) return this.db.task ? { status: this.db.task.status } : null;
    if (this.sql.includes("SELECT id FROM tasks")) return this.db.task?.id === v[0] ? { id: v[0] } : null;
    if (this.sql.includes("FROM artifacts WHERE id =")) return this.db.artifacts.find(item => item.id === v[0]) || null;
    return null;
  }
  async all() {
    if (this.sql.includes("FROM artifacts WHERE task_id =")) return { results: this.db.artifacts.filter(item => item.task_id === this.values[0]).map(({ id, path, size_bytes, created_at }) => ({ id, path, size_bytes, created_at })) };
    return { results: [] };
  }
}
class MemoryDB {
  constructor() {
    this.task = { id: "11111111-1111-4111-8111-111111111111", title: "Tiny prototype", studio: "Gameplay", brief: "Create a tiny browser game.", status: "queued" };
    this.artifacts = [];
  }
  prepare(sql) { return new MemoryStatement(this, sql); }
  async batch(statements) { const results = []; for (const statement of statements) results.push(await statement.run()); return results; }
}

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
test("rejects malformed paths, duplicate paths, and invalid file counts", () => {
  for (const path of ["/absolute.txt", "src//main.js", "."]) {
    assert.equal(validateProjectPackage({ summary: "bad path", files: [{ path, content: "x" }] }).ok, false, path);
  }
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
test("runs a task, validates the model package, and persists each file", async () => {
  const db = new MemoryDB();
  const ai = { run: async () => ({ response: JSON.stringify({ summary: "A tiny playable starter.", files: [
    { path: "index.html", content: "<canvas></canvas>" },
    { path: "src/main.js", content: "console.log('starter')" }
  ] }) }) };
  const response = await worker.fetch(request("/api/tasks/" + db.task.id + "/run", { method: "POST" }), { ADMIN_PASSWORD: password, DB: db, AI: ai });
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.status, "completed");
  assert.equal(body.artifact_count, 2);
  assert.equal(db.task.status, "completed");
  assert.deepEqual(db.artifacts.map(file => file.path), ["index.html", "src/main.js"]);
});
test("rejects malformed model output without storing partial files", async () => {
  const db = new MemoryDB();
  const ai = { run: async () => ({ response: "not a valid project package" }) };
  const response = await worker.fetch(request("/api/tasks/" + db.task.id + "/run", { method: "POST" }), { ADMIN_PASSWORD: password, DB: db, AI: ai });
  const body = await response.json();
  assert.equal(response.status, 422);
  assert.equal(body.status, "failed");
  assert.equal(db.task.status, "failed");
  assert.equal(db.artifacts.length, 0);
});
test("lists saved files and retrieves their contents through the artifact endpoint", async () => {
  const db = new MemoryDB();
  db.task.status = "completed";
  db.artifacts.push({ id: "22222222-2222-4222-8222-222222222222", task_id: db.task.id, path: "index.html", content: "<h1>Stored</h1>", size_bytes: 15, created_at: "2026-12-20T00:00:00.000Z" });
  const runtime = { ADMIN_PASSWORD: password, DB: db, AI: {} };
  const listResponse = await worker.fetch(request("/api/tasks/" + db.task.id + "/artifacts"), runtime);
  const list = await listResponse.json();
  assert.equal(listResponse.status, 200);
  assert.equal(list.artifacts.length, 1);
  const fileResponse = await worker.fetch(request("/api/artifacts/" + list.artifacts[0].id), runtime);
  const file = await fileResponse.json();
  assert.equal(fileResponse.status, 200);
  assert.equal(file.artifact.content, "<h1>Stored</h1>");
});

test("dashboard inline JavaScript parses before deployment", async () => {
  const html = await readFile(new URL("../../public/index.html", import.meta.url), "utf8");
  const scripts = [...html.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)];
  assert.equal(scripts.length, 1, "expected exactly one dashboard script");
  assert.doesNotThrow(() => new vm.Script(scripts[0][1]), "dashboard script must be syntactically valid");
});
