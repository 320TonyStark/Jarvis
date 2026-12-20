# Echo Garden

A small audio-led exploration game. Find four echoes, hear their original synthesized chimes, and reach the soundwell.

## Run
Open `index.html` in a modern browser. If local ES modules are restricted, run `python -m http.server 8000` in this folder and visit `http://localhost:8000`.

## Controls
- Move with WASD or arrow keys.
- Space or Pause to pause/resume.
- R or Restart to start over.
- Use the Sound on/off button and volume slider to control the synthesized effects.
- Use the on-screen directional pad on narrow screens.

## Audio
All sound effects are generated locally with the browser's Web Audio API. Audio begins only after you press the start button. There are no external audio files.
