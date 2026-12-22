/**
 * Prompt-to-game design specification.
 * Describes requested systems as composable data, without choosing a genre template.
 * The runtime can consume supported parts and report the rest explicitly.
 */
const ACTIONS = [
  ["move", /\b(?:move|walking|walk|running|run|traveling|travelling|travel|driving|drive|steering|steer|flying|fly|swimming|swim|climbing|climb|jumping|jump|dashing|dash|sprinting|sprint|racing|race|drifting|drift)\b/gi],
  ["interact", /\b(?:interacting|interact|talking|talk|inspecting|inspect|using|use|activating|activate|opening|open|operating|operate|repairing|repair)\b/gi],
  ["build", /\b(?:building|build|constructing|construct|placing|place|crafting|craft|designing|design|farming|farm|planting|plant|harvesting|harvest)\b/gi],
  ["combat", /\b(?:fighting|fight|attacking|attack|defending|defend|shooting|shoot|throwing|throw|blocking|block|dodging|dodge|battling|battle)\b/gi],
  ["investigate", /\b(?:investigating|investigate|searching|search|examining|examine|tracking|track|discovering|discover|solving|solve|decoding|decode)\b/gi],
  ["navigate", /\b(?:exploring|explore|navigating|navigate|mapping|map|finding|find|reaching|reach|escaping|escape|rescuing|rescue|delivering|deliver)\b/gi],
  ["manage", /\b(?:managing|manage|trading|trade|buying|buy|selling|sell|hiring|hire|scheduling|schedule|upgrading|upgrade|budgeting|budget)\b/gi],
  ["survive", /\b(?:surviving|survive|protecting|protect|enduring|endure|evading|evade|hiding|hide|sneaking|sneak|infiltrating|infiltrate)\b/gi]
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
const ENTITY_HINTS = [
  ["vehicle", "vehicle", /\b(?:cars?|vehicles?|trucks?|bikes?|motorcycles?)\b/gi],
  ["road", "environment", /\b(?:roads?|streets?|highways?|tracks?)\b/gi],
  ["building", "structure", /\b(?:buildings?|houses?|offices?|skyscrapers?|shops?)\b/gi],
  ["citizen", "character", /\b(?:citizens?|pedestrians?|villagers?|npcs?)\b/gi],
  ["crop", "resource", /\b(?:crops?|wheat|corn|vegetables?)\b/gi],
  ["field", "environment", /\b(?:fields?|farms?|pastures?)\b/gi],
  ["animal", "creature", /\b(?:cows?|sheep|chickens?|horses?|animals?)\b/gi],
  ["clue", "evidence", /\b(?:clues?|evidence|documents?|footprints?)\b/gi],
  ["room", "location", /\b(?:rooms?|corridors?|halls?|interiors?)\b/gi],
  ["opponent", "character", /\b(?:opponents?|rivals?|racers?|guards?|enemies?)\b/gi],
  ["checkpoint", "objective", /\b(?:checkpoints?|finish lines?)\b/gi],
  ["guardian", "character", /\b(?:guardians?|monsters?|creatures?|bosses?)\b/gi],
  ["relic", "item", /\b(?:relics?|artifacts?|treasures?|memories?)\b/gi],
  ["door", "interactive", /\b(?:doors?|switches?|consoles?|terminals?)\b/gi],
  ["tree", "environment", /\b(?:trees?|groves?)\b/gi]
];
const LIMITS = Object.freeze({ promptLength: 2000, maxTerms: 32, maxRequirements: 48, maxEntities: 24 });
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
function inferEntities(text) {
  return ENTITY_HINTS.map(([id, kind, expression]) => ({
    id,
    kind,
    evidence: uniqueMatches(text, expression)
  })).filter(entity => entity.evidence.length).slice(0, LIMITS.maxEntities);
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
      entities: inferEntities(prompt),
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
    if (!Array.isArray(spec.design?.entities)) errors.push("Design entities must be an array.");
    if (!Array.isArray(spec.design?.rules?.requirements)) errors.push("Requirements must be an array.");
    if (!Array.isArray(spec.validation?.unsupportedCapabilities)) errors.push("Unsupported capability report must be an array.");
    if (spec.validation?.status === "invalid") errors.push(...(Array.isArray(spec.validation.errors) ? spec.validation.errors : ["Specification is marked invalid."]));
  }
  return { valid: errors.length === 0, errors };
}
