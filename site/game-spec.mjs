/**
 * Prompt-to-game design specification.
 * Describes requested systems as composable data, without choosing a genre template.
 * The runtime can consume supported parts and report the rest explicitly.
 */
const ACTIONS = [
  ["move", /\b(?:move|walk|run|travel|drive|steer|fly|swim|climb|jump|dash|sprint)\b/gi],
  ["interact", /\b(?:interact|talk|inspect|use|activate|open|operate|repair)\b/gi],
  ["build", /\b(?:build|construct|place|craft|design|farm|plant|harvest)\b/gi],
  ["combat", /\b(?:fight|attack|defend|shoot|throw|block|dodge|battle)\b/gi],
  ["investigate", /\b(?:investigate|search|examine|track|discover|solve|decode)\b/gi],
  ["navigate", /\b(?:explore|navigate|map|find|reach|escape|rescue|deliver)\b/gi],
  ["manage", /\b(?:manage|trade|buy|sell|hire|schedule|upgrade|budget)\b/gi],
  ["survive", /\b(?:survive|protect|endure|evade|hide|sneak|infiltrate)\b/gi]
];
const PERSPECTIVES = [
  ["first-person", /\b(?:first person|first-person|from my eyes|through the character's eyes)\b/],
  ["third-person", /\b(?:third person|third-person|over the shoulder|behind the character)\b/],
  ["top-down", /\b(?:top down|top-down|overhead|bird's eye)\b/],
  ["side-view", /\b(?:side view|side-on|side scrolling|side-scrolling)\b/],
  ["isometric", /\b(?:isometric|three quarter view|3d isometric)\b/]
];
const ENVIRONMENT_HINTS = [
  ["urban", /\b(?:city|town|street|suburb|skyscraper|village|neighborhood)\b/gi],
  ["natural", /\b(?:forest|jungle|mountain|island|ocean|river|desert|cave|wilderness)\b/gi],
  ["interior", /\b(?:house|building|office|school|hospital|station|castle|room|interior)\b/gi],
  ["space", /\b(?:space|planet|moon|orbital|spaceship|station|galaxy)\b/gi],
  ["underground", /\b(?:underground|sewer|mine|dungeon|cavern|subway)\b/gi]
];
const LIMITS = Object.freeze({ promptLength: 2000, maxTerms: 32, maxRequirements: 48 });
function cleanText(value) {
  return String(value ?? "").normalize("NFKC").replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim().slice(0, LIMITS.promptLength);
}
function uniqueMatches(text, expression) {
  return [...new Set(Array.from(text.matchAll(expression), match => match[0].toLowerCase()))].slice(0, LIMITS.maxTerms);
}
function extractGoal(text) {
  const patterns = [
    /\b(?:goal|objective|mission|task)\s*(?:is|:|to)?\s*([^.!?;]{3,180})/i,
    /\b(?:your job is to|you must|you need to|try to)\s+([^.!?;]{3,180})/i
  ];
  for (const pattern of patterns) { const match = text.match(pattern); if (match) return match[1].trim(); }
  return null;
}
function extractWorld(text) {
  const patterns = [
    /\b(?:set|taking place|takes place|located)\s+(?:in|on|inside|within|at)\s+([^.!?;]{3,100})/i,
    /\b(?:in|inside|within|throughout)\s+(?:a|an|the)\s+([a-z0-9][^.!?;]{2,75})/i
  ];
  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (match) return match[1].trim().replace(/\s+(?:where|while|and then|with the goal).*$/i, "");
  }
  return null;
}
function extractRequirements(text) {
  const clauses = text.split(/[,;.!?]|\b(?:and then|also|plus)\b/i).map(part => part.trim()).filter(part => part.length >= 5 && part.length <= 180);
  return [...new Set(clauses)].slice(0, LIMITS.maxRequirements);
}
function inferSystems(text) {
  return ACTIONS.map(([id, expression]) => ({ id, verbs: uniqueMatches(text, expression) })).filter(system => system.verbs.length);
}
function inferEnvironment(text) {
  return ENVIRONMENT_HINTS.map(([id, expression]) => ({ id, evidence: uniqueMatches(text, expression) })).filter(item => item.evidence.length);
}
function inferCamera(text) {
  const perspective = PERSPECTIVES.find(([, expression]) => expression.test(text))?.[0] ?? "unspecified";
  const motion = /\b(?:follow|tracking|orbit|free look|mouse look|camera follows)\b/i.test(text) ? "requested" : "unspecified";
  return { perspective, motion };
}
/** Convert a creative brief into deterministic, extensible design data. */
export function createGameSpec(description, options = {}) {
  const prompt = cleanText(description);
  const seed = Number.isSafeInteger(options.seed) ? options.seed >>> 0 : 0;
  const systems = inferSystems(prompt);
  const capabilities = options.capabilityRegistry && typeof options.capabilityRegistry === "object" ? options.capabilityRegistry : {};
  const unsupported = [...new Set(systems.map(system => system.id))].filter(id => capabilities[id] !== true);
  const goal = extractGoal(prompt);
  return {
    schemaVersion: 1,
    seed,
    source: { prompt },
    design: {
      world: { description: extractWorld(prompt), environment: inferEnvironment(prompt) },
      camera: inferCamera(prompt),
      systems,
      entities: [],
      interactions: systems.filter(system => ["interact", "combat", "build", "manage"].includes(system.id)).map(system => system.id),
      rules: { requirements: extractRequirements(prompt) },
      objectives: goal ? [{ description: goal, source: "explicit-prompt" }] : [],
      progression: /\b(?:level|upgrade|progress|unlock|chapter|quest)\b/i.test(prompt) ? "requested" : "unspecified",
      artDirection: { description: prompt },
      audioDirection: { description: null },
      levelStructure: { description: null }
    },
    validation: {
      status: prompt ? "needs-runtime-validation" : "invalid",
      errors: prompt ? [] : ["A non-empty game prompt is required."],
      unsupportedCapabilities: unsupported
    }
  };
}
export function validateGameSpec(spec) {
  const errors = [];
  if (!spec || typeof spec !== "object") errors.push("Specification must be an object.");
  else {
    if (spec.schemaVersion !== 1) errors.push("Unsupported game specification schema version.");
    if (!Number.isSafeInteger(spec.seed) || spec.seed < 0) errors.push("Seed must be a non-negative safe integer.");
    if (typeof spec.source?.prompt !== "string" || !spec.source.prompt.trim()) errors.push("Source prompt is missing.");
    if (!Array.isArray(spec.design?.systems)) errors.push("Design systems must be an array.");
    if (!Array.isArray(spec.design?.rules?.requirements)) errors.push("Requirements must be an array.");
    if (!Array.isArray(spec.validation?.unsupportedCapabilities)) errors.push("Unsupported capability report must be an array.");
    if (spec.validation?.status === "invalid") errors.push(...(Array.isArray(spec.validation.errors) ? spec.validation.errors : ["Specification is marked invalid."]));
  }
  return { valid: errors.length === 0, errors };
}
