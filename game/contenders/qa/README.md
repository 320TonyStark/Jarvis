# Circuit Bloom

A deterministic maze puzzle. Activate four circuit seeds and reach the bloom gate.

## Run
Open `index.html` in a modern browser. If local ES modules are restricted, run `python -m http.server 8000` in this folder and visit `http://localhost:8000`.

## Controls
- Move: WASD or arrow keys.
- Undo: Backspace or Undo.
- Restart: R or Restart.
- Touch: on-screen directional pad on narrow screens.

## Puzzle
Every valid move advances one tile. Walls block movement. The gate only opens after all four circuit seeds are activated. Undo restores the previous position and seed state.
