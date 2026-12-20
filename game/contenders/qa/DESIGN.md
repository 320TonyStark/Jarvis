# Design — Circuit Bloom

- Format: turn-based grid maze puzzle.
- Controls: WASD/arrows to move; Backspace or Undo to reverse one move; R or Restart to reset.
- Goal: activate four circuit seeds and enter the bloom gate.
- Rules: walls block movement; the closed gate cannot be entered; each seed activates once.
- Quality features: deterministic board, explicit move count, undo history, restart, keyboard and touch controls, live status text.
- Testability: movement, wall collision, seed collection, undo, gate state, and win transition are pure engine operations.
- Offline: no external assets, network calls, or services.
