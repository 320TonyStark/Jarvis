import { timingSafeEqual } from "node:crypto";

export const STUDIOS = ["Direction", "Engineering", "Worldbuilding", "Art", "Gameplay", "AI", "Audio", "Economy", "QA", "Performance"];
export const MAX_FILES = 12;
export const MAX_PATH = 120;
export const MAX_FILE_BYTES = 40000;
export const MAX_TOTAL_BYTES = 120000;

const SAFE_PATH = /^[a-zA-Z0-9][a-zA-Z0-9._/-]*$/;

/** Resolve the only permitted inference route: Ollama on this same machine. */
export function resolveLocalOllamaConfig(env = process.env) {
  const provider = String(env.AI_PROVIDER || "ollama").toLowerCase();
  if (provider !== "ollama") {
    throw new Error("The $0-only policy permits local Ollama only; hosted AI providers are disabled.");
  }
  const rawBase = env.AI_BASE_URL || "http://127.0.0.1:11434";
  let parsed;
  try { parsed = new URL(rawBase); }
  catch { throw new Error("AI_BASE_URL must be a valid local Ollama URL."); }
  const localHosts = new Set(["localhost", "127.0.0.1", "::1", "[::1]"]);
  if (parsed.protocol !== "http:" || !localHosts.has(parsed.hostname) ||
      parsed.username || parsed.password || parsed.search || parsed.hash ||
      (parsed.pathname !== "/" && parsed.pathname !== "")) {
    throw new Error("AI_BASE_URL must point to local loopback Ollama; remote inference is blocked by the $0-only policy.");
  }
  const model = String(env.AI_MODEL || "qwen2.5-coder:7b").trim();
  if (!model || model.length > 128) throw new Error("AI_MODEL must be 1–128 characters.");
  return { provider: "ollama", base: parsed.origin, model };
}

export function validateProjectPackage(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return { ok: false, error: "The AI response must be a JSON object." };
  if (typeof value.summary !== "string" || !value.summary.trim() || value.summary.length > 5000) return { ok: false, error: "Project summary must contain 1–5,000 characters." };
  if (!Array.isArray(value.files) || value.files.length < 1 || value.files.length > MAX_FILES) return { ok: false, error: "The project must contain between 1 and 12 files." };
  const seen = new Set(), files = [];
  let totalBytes = 0;
  for (const item of value.files) {
    if (!item || typeof item !== "object" || typeof item.path !== "string" || typeof item.content !== "string") return { ok: false, error: "Every file needs a string path and string content." };
    const path = item.path;
    if (path.length < 1 || path.length > MAX_PATH || !SAFE_PATH.test(path) || path.startsWith("/") || path.includes("\\") || path.split("/").some(part => !part || part === "." || part === "..")) {
      return { ok: false, error: "A file path is unsafe or invalid: " + path.slice(0, 80) };
    }
    if (seen.has(path)) return { ok: false, error: "Duplicate file path: " + path };
    seen.add(path);
    const bytes = Buffer.byteLength(item.content, "utf8");
    if (bytes > MAX_FILE_BYTES) return { ok: false, error: "File exceeds the 40 KB limit: " + path };
    totalBytes += bytes;
    if (totalBytes > MAX_TOTAL_BYTES) return { ok: false, error: "Project exceeds the 120 KB total file limit." };
    files.push({ path, content: item.content, size_bytes: bytes });
  }
  return { ok: true, package: { summary: value.summary.trim(), files, total_bytes: totalBytes } };
}

export function parseProjectPackage(raw) {
  if (typeof raw !== "string") return { ok: false, error: "The AI did not return text." };
  let source = raw.trim();
  const fenced = source.match(/^```(?:json)?\s*([\s\S]*?)\s*```$/i);
  if (fenced) source = fenced[1].trim();
  let parsed;
  try { parsed = JSON.parse(source); } catch { return { ok: false, error: "The AI response was not valid project JSON." }; }
  return validateProjectPackage(parsed);
}

export function safeEqualText(left, right) {
  if (typeof left !== "string" || typeof right !== "string") return false;
  const a = Buffer.from(left, "utf8"), b = Buffer.from(right, "utf8");
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

