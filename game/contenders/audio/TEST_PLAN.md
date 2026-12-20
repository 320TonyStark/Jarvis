# Test Plan — Echo Garden

## Engine checks
- Four echoes exist at the start.
- Movement is normalized and remains within world bounds.
- Obstacles block movement.
- Each echo can be collected once and reports its own tone.
- The soundwell only completes the game after all four echoes are collected.

## Browser checks
- Start, pause, resume, restart, and keyboard movement work.
- Each echo triggers a brief local chime when sound is enabled.
- Mute prevents sound output; volume slider changes the output level.
- The game remains playable if Web Audio is unavailable.
- No external requests are made.

No human playtest is claimed yet.
