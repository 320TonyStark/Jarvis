# Test Plan — Circuit Bloom

## Engine checks
- Initial board, four active seeds, and closed gate.
- One-tile movement in each direction.
- Walls and board edges block movement.
- Seeds activate exactly once.
- Undo restores player position, move count, and seed state.
- Gate remains closed until all seeds are active.
- Entering the open gate wins the game.
- Restart returns to the deterministic initial state.

## Browser checks
- Start, keyboard movement, undo, restart, and touch controls.
- Live move count and seed count update.
- No console errors or external network requests.

No human playtest is claimed yet.
