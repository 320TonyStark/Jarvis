# Design — Lumenfall

## Game format
A top-down, single-screen exploration game built with Canvas 2D. The prototype runs offline in a modern browser.

## Controls
- Move: WASD or arrow keys.
- Pause/resume: Space or the Pause button.
- Restart: R or the Restart button.
- Touch: on-screen directional pad on narrow screens.

## Rules
- The player moves freely inside the garden.
- Stone formations block movement.
- Five light fragments are placed around the map.
- The portal stays dormant until every fragment is collected.
- Touching the awakened portal completes the run.

## Systems
- Delta-time movement with diagonal speed normalization.
- Circle-versus-rectangle collision checks.
- Collectible state and portal progression.
- Elapsed-time HUD, title/pause/victory overlays, and restart.
- Reduced-motion support and keyboard-focus styling.

## Visual direction
A deep blue twilight sky, subtle star field, fine map grid, cool stone formations, glowing cyan fragments, and a mint portal. All art is drawn with Canvas 2D and CSS; no external assets are loaded.

## Acceptance criteria
- A player can start, move, pause, resume, and restart.
- Obstacles prevent the player from passing through them.
- Each fragment can be collected once.
- The portal only completes the game after all five fragments are collected.
- The game works without a network connection.
