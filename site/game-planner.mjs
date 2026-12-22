/**
 * Prompt-to-game planning engine (Step 1).
 *
 * Produces a deterministic, genre-agnostic design spec and dependency DAG.
 * Registry entries describe runtime capability truth; prompt detection never
 * upgrades a capability's implementation status.
 */
import { createGameSpec, validateGameSpec } from "./game-spec.mjs";

export const PLANNER_SCHEMA_VERSION = 1;

const CAPABILITIES = [
  ["world.environment", "World environment and region layout", [], "partial", "AJarvisGeneratedWorldActor"],
  ["player.controller", "Player controller and input mapping", [], "planned", "ACharacter + Enhanced Input"],
  ["camera.rig", "Camera rig and perspective", ["player.controller"], "planned", "UCameraComponent"],
  ["movement.traversal", "Movement and traversal rules", ["player.controller"], "planned", "UCharacterMovementComponent"],
  ["interaction.use", "Contextual world interactions", ["player.controller"], "partial", "APrototypeInteractableActor"],
  ["vehicle.driving", "Drivable vehicle simulation", ["player.controller", "world.environment"], "unsupported", null],
  ["npc.navigation", "NPC navigation and path following", ["world.environment"], "planned", "UAIController + NavMesh"],
  ["npc.behavior", "NPC goals, schedules, perception and state", ["npc.navigation"], "unsupported", null],
  ["economy.resources", "Resources, inventory and exchange rules", ["interaction.use"], "unsupported", null],
  ["farming.cycle", "Planting, growth, tending and harvesting", ["world.environment", "economy.resources"], "unsupported", null],
  ["combat.rules", "Combat state and resolution", ["player.controller"], "unsupported", null],
  ["stealth.perception", "Visibility, sound and detection rules", ["npc.behavior"], "unsupported", null],
  ["puzzle.logic", "Stateful puzzle rules and conditions", ["interaction.use"], "unsupported", null],
  ["mission.graph", "Sequential objective progression and local persistence", ["interaction.use"], "partial", "UJarvisMissionSubsystem (linear objectives; branching/failure graphs not implemented)"],
  ["progression.save", "Progression and save-state persistence", ["mission.graph"], "unsupported", null],
  ["ui.hud", "HUD and feedback presentation", ["player.controller"], "planned", "UUserWidget"],
  ["audio.feedback", "World and interaction audio feedback", [], "planned", "UAudioComponent"],
  ["asset.environment", "Environment meshes and materials", ["world.environment"], "planned", "Blender → FBX → Unreal importer"],
  ["asset.character", "Character meshes, rigs and animations", ["player.controller"], "planned", "Blender → FBX → Unreal importer"],
  ["asset.vehicle", "Vehicle meshes and materials", ["vehicle.driving"], "planned", "Blender → FBX → Unreal importer"],
  ["test.schema", "Specification and manifest validation", [], "implemented", "Node.js validation"],
  ["test.runtime", "In-engine gameplay and packaged-build tests", ["mission.graph"], "unsupported", null]
];

export function createCapabilityRegistry(overrides = {}) {
  return Object.fromEntries(CAPABILITIES.map(([id, name, dependencies, status, unrealMapping]) => {
    const override = overrides[id] ?? {};
    return [id, {
      id, version: 1, name,
      inputs: ["GameSpec"],
      outputs: [id],
      dependencies: [...dependencies],
      incompatibleWith: [],
      unrealMapping,
      blenderRequirements: id.startsWith("asset.") ? ["source .blend", "FBX", "jarvis-assets.json manifest"] : [],
      platforms: ["Windows", "Linux", "macOS"],
      limits: status === "unsupported" ? ["No runtime implementation is registered."] : [],
      tests: id.startsWith("test.") ? ["unit"] : ["planned: capability acceptance test"],
      performanceBudgetMs: id.startsWith("npc.") ? 0.25 : null,
      status,
      ...override,
      id,
      dependencies: [...(override.dependencies ?? dependencies)]
    }];
  }));
}

function has(text, pattern) { return pattern.test(text); }
function addRequirement(spec, id, description, capabilityIds, evidence) {
  if (spec.requirements.some(item => item.id === id)) return;
  spec.requirements.push({
    id, description, evidence,
    capabilityIds: [...new Set(capabilityIds)],
    status: "unverified"
  });
}

/** Build the expanded, versioned design model from an original creative brief. */
export function createDetailedGameSpec(prompt, options = {}) {
  const base = createGameSpec(prompt, { seed: options.seed, capabilityRegistry: {} });
  const text = base.source.prompt;
  const registry = options.capabilityRegistry ?? createCapabilityRegistry();
  const design = base.design;
  const requirementRecords = [];
  const requested = new Set();
  const use = id => { requested.add(id); return id; };

  use("world.environment");
  if (design.systems.some(s => s.id === "move")) use("movement.traversal");
  if (design.camera.perspective !== "unspecified") use("camera.rig");
  if (design.systems.some(s => s.id === "interact")) use("interaction.use");
  if (design.systems.some(s => s.id === "combat")) use("combat.rules");
  if (design.systems.some(s => s.id === "investigate")) use("puzzle.logic");
  if (design.systems.some(s => s.id === "build")) use("farming.cycle");
  if (design.systems.some(s => s.id === "manage")) use("economy.resources");
  if (design.systems.some(s => s.id === "survive")) use("stealth.perception");
  if (design.entities.some(e => e.id === "vehicle")) use("vehicle.driving");
  if (design.entities.some(e => e.id === "citizen" || e.id === "opponent" || e.id === "guardian")) {
    use("npc.navigation"); use("npc.behavior");
  }
  if (design.objectives.length || /\b(?:mission|quest|objective|deliver|rescue|escape|finish|complete)\b/i.test(text)) use("mission.graph");
  if (/\b(?:level|upgrade|unlock|save|load|checkpoint|chapter|progression)\b/i.test(text)) use("progression.save");
  if (/\b(?:hud|interface|inventory screen|menu|map screen)\b/i.test(text)) use("ui.hud");
  if (/\b(?:music|sound|audio|ambience|soundtrack)\b/i.test(text)) use("audio.feedback");

  const regions = [];
  const regionPattern = /\b(?:(?:in|inside|through|across|around|within)\s+)?(?:(?:the|a|an)\s+)?(city|town|village|forest|jungle|mountains?|desert|island|cave|dungeon|space station|spaceship|farm|school|hospital|office|castle|suburb)\b/gi;
  for (const match of text.matchAll(regionPattern)) {
    const name = match[1].toLowerCase();
    if (!regions.some(r => r.name === name)) regions.push({ id: `region-${regions.length + 1}`, name, role: "prompt-derived", sourceText: match[0] });
  }
  design.world.regions = regions;
  design.world.scale = /\b(?:open world|massive|huge|large world|entire city)\b/i.test(text) ? "large" :
    /\b(?:small|compact|single room|one room|tiny)\b/i.test(text) ? "compact" : "unspecified";
  design.world.environmentalRules = [
    ...(has(text, /\b(?:day.?night|sunset|sunrise|time of day)\b/i) ? ["time-of-day"] : []),
    ...(has(text, /\b(?:weather|rain|snow|storm|wind)\b/i) ? ["dynamic-weather"] : []),
    ...(has(text, /\b(?:water|underwater|swim|ocean|river)\b/i) ? ["water-volume-and-buoyancy"] : [])
  ];

  design.player = {
    abilities: design.systems.flatMap(s => s.verbs.map(verb => ({ id: `${s.id}.${verb}`, system: s.id, evidence: verb }))),
    controls: /\b(?:keyboard|wasd|controller|gamepad|mouse|touch)\b/i.test(text) ? uniqueTerms(text, /\b(?:keyboard|wasd|controller|gamepad|mouse|touch)\b/gi) : [],
    physicsNeeds: [
      ...(has(text, /\b(?:drive|driving|vehicle|car|race|racing)\b/i) ? ["vehicle-physics"] : []),
      ...(has(text, /\b(?:jump|fall|climb|fly|swim)\b/i) ? ["character-movement"] : [])
    ]
  };
  design.entities = design.entities.map(entity => ({
    ...entity,
    assetBrief: `Create a production-ready ${entity.kind} asset matching: ${entity.evidence.join(", ")}.`,
    sourceRequirementIds: [`req-entity-${entity.id}`]
  }));
  design.npc = {
    requested: requested.has("npc.behavior"),
    roles: design.entities.filter(e => ["citizen", "opponent", "guardian"].includes(e.id)).map(e => e.id),
    behaviorNeeds: [
      ...(has(text, /\b(?:schedule|routine|daily|work shift)\b/i) ? ["daily-schedule"] : []),
      ...(has(text, /\b(?:talk|dialogue|conversation|relationship)\b/i) ? ["dialogue-and-relationships"] : []),
      ...(has(text, /\b(?:guard|patrol|chase|detect|perceive)\b/i) ? ["perception-and-response"] : [])
    ],
    simulationTier: /\b(?:living city|whole city|hundreds|thousands|crowd)\b/i.test(text) ? "population-lod-required" : "local"
  };
  design.missions = {
    nodes: design.objectives.map((objective, index) => ({
      id: `objective-${index + 1}`, type: "objective", description: objective.description,
      next: index + 1 < design.objectives.length ? [`objective-${index + 2}`] : ["mission-complete"]
    })),
    terminalStates: ["mission-complete", "mission-failed"],
    failureConditions: has(text, /\b(?:before|within)\s+\d+\s+(?:minutes?|seconds?|hours?)\b/i) ? ["time-limit-expired"] : [],
    progressionModel: /\b(?:branch|choice|multiple endings|different endings)\b/i.test(text) ? "branching-requested" : "linear-unless-specified"
  };
  design.artDirection = {
    ...design.artDirection,
    style: extractStyle(text),
    assetBriefs: design.entities.map(e => ({ entityId: e.id, brief: e.assetBrief }))
  };
  design.audioDirection = {
    description: /\b(?:music|sound|audio|ambience|soundtrack)\b/i.test(text) ? "Audio requested; detailed sound design needs interpretation." : null,
    requested: requested.has("audio.feedback")
  };
  design.levelStructure = {
    description: regions.length ? `Prompt-derived regions: ${regions.map(r => r.name).join(", ")}` : "No explicit level topology found; preserve the source prompt for later spatial synthesis.",
    scenes: regions.map(region => ({ id: region.id, name: region.name, streaming: design.world.scale === "large" })),
    constraints: [
      "Preserve all prompt requirements; do not silently substitute a genre template.",
      "Generate collision and navigation data for traversable geometry.",
      "Keep asset source files editable and imported assets traceable."
    ]
  };

  const capabilities = [...requested].sort();
  const requirements = [];
  for (const [index, capId] of capabilities.entries()) {
    const cap = registry[capId];
    addRequirement({ requirements }, `req-cap-${capId.replace(/[^a-z0-9]+/gi, "-")}`,
      cap ? `Provide: ${cap.name}` : `Resolve requested capability: ${capId}`,
      [capId], cap ? "inferred-from-prompt" : "planner-inference");
  }
  for (const entity of design.entities) addRequirement({ requirements }, entity.sourceRequirementIds[0],
    `Create and place ${entity.evidence.join(", ")} as ${entity.kind} assets.`,
    [entity.kind === "vehicle" ? "asset.vehicle" : entity.kind === "character" ? "asset.character" : "asset.environment"],
    entity.evidence.join(", "));
  for (const [i, clause] of design.rules.requirements.entries()) addRequirement({ requirements },
    `req-prompt-${i + 1}`, clause, [], clause);

  const unsupported = capabilities.filter(id => !registry[id] || !["implemented", "partial"].includes(registry[id].status));
  const partial = capabilities.filter(id => registry[id]?.status === "partial");
  base.schemaVersion = 2;
  base.design = design;
  base.requirements = requirements;
  base.target = {
    engine: "Unreal Engine 5",
    assetAuthoring: "Blender",
    platforms: options.platforms ?? ["Windows", "Linux"],
    performance: { targetFps: 60, frameBudgetMs: 16.67, measured: false, hardwareProfile: options.hardwareProfile ?? "unspecified" },
    constraints: ["local-first", "free-toolchain", "no-hosted-inference-required"]
  };
  base.capabilityReport = {
    requested: capabilities,
    supported: capabilities.filter(id => registry[id]?.status === "implemented"),
    partial,
    unsupported,
    registryVersion: 1
  };
  base.validation = { status: "needs-validation", errors: [], unsupportedCapabilities: unsupported };
  return base;
}

function uniqueTerms(text, expression) { return [...new Set(Array.from(text.matchAll(expression), m => m[0].toLowerCase()))]; }
function extractStyle(text) {
  const styles = ["photorealistic", "stylized", "low-poly", "voxel", "pixel art", "hand-painted", "cartoon", "realistic", "retro"];
  return styles.find(style => text.toLowerCase().includes(style)) ?? "unspecified";
}

/** Validate structural integrity and mission references; never silently repair. */
export function validateDetailedGameSpec(spec, registry = createCapabilityRegistry()) {
  const errors = [];
  if (!spec || typeof spec !== "object") return { valid: false, errors: ["Specification must be an object."] };
  if (spec.schemaVersion !== 2) errors.push("Detailed GameSpec schemaVersion must be 2.");
  if (!Number.isSafeInteger(spec.seed) || spec.seed < 0) errors.push("Seed must be a non-negative safe integer.");
  if (!spec.source?.prompt?.trim()) errors.push("Original prompt is required.");
  if (!Array.isArray(spec.requirements)) errors.push("Requirements must be an array.");
  else {
    const ids = new Set();
    for (const requirement of spec.requirements) {
      if (!requirement.id || ids.has(requirement.id)) errors.push(`Duplicate or missing requirement id: ${requirement.id ?? "(missing)"}`);
      ids.add(requirement.id);
      for (const cap of requirement.capabilityIds ?? []) if (!registry[cap]) errors.push(`Unknown capability reference: ${cap}`);
    }
  }
  if (!Array.isArray(spec.capabilityReport?.requested)) errors.push("Capability report is missing requested capabilities.");
  else for (const id of spec.capabilityReport.requested) if (!registry[id]) errors.push(`Requested capability is not registered: ${id}`);
  const nodes = spec.design?.missions?.nodes;
  const terminals = spec.design?.missions?.terminalStates;
  if (!Array.isArray(nodes) || !Array.isArray(terminals) || terminals.length === 0) errors.push("Mission graph requires nodes and terminal states.");
  else {
    const known = new Set([...nodes.map(n => n.id), ...terminals]);
    const byId = new Map(nodes.map(n => [n.id, n]));
    for (const node of nodes) for (const next of node.next ?? []) if (!known.has(next)) errors.push(`Mission node ${node.id} references missing node ${next}.`);
    const reachable = new Set();
    const visit = id => {
      if (reachable.has(id) || !byId.has(id)) return;
      reachable.add(id);
      for (const next of byId.get(id).next ?? []) visit(next);
    };
    if (nodes.length) visit(nodes[0].id);
    for (const node of nodes) if (!reachable.has(node.id)) errors.push(`Mission node is unreachable: ${node.id}`);
    const reachesTerminal = id => {
      const seen = new Set();
      const walk = current => {
        if (terminals.includes(current)) return true;
        if (seen.has(current) || !byId.has(current)) return false;
        seen.add(current);
        return (byId.get(current).next ?? []).some(walk);
      };
      return walk(id);
    };
    for (const node of nodes) if (!reachesTerminal(node.id)) errors.push(`Mission node cannot reach a terminal state: ${node.id}`);
  }
  const baseValidation = validateGameSpec({
    schemaVersion: 1, seed: spec.seed, source: spec.source,
    design: { systems: spec.design?.systems, entities: spec.design?.entities, rules: spec.design?.rules },
    validation: { status: "needs-runtime-validation", unsupportedCapabilities: [] }
  });
  errors.push(...baseValidation.errors);
  return { valid: errors.length === 0, errors };
}

/** Deterministic dependency planner. Task IDs and topological order are stable. */
export function createBuildPlan(spec, registry = createCapabilityRegistry()) {
  const validation = validateDetailedGameSpec(spec, registry);
  const requested = new Set(spec?.capabilityReport?.requested ?? []);
  const closure = new Set();
  const unresolved = [];
  const visit = id => {
    if (closure.has(id)) return;
    const cap = registry[id];
    if (!cap) { unresolved.push({ capabilityId: id, reason: "not-registered" }); return; }
    closure.add(id);
    for (const dependency of cap.dependencies) visit(dependency);
  };
  [...requested].sort().forEach(visit);
  const tasks = new Map();
  const add = (id, title, kind, requirementIds = [], dependsOn = []) => {
    if (!tasks.has(id)) tasks.set(id, { id, title, kind, requirementIds: [...new Set(requirementIds)].sort(), dependsOn: [...new Set(dependsOn)].sort() });
  };
  add("plan.validate", "Validate GameSpec and requirement traceability", "validation");
  add("assets.blender.prepare", "Prepare Blender asset briefs and source collections", "asset-authoring", spec.requirements.filter(r => r.capabilityIds.some(c => c.startsWith("asset."))).map(r => r.id), ["plan.validate"]);
  add("unreal.project.prepare", "Prepare Unreal project and generated-content namespace", "project", [], ["plan.validate"]);
  for (const id of [...closure].sort()) {
    const cap = registry[id];
    const taskId = `capability.${id}`;
    const dependencies = cap.dependencies.filter(dep => closure.has(dep)).map(dep => `capability.${dep}`);
    if (id.startsWith("asset.")) dependencies.push("assets.blender.prepare");
    if (!id.startsWith("test.")) dependencies.push("unreal.project.prepare");
    add(taskId, cap.name, "capability", spec.requirements.filter(r => r.capabilityIds.includes(id)).map(r => r.id), dependencies);
    if (!["implemented", "partial"].includes(cap.status)) unresolved.push({ capabilityId: id, reason: cap.status === "unsupported" ? "runtime-not-implemented" : cap.status === "planned" ? "implementation-planned" : "not-registered" });
  }
  add("tests.acceptance", "Generate capability acceptance and prompt-fidelity tests", "testing", spec.requirements.map(r => r.id), [...[...closure].map(id => `capability.${id}`), "plan.validate"]);
  const indegree = new Map([...tasks.keys()].map(id => [id, 0]));
  const outgoing = new Map([...tasks.keys()].map(id => [id, []]));
  for (const task of tasks.values()) for (const dep of task.dependsOn) {
    if (!tasks.has(dep)) { unresolved.push({ taskId: task.id, reason: `missing-task-dependency:${dep}` }); continue; }
    indegree.set(task.id, indegree.get(task.id) + 1);
    outgoing.get(dep).push(task.id);
  }
  const ready = [...indegree].filter(([, degree]) => degree === 0).map(([id]) => id).sort();
  const order = [];
  while (ready.length) {
    const id = ready.shift();
    order.push(id);
    for (const next of outgoing.get(id).sort()) {
      indegree.set(next, indegree.get(next) - 1);
      if (indegree.get(next) === 0) { ready.push(next); ready.sort(); }
    }
  }
  const cycleTasks = [...tasks.keys()].filter(id => !order.includes(id)).sort();
  return {
    schemaVersion: PLANNER_SCHEMA_VERSION,
    gameSpecSchemaVersion: spec?.schemaVersion ?? null,
    valid: validation.valid && cycleTasks.length === 0,
    validation,
    tasks: [...tasks.values()].sort((a, b) => a.id.localeCompare(b.id)),
    executionOrder: order,
    cycles: cycleTasks,
    unresolved: dedupeObjects(unresolved),
    coverage: {
      totalRequirements: spec?.requirements?.length ?? 0,
      plannedRequirements: new Set([...tasks.values()].flatMap(t => t.requirementIds)).size,
      uncoveredRequirementIds: (spec?.requirements ?? []).filter(r => ![...tasks.values()].some(t => t.requirementIds.includes(r.id))).map(r => r.id)
    },
    executionReady: false,
    note: "This is a build plan, not evidence that the listed Unreal or Blender capabilities are implemented."
  };
}
function dedupeObjects(items) {
  const seen = new Set();
  return items.filter(item => {
    const key = JSON.stringify(item);
    if (seen.has(key)) return false;
    seen.add(key); return true;
  }).sort((a, b) => JSON.stringify(a).localeCompare(JSON.stringify(b)));
}
