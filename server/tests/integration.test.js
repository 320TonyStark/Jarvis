import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { Pool } from "pg";
import { readFile } from "node:fs/promises";

function listen(server) {
  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      server.removeListener("error", reject);
      resolve(server.address().port);
    });
  });
}
function waitForExit(child) {
  return new Promise(resolve => child.once("exit", (code, signal) => resolve({ code, signal })));
}
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

test("HTTP runtime, auth, PostgreSQL persistence, AI task and artifact flow", { timeout: 45000 }, async t => {
  assert.ok(process.env.DATABASE_URL, "DATABASE_URL must be set by the integration-test environment");
  const pool = new Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.PGSSLMODE === "disable" ? false : undefined });
  const schema = await readFile(new URL("../../db/schema.sql", import.meta.url), "utf8");
  await pool.query(schema);

  const modelPackage = {
    summary: "Integration test artifact package.",
    files: [
      { path: "index.html", content: "<h1>Jarvis integration</h1>" },
      { path: "src/main.js", content: "console.log('integration');" }
    ]
  };
  const aiStub = createServer(async (req, res) => {
    for await (const _chunk of req) {}
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify({ choices: [{ message: { content: JSON.stringify(modelPackage) } }] }));
  });
  const aiPort = await listen(aiStub);
  const appPort = await listen(createServer());
  const portProbe = appPort;
  const appProbe = (await import("node:net")).connect(portProbe, "127.0.0.1");
  await once(appProbe, "connect");
  appProbe.destroy();

  const adminPassword = process.env.ADMIN_PASSWORD || "integration-admin-password-123";
  const app = spawn(process.execPath, ["server/index.js"], {
    cwd: process.cwd(),
    env: {
      ...process.env,
      PORT: String(portProbe),
      HOST: "127.0.0.1",
      ADMIN_PASSWORD: adminPassword,
      AI_PROVIDER: "openai-compatible",
      AI_BASE_URL: "http://127.0.0.1:" + aiPort + "/v1",
      AI_MODEL: "test-model",
      PGSSLMODE: process.env.PGSSLMODE || "disable"
    },
    stdio: ["ignore", "pipe", "pipe"]
  });
  let logs = "";
  app.stdout.on("data", chunk => { logs += chunk.toString(); });
  app.stderr.on("data", chunk => { logs += chunk.toString(); });
  const exitPromise = waitForExit(app);
  const base = "http://127.0.0.1:" + portProbe;
  const auth = "Basic " + Buffer.from("jarvis:" + adminPassword).toString("base64");
  const headers = { authorization: auth, "content-type": "application/json" };
  let taskId;

  try {
    let healthy = false;
    for (let i = 0; i < 60; i++) {
      if (app.exitCode !== null) break;
      try {
        const response = await fetch(base + "/api/health");
        if (response.ok) { healthy = true; break; }
      } catch {}
      await delay(250);
    }
    assert.equal(healthy, true, "server failed to become healthy. Logs: " + logs);

    const unauthorized = await fetch(base + "/api/tasks");
    assert.equal(unauthorized.status, 401);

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

    const run = await fetch(base + "/api/tasks/" + taskId + "/run", { method: "POST", headers });
    assert.equal(run.status, 200, await run.text());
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

    const health = await fetch(base + "/api/health");
    assert.equal((await health.json()).database, "connected");
  } finally {
    if (taskId) await pool.query("DELETE FROM tasks WHERE id = $1", [taskId]);
    app.kill("SIGTERM");
    await Promise.race([exitPromise, delay(5000)]);
    aiStub.close();
    await pool.end();
  }
});
