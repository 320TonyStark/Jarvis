# Jarvis Browser Game Studio

## Purpose

The browser Game Studio is the first end-to-end, phone-friendly playable creation surface for Jarvis. It is intentionally a game-first product: describe a game, create a world, and play it immediately.

## Current playable systems

- **Explorer:** a depth-first generated maze with six collectible sigils, a locked exit gate, roaming seekers, player movement, collision, and three lives.
- **Platformer:** a side-view world with a sequence of reachable platforms, sky shards, patrolling sentinels, jump physics, lives, and a final beacon.
- **Arena:** an open generated map with obstacles, nine energy sparks, roaming seekers, a portal, dash movement, collision, and three lives.
- **World variation:** six environment themes, deterministic generation from the prompt and seed, and a new seed for every Forge action.
- **Controls:** keyboard on desktop and pointer-based directional/action controls on phones.

## Honest scope

The prompt interpreter currently chooses between the three reusable game modes and six environment themes using local rule-based matching. It does **not** yet ask a language model to write arbitrary new game code. This avoids presenting unreliable generated source code as a playable game. The game runtime is real and playable, but its mechanics are currently assembled from the systems above.

This browser build is a 2D playable-generation milestone. It is not the final 3D open-world game, is not a UE5 project exporter, and does not yet implement saved projects, custom asset generation, online sharing, or user-defined scripting. The production 3D target remains Unreal Engine 5.9.

## Runtime and privacy

- Vanilla browser JavaScript and Canvas 2D.
- No npm runtime dependency, paid service, hosted inference, or remote game server.
- The PWA service worker caches the local studio runtime and separate assistant page.
- Game generation and gameplay run on the device.

## Verification

Run:

\`\`\`bash
node site/smoke-test.mjs
\`\`\`

The smoke suite checks deterministic world generation, maze connectivity and reachable exits, safe arena placements, platformer jump-gap bounds and final landing placement, browser home-screen wiring, and repeated service-worker offline/cache behavior.

These checks do not replace browser rendering on a real phone, human playtesting, accessibility checks, long-session tests, or the Unreal Editor acceptance suite. Those remain open validation gates.
