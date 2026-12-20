import test from "node:test";
import assert from "node:assert/strict";
import { Pool } from "pg";
import { createApp, initializeDatabase } from "../index.js";

test("HTTP API authenticates, persists tasks, runs a model result, and serves artifacts", { timeout: 30000 }, async t => {
  assert.ok(process.env.DATABASE_URL, "DATABASE_URL is required for integration tests");
  process.env.ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || "integration-admin-password-123";
  const pool = new Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.PGSSLMODE === "disable" ? false : undefined });
  await initializeDatabase(pool);
  const packageText = JSON.stringify({
    summary: "Integration test artifact package.",
    files: [
      { path: "index.html", content: "<h1>Jarvis integration</h1>" },
      { path: "src/main.js", content: "console.log('integration');" }
    ]
  });
  const app = createApp(pool, { modelRunner: async () => packageText });
  await new Promise((resolve, reject) => {
    app.once("error", reject);
    app.listen(0, "127.0.0.1", resolve);
  });
  const base = "http://127.0.0.1:" + app.address().port;
  const auth = "Basic " + Buffer.from("jarvis:" + process.env.ADMIN_PASSWORD).toString("base64");
  const headers = { authorization: auth, "content-type": "application/json" };
  let taskId;
  t.after(async () => {
    if (taskId) await pool.query("DELETE FROM tasks WHERE id = $1", [taskId]);
    await new Promise(resolve => app.close(resolve));
    await pool.end();
  });

  const health = await fetch(base + "/api/health");
  assert.equal(health.status, 200);
  assert.equal((await health.json()).database, "connected");

  const unauthorized = await fetch(base + "/api/tasks");
  assert.equal(unauthorized.status, 401);

  const invalid = await fetch(base + "/api/tasks", {
    method: "POST", headers,
    body: JSON.stringify({ title: "Invalid", studio: "Unknown", brief: "Should be rejected." })
  });
  assert.equal(invalid.status, 400);

  const created = await fetch(base + "/api/tasks", {
    method: "POST", headers,
    body: JSON.stringify({ title: "Integration test", studio: "Gameplay", brief: "Create a tiny test project." })
  });
  assert.equal(created.status, 201);
  const task = await created.json();
  taskId = task.id;
  assert.equal(task.status, "queued");

  const listed = await fetch(base + "/api/tasks", { headers });
  assert.equal(listed.status, 200);
  assert.ok((await listed.json()).tasks.some(item => item.id === taskId));

  const crossSiteForm = await fetch(base + "/api/tasks/" + taskId + "/run", { method: "POST", headers: { authorization: auth, "content-type": "application/x-www-form-urlencoded" }, body: "confirm=yes" });
  assert.equal(crossSiteForm.status, 415);

  const run = await fetch(base + "/api/tasks/" + taskId + "/run", { method: "POST", headers });
  assert.equal(run.status, 200);
  const runBody = await run.json();
  assert.equal(runBody.status, "completed");
  assert.equal(runBody.artifact_count, 2);

  const filesResponse = await fetch(base + "/api/tasks/" + taskId + "/artifacts", { headers });
  assert.equal(filesResponse.status, 200);
  const files = await filesResponse.json();
  assert.equal(files.artifacts.length, 2);

  const artifactResponse = await fetch(base + "/api/artifacts/" + files.artifacts[0].id, { headers });
  assert.equal(artifactResponse.status, 200);
  const artifact = await artifactResponse.json();
  assert.ok(artifact.artifact.content.length > 0);
});
