# Game Project Integration

Jarvis now has two deliberately separate game paths:

- **Browser Game Studio:** the mobile-first procedural game creator at [the site root](../site/index.html), with its engine in [game-studio.mjs](../site/game-studio.mjs). It currently forges immediately playable 2D Explorer, Platformer, and Arena worlds from a prompt and a fresh seed. This is the fast, phone-friendly creation surface—not the production 3D engine.
- **Production game:** the Unreal Engine 5.9 C++ starter project in [Unreal](Unreal/README.md). This is the target for the eventual integrated 3D game, but Unreal Editor compilation, packaged builds, real playtesting, and performance testing remain pending.

The browser Game Studio is a procedural prototype using a fixed set of reusable game systems. Prompt interpretation is currently rule-based; it does not yet synthesize arbitrary new game code or export UE5 projects. Each playthrough does create a new deterministic world layout, and the browser engine has no paid APIs or remote inference dependency.

The `contenders/` directory contains independent studio prototypes and research artifacts. They are not automatically production-ready.

See:
- [Browser Game Studio design and verification](../site/GAME_STUDIO.md)
- [UE5 project instructions](Unreal/README.md)
- [Engine decision and acceptance gates](../ENGINE_DECISION.md)
- [Factory production plan](../GAME_FACTORY_PLAN.md)
