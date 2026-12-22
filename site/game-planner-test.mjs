import test from "node:test";
import assert from "node:assert/strict";
import { createDetailedGameSpec, createCapabilityRegistry, validateDetailedGameSpec, createBuildPlan } from "./game-planner.mjs";

const prompts = [
  "Create a living city simulation with drivable cars, citizens, enterable buildings, jobs, and package delivery missions.",
  "Build a high-speed racing experience with drifting, rival drivers, checkpoints, and championship progression.",
  "Make a farming game where I plant wheat, water fields, harvest crops, trade goods, and expand my farm.",
  "Create a puzzle adventure in an ancient observatory with rooms, clues, switches, branching objectives, and multiple endings.",
  "Make a stealth infiltration game where I sneak past guards, avoid detection, and escape before the alarm.",
  "Create a side-view platforming adventure with running, jumping, climbing, collectibles, and checkpoints.",
  "Build a survival expedition across a frozen wilderness with weather, shelter, resource gathering, and rescue objectives.",
  "An original game about restoring forgotten radio towers across a floating archipelago, using sound puzzles to reconnect isolated communities."
];

test("creates rich specs for unrelated prompts without genre/template fields", () => {
  const specs = prompts.map((prompt, i) => createDetailedGameSpec(prompt, { seed: i + 1 }));
  assert.equal(specs.length, 8);
  for (const spec of specs) {
    assert.equal(spec.schemaVersion, 2);
    assert.equal(spec.source.prompt.length > 0, true);
    assert.ok(Array.isArray(spec.requirements));
    assert.ok(spec.design.player);
    assert.ok(spec.design.world.regions);
    assert.ok(spec.capabilityReport.requested.length > 0);
    assert.equal("genreTemplate" in spec, false);
    assert.equal(validateDetailedGameSpec(spec).valid, true);
  }
  assert.ok(specs[0].design.world.regions.some(region => region.name === "city"));
  assert.notDeepEqual(specs[0].capabilityReport.requested, specs[1].capabilityReport.requested);
  assert.notDeepEqual(specs[1].capabilityReport.requested, specs[2].capabilityReport.requested);
});

test("is deterministic for identical prompt, seed and registry", () => {
  const a = createDetailedGameSpec(prompts[0], { seed: 123 });
  const b = createDetailedGameSpec(prompts[0], { seed: 123 });
  assert.deepEqual(a, b);
});

test("does not report planned or unsupported runtime capabilities as implemented", () => {
  const spec = createDetailedGameSpec(prompts[0]);
  assert.ok(spec.capabilityReport.unsupported.includes("vehicle.driving"));
  assert.ok(spec.capabilityReport.unsupported.includes("npc.behavior"));
  assert.deepEqual(spec.capabilityReport.supported, []);
});

test("build planner produces a stable acyclic dependency order and honest gaps", () => {
  const spec = createDetailedGameSpec(prompts[2], { seed: 7 });
  const plan = createBuildPlan(spec);
  assert.equal(plan.valid, true);
  assert.equal(plan.executionReady, false);
  assert.equal(plan.cycles.length, 0);
  assert.equal(plan.executionOrder[0], "plan.validate");
  assert.ok(plan.unresolved.some(item => item.capabilityId === "farming.cycle"));
  assert.equal(plan.coverage.uncoveredRequirementIds.length, 0);
  assert.deepEqual(plan, createBuildPlan(spec));
});

test("detects invalid mission references and unreachable nodes", () => {
  const spec = createDetailedGameSpec("Complete three missions: explore, find the key, and unlock the gate.");
  spec.design.missions.nodes.push({ id: "orphan", type: "objective", description: "Orphan", next: ["mission-complete"] });
  spec.design.missions.nodes[0].next = ["missing-node"];
  const result = validateDetailedGameSpec(spec);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("missing-node")));
  assert.ok(result.errors.some(error => error.includes("unreachable")));
});

test("registry dependency cycles are reported rather than silently ordered", () => {
  const registry = createCapabilityRegistry({
    "world.environment": { dependencies: ["npc.navigation"] },
    "npc.navigation": { dependencies: ["world.environment"] }
  });
  const spec = createDetailedGameSpec("Explore a city.", { capabilityRegistry: registry });
  const plan = createBuildPlan(spec, registry);
  assert.equal(plan.valid, false);
  assert.ok(plan.cycles.length > 0);
});

test("reports malformed specs and unsupported registry references", () => {
  const spec = createDetailedGameSpec("Explore a forest.");
  spec.requirements[0].id = "";
  assert.equal(validateDetailedGameSpec(spec).valid, false);
  assert.equal(validateDetailedGameSpec(null).valid, false);
});

test("registry reports the new Unreal construction slice as partial, not unsupported", () => {
  const registry = createCapabilityRegistry();
  assert.equal(registry["player.controller"].status, "partial");
  assert.equal(registry["camera.rig"].status, "partial");
  assert.equal(registry["movement.traversal"].status, "partial");
  assert.equal(registry["world.environment"].status, "partial");
  assert.equal(registry["interaction.use"].status, "partial");
  assert.equal(registry["mission.graph"].status, "partial");
  const spec = createDetailedGameSpec("Explore a city and complete a delivery mission.");
  const plan = createBuildPlan(spec, registry);
  assert.equal(plan.unresolved.some(item => item.capabilityId === "world.environment"), false);
});
