# Game Project Integration

Jarvis now has two deliberately separate game paths:

- **Browser Game Studio:** the mobile-first procedural game creator at [the site root](../site/index.html), with its engine in [game-studio.mjs](../site/game-studio.mjs). It currently forges immediately playable 2D Explorer, Platformer, and Arena worlds from a prompt and a fresh seed. This is the fast, phone-friendly creation surface—not the production 3D engine.
- **Production game:** the Unreal Engine 5.9 C++ project in [Unreal](Unreal/README.md), now connected to exported GameSpec JSON and a Blender-to-Unreal FBX asset pipeline. Editor compilation, packaged builds, real playtesting, and performance testing remain pending.

The browser Game Studio is still a procedural prototype using legacy world builders. It can export a structured GameSpec JSON for the UE5 project, but does not yet generate arbitrary playable 3D games. The Unreal runtime currently validates the design data; composable gameplay construction remains in progress. The Blender exporter and Unreal Editor importer provide a local FBX asset handoff. No paid APIs or remote inference are required.

The `contenders/` directory contains independent studio prototypes and research artifacts. They are not automatically production-ready.

See:
- [Browser Game Studio design and verification](../site/GAME_STUDIO.md)
- [UE5 project instructions](Unreal/README.md)
- [Engine decision and acceptance gates](../ENGINE_DECISION.md)
- [Factory production plan](../GAME_FACTORY_PLAN.md)
