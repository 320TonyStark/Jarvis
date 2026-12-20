import test from "node:test";
import assert from "node:assert/strict";
import { Pool } from "pg";
import { createApp, initializeDatabase } from "../index.js";

test("HTTP API auth, validation, concurrency, persistence, AI result, and artifacts", { timeout: 30000 }, async t => {
  assert.ok(process.env.DATABASE_URL, "DATABASE_URL is required for integration tests");
  process.env.ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || "integration-admin-password-123";
  const pool = new Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.PGSSLMODE === "disable" ? false : undefined });
  let app;
  let taskId;
  t.after(async () => {
    if (taskId) await pool.query("DELETE FROM tasks WHERE id = $1", [taskId]);
    if (app?.listening) await new Promise(resolve => app.close(resolve));
    await pool.end();
  });
  await initializeDatabase(pool);

  const packageText = JSON.stringify({
    summary: "Integration test artifact package.",
    files: [
      { path: "index.html", content: "<h1>Jarvis integration</h1>" },
      { path: "src/main.js", content: "console.log('integration');" }
    ]
  });
  let modelCalls = 0;
  const modelRunner = async () => {
    modelCalls++;
    await new Promise(resolve => setTimeout(resolve, 100));
    return packageText;
  };
  const startApp = async () => {
    app = createApp(pool, { modelRunner });
    await new Promise((resolve, reject) => {
      app.once("error", reject);
      app.listen(0, "127.0.0.1", resolve);
    });
    return "http://127.0.0.1:" + app.address().port;
  };
  let base = await startApp();
  const auth = "Basic " + Buffer.from("jarvis:" + process.env.ADMIN_PASSWORD).toString("base64");
  const headers = { authorization: auth, "content-type": "application/json" };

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

  const crossSiteForm = await fetch(base + "/api/tasks/" + taskId + "/run", {
    method: "POST",
    headers: { authorization: auth, "content-type": "application/x-www-form-urlencoded" },
    body: "confirm=yes"
  });
  assert.equal(crossSiteForm.status, 415);

  const competingRuns = await Promise.all([
    fetch(base + "/api/tasks/" + taskId + "/run", { method: "POST", headers }),
    fetch(base + "/api/tasks/" + taskId + "/run", { method: "POST", headers })
  ]);
  const statuses = competingRuns.map(response => response.status).sort((a, b) => a - b);
  assert.deepEqual(statuses, [200, 409], "only one concurrent request may claim a queued task");
  const runResponse = competingRuns.find(response => response.status === 200);
  const runBody = await runResponse.json();
  assert.equal(runBody.status, "completed");
  assert.equal(runBody.artifact_count, 2);
  assert.equal(modelCalls, 1, "the model must only be called once for a task");

  const filesResponse = await fetch(base + "/api/tasks/" + taskId + "/artifacts", { headers });
  assert.equal(filesResponse.status, 200);
  const files = await filesResponse.json();
  assert.equal(files.artifacts.length, 2);

  const artifactResponse = await fetch(base + "/api/artifacts/" + files.artifacts[0].id, { headers });
  assert.equal(artifactResponse.status, 200);
  const artifact = await artifactResponse.json();
  assert.ok(artifact.artifact.content.length > 0);

  await new Promise(resolve => app.close(resolve));
  base = await startApp();
  const afterRestart = await fetch(base + "/api/tasks", { headers });
  assert.equal(afterRestart.status, 200);
  assert.ok((await afterRestart.json()).tasks.some(item => item.id === taskId), "task must survive an app restart");

  const afterRestartFile = await fetch(base + "/api/artifacts/" + files.artifacts[0].id, { headers });
  assert.equal(afterRestartFile.status, 200);
  assert.equal((await afterRestartFile.json()).artifact.content, artifact.artifact.content);
});
