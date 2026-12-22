# Jarvis Game Factory request — CHEESE ROLL!

Create an original third-person 3D parkour platformer in Unreal Engine 5.9, using Blender 4.5 for editable character, cheese, kitchen, obstacle, and prop assets.

Player fantasy: a tiny expressive mouse rides a giant rolling ball of cheese through an oversized kitchen. Warm, cinematic, whimsical miniature-world atmosphere, broadly inspired by the scale contrast and charm of animated kitchen adventures, but with entirely original characters, models, levels, audio, and visual expression. Do not copy Ratatouille IP.

Primary deliverable: a polished, playable first vertical slice titled Breakfast Counter, followed by a clear plan for Sink Rapids, Stoveworks, Pantry Stack, and Refrigerator Summit. Core mechanic is responsive rolling cheese traversal with acceleration, braking, slope response, jumping, air control, landing recovery, and checkpoint retry. Third-person camera must orbit without requiring a held mouse button.

Read the complete production spec at game/designs/cheese-roll/GAME_DESIGN.md before implementation. Work in isolated branches/worktrees; do not write directly to main or overwrite other agent work. Use Jarvis's GameSpec/build planner, Blender generation/export pipeline, Unreal construction/import pipeline, automated QA and performance gates where available. Keep changes scoped to this game. Do not represent planned capabilities as implemented.

Required first slice: mouse rider, cheese movement, jump, brake, camera, three collectibles, two checkpoints, one moving obstacle, one alternate route, pause/restart, finish trigger, audio placeholders, and a packaged playable build. Verify Blender export, UE import, UE 5.9 compile, launch, gameplay smoke test, and performance on declared hardware. Target 60 FPS at the agreed quality preset, but report measured results only. If engine apps/hardware are unavailable, state precisely which steps remain unverified.

Use original assets and original audio. Preserve editable .blend sources and the UE project. See GAME_DESIGN.md for controls, physics, art direction, asset pipeline, level design, UX, and acceptance criteria.
