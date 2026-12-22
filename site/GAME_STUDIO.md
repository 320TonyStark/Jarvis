# Jarvis Browser Game Forge

## Purpose

The browser Game Forge is a phone-friendly playable prototyping surface. It turns a short game description into a deterministic world using the mechanics already implemented in the local runtime. It is an early playable prototype, not yet a general-purpose game generator.


## Northstar city sandbox

The Game Studio home page now links to a separate playable city experiment at `city-life.html`. Northstar is a local Canvas 2D sandbox with a generated 6-by-5 block layout, themed buildings, moving pedestrian agents, road traffic, a scrolling camera, a minimap, and a day clock. The player can explore on foot, enter and leave a drivable car, visit simplified building interiors, pause the simulation, and complete repeatable parcel deliveries for in-game cash.

Vehicle movement is constrained to the generated road corridors and blocked by building footprints. Pedestrians use sidewalk corridors, while traffic follows horizontal or vertical road lanes. The delivery loop is deliberately simple: approach the highlighted pickup or destination and press E. Buildings currently share a representative interior layout; they are not individually furnished or fully simulated businesses.

Northstar is a new 2D prototype and does not replace the selected Unreal Engine 5.9 production target. It is not a 3D open-world city, and no browser playtest, packaged UE5 build, or 60 FPS benchmark is claimed by the presence of this code. The smoke test includes static acceptance checks; actual browser interaction and target-device profiling remain required.

## Current playable systems

- **Explorer:** connected procedural maze, collectible objectives, locked exit, roaming enemies, collision, and three lives.
- **Platformer:** side-view course, jump physics, reachable platforms, collectibles, patrolling sentinels, lives, and a final beacon.
- **Arena:** open generated map, spaced obstacles, collectibles, roaming seekers, exit portal, dash movement, collision, and three lives.
- **Prompt interpretation:** a deterministic local interpreter identifies supported settings, a closest gameplay style, and an objective. The current environment library has nine directions: forest, cyber city, ocean, desert, ice, volcanic, space, haunted, and fantasy kingdom.
- **Evasion and stealth:** evasion prompts select the arena runtime and a dodge-focused objective; top-down stealth prompts use patrol behavior and line-of-sight detection. Stealth remains a small mechanic, not a complete simulation with sound, hiding, alert phases, or complex guard routines.
- **Themed presentation:** environments use different palettes, tile treatments, collectible symbols, and character/enemy silhouettes.
- **Device-local continuity:** worlds can be saved in browser storage and recreated from deterministic share links.

## Prompt fidelity and honest limitations

Prompt interpretation is rule-based and runs locally. It does not call an LLM, create arbitrary game code, generate custom 3D assets, or invent a new physics/gameplay system for each prompt. It selects the closest available runtime and adapts the setting names, art direction, collectibles, enemies, title, and objective.

The preview under the prompt box shows the chosen prototype format before generation. Requests for systems the runtime does not implement—such as vehicle racing, sports, crafting/building, branching RPG dialogue, boss combat, multiplayer, flight/mounts, large streamed open worlds, wave-based progression, NPC escort/rescue, or complex switch-and-riddle puzzles—are flagged as approximations instead of being silently presented as complete features. A manual mode selection can also override the automatic mode; combinations without matching mechanics are flagged.

All three playable templates still share a simple collection-and-exit structure. The current version does not yet provide the full freedom implied by arbitrary prompts. Its purpose is to be a reliable foundation that can gain new mechanics and game types one tested system at a time.

## Runtime and privacy

- Vanilla browser JavaScript and Canvas 2D.
- No npm runtime dependency, paid service, hosted inference, or remote game server.
- Game generation and gameplay run on the device.
- Saved worlds stay in browser storage on that device. A share link reproduces the prompt and seed; it does not host a save file, enable multiplayer, or synchronize progress.

## Verification

Run:

~~~bash
node site/smoke-test.mjs
~~~

The deterministic suite checks prompt classification and unsupported-feature warnings, setting-specific titles/objectives, maze reachability, safe arena placements and non-overlapping props, platformer jump gaps and final landing, keyboard focus, save/share wiring, PWA cache invalidation, and repeated offline-cache cycles across many seeds.

These checks do not replace browser rendering on a real phone, a human playtest of the core gameplay loop, accessibility testing, long-session tests, or target-device performance measurement. Those remain open validation gates.
