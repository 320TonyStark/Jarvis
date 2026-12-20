import test from "node:test";
import assert from "node:assert/strict";
import { Pool } from "pg";
import { createApp, initializeDatabase } from "../index.js";

test("HTTP API auth, validation, concurrency, restart durability, and recovery", { timeout: 30000 }, async t => {
  assert.ok(process.env.DATABASE_URL, "DATABASE_URL is required for integration tests");
  process.env.ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || "integration-admin-password-123";
  const pool = new Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.PGSSLMODE === "disable" ? false : undefined });
  let app;
  const taskIds = [];
  t.after(async () => {
    if (taskIds.length) await pool.query("DELETE FROM tasks WHERE id = ANY($1::uuid[])", [taskIds]);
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
  let nextModelOutput = packageText;
  let nextModelError = null;
  const modelRunner = async () => {
    modelCalls++;
    await new Promise(resolve => setTimeout(resolve, 120));
    if (nextModelError) {
      const error = nextModelError;
      nextModelError = null;
      throw error;
    }
    const output = nextModelOutput;
    nextModelOutput = packageText;
    return output;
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
  assert.equal((await fetch(base + "/api/tasks")).status, 401);

  const invalid = await fetch(base + "/api/tasks", {
    method: "POST", headers,
    body: JSON.stringify({ title: "Invalid", studio: "Unknown", brief: "Should be rejected." })
  });
  assert.equal(invalid.status, 400);

  async function createTask(title) {
    const response = await fetch(base + "/api/tasks", {
      method: "POST", headers,
      body: JSON.stringify({ title, studio: "Gameplay", brief: "Create a tiny test project." })
    });
    assert.equal(response.status, 201);
    const task = await response.json();
    taskIds.push(task.id);
    return task;
  }
  const unicodeBrief = "😀".repeat(3000);
  const unicodeResponse = await fetch(base + "/api/tasks", {
    method: "POST", headers,
    body: JSON.stringify({ title: "Unicode request boundary", studio: "QA", brief: unicodeBrief })
  });
  assert.equal(unicodeResponse.status, 201, "valid 6,000 UTF-16-unit Unicode briefs must fit the request body limit");
  const unicodeTask = await unicodeResponse.json();
  taskIds.push(unicodeTask.id);
  const storedUnicode = await pool.query("SELECT char_length(brief) AS chars FROM tasks WHERE id = $1", [unicodeTask.id]);
  assert.equal(storedUnicode.rows[0].chars, 3000);

  const invalidArtifactId = await fetch(base + "/api/artifacts/not-a-uuid", { headers });
  assert.equal(invalidArtifactId.status, 404, "malformed IDs should not reach PostgreSQL UUID casts");

  const first = await createTask("Integration test primary");
  const second = await createTask("Integration test queued under load");

  const crossSiteForm = await fetch(base + "/api/tasks/" + first.id + "/run", {
    method: "POST",
    headers: { authorization: auth, "content-type": "application/x-www-form-urlencoded" },
    body: "confirm=yes"
  });
  assert.equal(crossSiteForm.status, 415);

  const competingRuns = await Promise.all([
    fetch(base + "/api/tasks/" + first.id + "/run", { method: "POST", headers }),
    fetch(base + "/api/tasks/" + first.id + "/run", { method: "POST", headers }),
    fetch(base + "/api/tasks/" + second.id + "/run", { method: "POST", headers })
  ]);
  const statuses = competingRuns.map(response => response.status).sort((a, b) => a - b);
  assert.deepEqual(statuses, [200, 409, 429]);
  const runBody = await competingRuns.find(response => response.status === 200).json();
  assert.equal(runBody.status, "completed");
  assert.equal(runBody.artifact_count, 2);
  assert.equal(modelCalls, 1, "only one model call may run concurrently");
  const completedId = competingRuns[2].status === 200 ? second.id : first.id;
  const queuedId = completedId === first.id ? second.id : first.id;
  const queued = await pool.query("SELECT status FROM tasks WHERE id = $1", [queuedId]);
  assert.equal(queued.rows[0].status, "queued", "backpressure must return the unstarted task to the queue");

  const filesResponse = await fetch(base + "/api/tasks/" + completedId + "/artifacts", { headers });
  assert.equal(filesResponse.status, 200);
  const files = await filesResponse.json();
  assert.equal(files.artifacts.length, 2);
  const artifactResponse = await fetch(base + "/api/artifacts/" + files.artifacts[0].id, { headers });
  assert.equal(artifactResponse.status, 200);
  const artifact = await artifactResponse.json();

  const listed = await fetch(base + "/api/tasks", { headers });
  assert.equal(listed.status, 200);
  assert.ok((await listed.json()).tasks.some(item => item.id === completedId));

  await new Promise(resolve => app.close(resolve));
  base = await startApp();
  const afterRestart = await fetch(base + "/api/tasks", { headers });
  assert.equal(afterRestart.status, 200);
  assert.ok((await afterRestart.json()).tasks.some(item => item.id === completedId), "task must survive an app restart");
  const afterRestartFile = await fetch(base + "/api/artifacts/" + files.artifacts[0].id, { headers });
  assert.equal(afterRestartFile.status, 200);
  assert.equal((await afterRestartFile.json()).artifact.content, artifact.artifact.content);

  await pool.query("UPDATE tasks SET status = 'running', updated_at = NOW() - INTERVAL '5 seconds' WHERE id = $1", [queuedId]);
  await initializeDatabase(pool);
  const recovered = await pool.query("SELECT status, error FROM tasks WHERE id = $1", [queuedId]);
  assert.equal(recovered.rows[0].status, "queued", "stale running task should be recovered after restart");
  assert.match(recovered.rows[0].error, /Recovered after interrupted single-instance worker run/);

  const invalidOutputTask = await createTask("Invalid AI package retry");
  nextModelOutput = "not valid project JSON";
  const rejectedRun = await fetch(base + "/api/tasks/" + invalidOutputTask.id + "/run", { method: "POST", headers });
  assert.equal(rejectedRun.status, 422);
  const rejectedArtifacts = await fetch(base + "/api/tasks/" + invalidOutputTask.id + "/artifacts", { headers });
  assert.equal((await rejectedArtifacts.json()).artifacts.length, 0, "invalid output must not save partial artifacts");
  const rejectedState = await pool.query("SELECT status, result FROM tasks WHERE id = $1", [invalidOutputTask.id]);
  assert.equal(rejectedState.rows[0].status, "failed");
  assert.match(rejectedState.rows[0].result, /validation/);

  const retry = await fetch(base + "/api/tasks/" + invalidOutputTask.id + "/retry", { method: "POST", headers });
  assert.equal(retry.status, 200);
  const clearedFailure = await pool.query("SELECT result, completed_at FROM tasks WHERE id = $1", [invalidOutputTask.id]);
  assert.equal(clearedFailure.rows[0].result, null, "retry must clear the previous failed output");
  assert.equal(clearedFailure.rows[0].completed_at, null);
  const retriedRun = await fetch(base + "/api/tasks/" + invalidOutputTask.id + "/run", { method: "POST", headers });
  assert.equal(retriedRun.status, 200);
  assert.equal((await retriedRun.json()).artifact_count, 2);

  const providerErrorTask = await createTask("Provider outage retry");
  nextModelError = new Error("simulated provider outage");
  const failedProviderRun = await fetch(base + "/api/tasks/" + providerErrorTask.id + "/run", { method: "POST", headers });
  assert.equal(failedProviderRun.status, 502);
  const retryProvider = await fetch(base + "/api/tasks/" + providerErrorTask.id + "/retry", { method: "POST", headers });
  assert.equal(retryProvider.status, 200);
  const recoveredProviderRun = await fetch(base + "/api/tasks/" + providerErrorTask.id + "/run", { method: "POST", headers });
  assert.equal(recoveredProviderRun.status, 200);
  assert.equal((await recoveredProviderRun.json()).status, "completed");
});
