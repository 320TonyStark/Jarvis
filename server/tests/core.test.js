import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";
import { parseProjectPackage, validateProjectPackage, STUDIOS, safeEqualText } from "../core.js";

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
