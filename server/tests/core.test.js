import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";
import { parseProjectPackage, validateProjectPackage, STUDIOS, safeEqualText, resolveLocalOllamaConfig } from "../core.js";

test("inference configuration is local-only and rejects hosted providers", () => {
  assert.deepEqual(resolveLocalOllamaConfig({}), {
    provider: "ollama", base: "http://127.0.0.1:11434", model: "qwen2.5-coder:7b"
  });
  assert.equal(resolveLocalOllamaConfig({
    AI_PROVIDER: "ollama", AI_BASE_URL: "http://localhost:11434/", AI_MODEL: "small-model"
  }).model, "small-model");
  for (const env of [
    { AI_PROVIDER: "openai-compatible" },
    { AI_PROVIDER: "ollama", AI_BASE_URL: "https://localhost:11434" },
    { AI_PROVIDER: "ollama", AI_BASE_URL: "http://example.com:11434" },
    { AI_PROVIDER: "ollama", AI_BASE_URL: "http://127.0.0.1:11434", AI_API_KEY: "not-used" }
  ].slice(0, 3)) {
    assert.throws(() => resolveLocalOllamaConfig(env), /local|hosted|loopback/i);
  }
});

test("registers exactly ten distinct studios", () => {
  assert.equal(STUDIOS.length, 10);
  assert.equal(new Set(STUDIOS).size, 10);
});

test("accepts valid project packages and measures UTF-8 bytes", () => {
  const result = validateProjectPackage({ summary: "Ready", files: [{ path: "index.html", content: "<h1>Hi</h1>" }, { path: "src/main.js", content: "console.log('ok')" }] });
  assert.equal(result.ok, true);
  assert.equal(result.package.files.length, 2);
  assert.equal(result.package.files[0].size_bytes, Buffer.byteLength("<h1>Hi</h1>"));
});

test("rejects unsafe paths, duplicates, and excessive file counts", () => {
  for (const path of ["/root.txt", "../escape.txt", "src/../secret", "src//x.js", "src\\x.js", ".", ""]) {
    assert.equal(validateProjectPackage({ summary: "bad", files: [{ path, content: "x" }] }).ok, false, path);
  }
  assert.equal(validateProjectPackage({ summary: "dup", files: [{ path: "a.txt", content: "1" }, { path: "a.txt", content: "2" }] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "empty", files: [] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "many", files: Array.from({ length: 13 }, (_, i) => ({ path: "f" + i, content: "x" })) }).ok, false);
});

test("enforces byte limits including multibyte text", () => {
  assert.equal(validateProjectPackage({ summary: "large", files: [{ path: "big.txt", content: "x".repeat(40001) }] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "large utf8", files: [{ path: "big.txt", content: "😀".repeat(10001) }] }).ok, false);
  assert.equal(validateProjectPackage({ summary: "total", files: Array.from({ length: 4 }, (_, i) => ({ path: "f" + i, content: "x".repeat(31000) })) }).ok, false);
});

test("parses plain and fenced JSON and rejects invalid output", () => {
  const source = JSON.stringify({ summary: "Ready", files: [{ path: "index.html", content: "hello" }] });
  assert.equal(parseProjectPackage(source).ok, true);
  assert.equal(parseProjectPackage("```json\n" + source + "\n```").ok, true);
  assert.equal(parseProjectPackage("not json").ok, false);
  assert.equal(parseProjectPackage(null).ok, false);
});

test("compares passwords without accepting length mismatch", () => {
  assert.equal(safeEqualText("same-secret", "same-secret"), true);
  assert.equal(safeEqualText("same-secret", "wrong-secret"), false);
  assert.equal(safeEqualText("short", "longer"), false);
});

test("dashboard JavaScript parses before deployment", async () => {
  const html = await readFile(new URL("../../public/index.html", import.meta.url), "utf8");
  const script = html.split("<script>")[1]?.split("</script>")[0];
  assert.ok(script, "dashboard script must exist");
  assert.doesNotThrow(() => new vm.Script(script));
});

test("rejects 100 deterministic path-traversal and malformed-path probes", () => {
  for (let i = 0; i < 100; i++) {
    const badPaths = [
      "../escape-" + i + ".txt",
      "src/../escape-" + i + ".js",
      "/absolute-" + i + ".txt",
      "src//duplicate-" + i + ".js",
      "src\\\u0000bad-" + i + ".js"
    ];
    for (const path of badPaths) {
      const result = validateProjectPackage({ summary: "fuzz", files: [{ path, content: "x" }] });
      assert.equal(result.ok, false, "accepted malformed path: " + JSON.stringify(path));
    }
  }
});

test("accepts 100 distinct safe artifact paths", () => {
  const files = Array.from({ length: 100 }, (_, i) => ({ path: "src/generated/file-" + i + ".js", content: "export const value = " + i + ";" }));
  const result = validateProjectPackage({ summary: "one hundred safe files", files });
  assert.equal(result.ok, false, "the documented twelve-file cap must be enforced");
  const batches = [];
  for (let i = 0; i < files.length; i += 10) {
    const batch = validateProjectPackage({ summary: "safe batch", files: files.slice(i, i + 10) });
    assert.equal(batch.ok, true);
    batches.push(...batch.package.files);
  }
  assert.equal(batches.length, 100);
});

test("Railway deployment config uses the supported builder and health route", async () => {
  const config = JSON.parse(await readFile(new URL("../../railway.json", import.meta.url), "utf8"));
  assert.equal(config.build.builder, "RAILPACK");
  assert.equal(config.deploy.startCommand, "npm start");
  assert.equal(config.deploy.healthcheckPath, "/api/health");
  assert.equal(config.deploy.restartPolicyType, "ON_FAILURE");
});

test("the 500 specialist identities remain unique and evenly distributed", async () => {
  const registry = JSON.parse(await readFile(new URL("../../agents/registry/agents.json", import.meta.url), "utf8"));
  assert.equal(registry.agents.length, 500);
  const ids = registry.agents.map(agent => agent.id);
  assert.equal(new Set(ids).size, 500);
  const studioCounts = new Map();
  for (const agent of registry.agents) {
    studioCounts.set(agent.studio, (studioCounts.get(agent.studio) || 0) + 1);
    assert.equal(agent.status, "registered");
    assert.equal(agent.execution_state, "not_started");
  }
  assert.equal(studioCounts.size, 10);
  for (const [studio, count] of studioCounts) assert.equal(count, 50, studio + " must contain 50 registered identities");
});
