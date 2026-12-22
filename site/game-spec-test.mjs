import test from "node:test";
import assert from "node:assert/strict";
import { createGameSpec, validateGameSpec } from "./game-spec.mjs";

test("builds a rich spec without assigning a fixed genre or mode", () => {
  const spec = createGameSpec("A first-person city driving game. Drive through neighborhoods, steer cars, inspect buildings, and deliver packages. Goal: deliver every package before sunset.", { seed: 42 });
  assert.equal(spec.seed, 42);
  assert.equal(spec.design.camera.perspective, "first-person");
  assert.ok(spec.design.world.environment.some(item => item.id === "urban"));
  assert.ok(spec.design.systems.some(item => item.id === "move"));
  assert.ok(spec.design.systems.some(item => item.id === "interact"));
  assert.ok(spec.design.systems.some(item => item.id === "navigate"));
  assert.ok(spec.design.entities.some(item => item.id === "vehicle" && item.kind === "vehicle"));
  assert.ok(spec.design.entities.some(item => item.id === "building" && item.kind === "structure"));
  assert.match(spec.design.objectives[0].description, /deliver every package/i);
  assert.equal("mode" in spec, false);
  assert.equal(validateGameSpec(spec).valid, true);
});

test("keeps different requested mechanics distinct", () => {
  const racing = createGameSpec("Race cars, steer through tight corners, and drift around opponents.");
  const farming = createGameSpec("Plant crops, water fields, harvest wheat, trade goods, and manage a farm.");
  const mystery = createGameSpec("Investigate a strange disappearance, search rooms, examine clues, and solve the case.");
  assert.ok(racing.design.systems.some(item => item.id === "move"));
  assert.ok(farming.design.systems.some(item => item.id === "build"));
  assert.ok(farming.design.systems.some(item => item.id === "manage"));
  assert.ok(mystery.design.systems.some(item => item.id === "investigate"));
  assert.ok(farming.design.entities.some(item => item.id === "crop"));
  assert.ok(mystery.design.entities.some(item => item.id === "clue"));
  assert.notDeepEqual(racing.design.systems, farming.design.systems);
  assert.notDeepEqual(farming.design.systems, mystery.design.systems);
});

test("recognizes inflected verbs and capitalized prompt words", () => {
  const spec = createGameSpec("DRIVING through a CITY, building neighborhoods, harvesting crops, investigating clues, and sneaking past guards.");
  const byId = new Map(spec.design.systems.map(system => [system.id, system.verbs]));
  assert.ok(byId.get("move")?.includes("driving"));
  assert.ok(byId.get("build")?.includes("building"));
  assert.ok(byId.get("build")?.includes("harvesting"));
  assert.ok(byId.get("investigate")?.includes("investigating"));
  assert.ok(byId.get("survive")?.includes("sneaking"));
  assert.ok(spec.design.world.environment.some(item => item.id === "urban"));
});

test("reports capabilities not registered by the runtime instead of hiding them", () => {
  const spec = createGameSpec("Sneak through a guarded building, investigate the archive, and escape.", {
    capabilityRegistry: { move: true }
  });
  assert.ok(spec.validation.unsupportedCapabilities.includes("survive"));
  assert.ok(spec.validation.unsupportedCapabilities.includes("investigate"));
  assert.ok(!spec.validation.unsupportedCapabilities.includes("move"));
});

test("is deterministic and rejects empty prompts", () => {
  const first = createGameSpec("Explore a forest, climb the ridge, and discover the hidden observatory.", { seed: 99 });
  const second = createGameSpec("Explore a forest, climb the ridge, and discover the hidden observatory.", { seed: 99 });
  assert.deepEqual(first, second);
  const empty = createGameSpec("   ");
  assert.equal(empty.validation.status, "invalid");
  assert.equal(validateGameSpec(empty).valid, false);
  assert.ok(empty.validation.errors.length > 0);
});

test("bounds untrusted prompt size and sanitizes control characters", () => {
  const spec = createGameSpec("A\u0000game " + "x".repeat(3000));
  assert.ok(spec.source.prompt.length <= 2000);
  assert.ok(!spec.source.prompt.includes("\u0000"));
});
