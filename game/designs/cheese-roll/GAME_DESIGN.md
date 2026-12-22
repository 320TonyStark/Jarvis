# CHEESE ROLL! — Game Design & Production Brief

Status: production brief / implementation not yet verified
Target: Unreal Engine 5.9 + Blender 4.5
Branch: game/cheese-roll-foundation

## High concept
A small, expressive mouse rides a physically rolling wheel of cheese through a gigantic, lived-in kitchen. It is a precision 3D parkour platformer built around momentum, balance, rolling physics, daring jumps, and playful environmental interactions. The kitchen is a miniature world at mouse scale: ordinary household objects become architecture, hazards, moving platforms, shortcuts, and landmarks.

The tone is warm, adventurous, tactile, funny, and cinematic. Use an original art direction informed by the broad appeal of animated miniature-world adventures; do not reproduce any Ratatouille characters, designs, logos, music, scenes, or other protected expression.

## Player fantasy and design pillars
1. Feel the roll: cheese is the primary movement vehicle, with readable acceleration, inertia, friction, slope response, and satisfying landings.
2. A giant kitchen playground: every level has multiple routes, verticality, secrets, and recognizable kitchen landmarks.
3. Readable precision platforming: silhouette, camera framing, landing feedback, and forgiving input buffering make difficult jumps fair.
4. A charming tiny hero: the mouse has expressive animation and clear personality, while remaining readable at a distance.
5. Polished, responsive play: stable controls, predictable physics, fast retries, accessible options, and performance measured on real target hardware.

## Core gameplay loop
Explore a kitchen zone → identify a route and optional collectibles → build speed on the cheese → balance and steer through hazards → jump/launch across gaps → land and recover momentum → reach a checkpoint → complete the zone and unlock the next challenge.

## Player and controls
Third-person camera with mouse/keyboard and gamepad support.
- WASD / left stick: steer and move the cheese.
- Mouse / right stick: orbit camera; camera should not require holding a mouse button.
- Space / gamepad south button: jump; support coyote time and input buffering.
- Shift / shoulder button: controlled burst of speed with a cooldown, not an unlimited sprint.
- Ctrl / trigger: brake and stabilize.
- R / gamepad menu: quick restart from checkpoint.
- Esc / menu: pause and settings.

The mouse remains visually riding the cheese during ordinary traversal. Use a clear dismount interaction only where a level explicitly supports on-foot exploration; do not make the core loop depend on dismounting.

## Movement and physics requirements
- Cheese wheel is a rolling rigid body or a carefully tuned physics-driven pawn with deterministic, controllable movement. Prefer a custom movement model if raw rigid-body simulation makes precision unreliable.
- Separate ground acceleration, air control, braking, and slope forces.
- Use stable ground detection, surface material response, anti-tunneling collision settings, and bounded angular velocity.
- Mouse rider animation reacts to acceleration, braking, airtime, and impacts.
- Jump launches the cheese and rider as one readable gameplay unit; tune takeoff and landing to be predictable.
- Camera uses a damped spring arm, collision retraction, look-ahead based on velocity, and configurable sensitivity.
- Checkpoints restore player position, velocity, camera, and objective state consistently.
- Hazards reset to the last checkpoint with a short, skippable recovery animation.
- Add accessibility options for camera sensitivity, motion reduction, input remapping, and assist mode.

## Camera and feel
Default third-person chase camera, slightly elevated and offset to show the route ahead and the cheese silhouette. Smoothly increase look-ahead with speed. Avoid nausea-inducing roll/rotation of the camera. Camera collision must not clip through cupboards or walls. Provide camera distance, sensitivity, inversion, and shake controls. Keep camera input active without mouse-button hold.

## World and level progression
Build a coherent kitchen with distinct zones, not disconnected floating platforms:
1. The Breakfast Counter — tutorial; tablecloth ramps, breadboard platforms, cereal-box stepping stones, gentle gaps.
2. The Sink Rapids — wet metal, moving water, sponge islands, dish rack climbs, controlled slippery surfaces.
3. The Stoveworks — warm light, safe marked heat zones, pot lids, utensil bridges, timed steam vents as readable hazards.
4. The Pantry Stack — towering cans, jars, shelves, swinging packet bridges, hidden routes.
5. The Refrigerator Summit — magnets, shelves, ice tray platforms, condensation, final climb and celebratory finish.

Each zone should include a main route, at least one optional risk/reward route, three collectible crumbs or cheese tokens, a checkpoint, a distinct environmental mechanic, and a strong visual landmark. Design traversal spaces at mouse scale with generous collision margins and visible landing surfaces. Hazards must be clearly telegraphed and never rely on surprise damage.

## Interactable kitchen objects
- Wooden spoons and spatulas: narrow balance beams or seesaws.
- Dish towels: flexible ramps and bounce surfaces.
- Sponge: compressible bounce platform.
- Plates and lids: stable or rocking platforms.
- Rolling peas / grapes: moving obstacles with readable paths.
- Measuring cups: launch cups / elevators.
- Drawer handles: climbable ledges.
- Falling crumbs: optional collectibles, not random lethal hazards.
- Water droplets: timed moving obstacles in the sink zone.

## Visual direction
Original stylized 3D with tactile materials and appealing proportions:
- Warm daylight, soft bounce lighting, gentle volumetric atmosphere, restrained depth of field.
- Rich wood grain, brushed stainless steel, glazed ceramic, woven cloth, porous sponge, translucent glass, and appetizing but non-photoreal cheese.
- Strong shape language: large readable platforms, softened edges, clear hazard colors, high contrast between traversable surfaces and background.
- Mouse: original silhouette, expressive ears/eyes/whiskers, appealing fur material, clean rig, squash-and-stretch accents.
- Cheese: distinctive holes, subtle rind, believable rolling deformation only if inexpensive and visually clean; no excessive wobble that obscures controls.
- Avoid noisy textures, over-bloom, excessive motion blur, and photoreal clutter that hides routes.

## Blender asset pipeline
Create editable, named, modular collections:
- CHR_Mouse: high/low mesh, UVs, material slots, skeleton, idle/ride/lean/jump/land/fall animations.
- VEH_CheeseBall: cheese body, rind, holes as geometry/material detail, collision proxy.
- ENV_Kitchen_Modules: countertop, cabinets, drawers, backsplash, floor, trim.
- PRP_Platforms: breadboard, plates, lids, spoons, spatulas, sponge, cups, cans, jars, boxes.
- PRP_Hazards: droplets, rolling produce, steam vent visual, swinging packets.
- FX_Props: crumbs, dust, water splash, landing particles.
Export FBX with consistent scale, apply transforms, sensible pivots, collision meshes where needed, and a manifest describing asset IDs, units, materials, skeletons, and intended Unreal paths. Preserve source .blend files. Do not claim successful import until verified in UE.

## Unreal Engine implementation
- UE 5.9 C++ project with Blueprint-friendly exposed tuning parameters.
- Dedicated ACheeseRiderPawn / movement component, AMouseCharacter visual rig, camera component, checkpoint subsystem, collectible/objective subsystem, level flow controller, and pause/settings UI.
- Data-driven level objects and surface profiles.
- Enhanced Input actions and mapping contexts.
- Collision channels for player, cheese, platform, hazard, trigger, and camera.
- Use instanced meshes for repeated kitchen clutter where appropriate; use Nanite selectively for static environment assets, not as a substitute for LODs on all assets.
- Use streaming/level partitioning only where scale warrants it; keep early levels compact and performant.
- Add automated functional tests for movement, jumping, slopes, collision, checkpoints, collectibles, pause/restart, and completion.

## Audio
Original music direction: playful orchestral pizzicato, light percussion, warm woodwinds; no imitation of existing film themes.
Sound layers: cheese roll surface variations, acceleration, brake squeak, jump whoosh, soft landings, ceramic/metal/wood impacts, collectible chimes, kitchen ambience. Add mix sliders and mute controls.

## HUD and UX
Minimal diegetic-feeling UI: collectible count, checkpoint confirmation, small contextual prompts, pause/settings menu, level completion summary. Never cover the landing zone with UI. Include subtitles for important cues and remappable controls.

## Quality gates / definition of done
A feature is not complete merely because files exist or code compiles.
- Blender generation and FBX export run on the declared Blender version.
- Unreal import completes and asset references resolve.
- UE 5.9 editor build compiles without errors.
- Packaged development build launches.
- Human can complete the tutorial using keyboard/mouse and gamepad.
- No stuck states; checkpoint retry always works.
- Camera works without holding a mouse button and does not clip persistently.
- Cheese movement is controllable on flat ground, slopes, air, and narrow platforms.
- All objectives and exits are reachable; no collectible can soft-lock progression.
- Automated tests and a repeatable gameplay smoke test pass.
- Profile on declared target hardware; aim for 60 FPS minimum at the agreed quality preset, but report measured frame-time results rather than claiming an unmeasured guarantee.
- Record known issues, test evidence, engine version, Blender version, and build artifact location.

## First vertical slice
Deliver one complete, polished 5–8 minute level: Breakfast Counter. It must include the mouse rider, cheese rolling movement, jump, braking, camera, three collectibles, two checkpoints, one moving obstacle, one alternate route, pause/restart, finish trigger, original audio placeholders, and a packaged playable build. Use greybox only for initial physics validation, then replace it with production assets and lighting before calling the slice art-complete.

## Explicit non-goals for first slice
No combat, weapons, online multiplayer, procedural endless level, or arbitrary on-foot exploration. Focus on the core cheese-rolling parkour being excellent before expanding scope.
