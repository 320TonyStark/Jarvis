# Production Engine Decision

## Decision

**Selected engine: Godot 4.8 (GDScript, Compatibility renderer).** Godot is the
sole production game engine supported by Jarvis. Unreal Engine workflows,
project scaffolds, build commands, inspection tools, and MCP actions have been
removed from the game factory.

## Why Godot

The development target includes modest hardware. Godot's Compatibility renderer
uses OpenGL 3.3 and is the default for this project, reducing the minimum
graphics requirements compared with a Vulkan-only rendering path. It still
allows authored 3D environments, materials, physics, animation, navigation,
and gameplay systems.

Blender remains the asset-authoring tool. The supported interchange format is
binary glTF (.glb), which Godot imports natively. The production project is
located at `game/Godot/`.

## Constraints

- Use the standard Godot editor build with GDScript; no .NET runtime is needed.
- Keep Compatibility rendering as the default profile.
- Use modular assets, instancing, sensible visibility ranges, and scalable
  simulation detail to protect performance.
- Godot selection does not guarantee 60 FPS. Measure frame times on the actual
  target hardware with the full scene and representative simulation load.
- Headless editor validation and smoke tests are not substitutes for visual
  inspection or human playtesting.

## Implementation status

The repository now contains a Godot project, a first-person controller, a
procedural city-block scene, an interaction hook, a Blender-to-GLB generator,
a bounded command-line pipeline, and Godot-specific MCP tools. Actual local
Godot/Blender execution and target-device performance remain to be verified.
