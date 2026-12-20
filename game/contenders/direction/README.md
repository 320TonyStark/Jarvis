# Lumenfall — The Lost Sky Atlas

A small, complete browser game about restoring the light to a chain of floating gardens.

## Run
Open `index.html` in a modern browser. The game uses only local HTML, CSS, JavaScript modules, and Canvas 2D; no network access or package installation is required. If your browser restricts local ES modules, serve this folder with Python's built-in server:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000`.

## Controls
- Move with WASD or the arrow keys.
- Press Space or select Pause to pause/resume.
- Press R or select Restart to begin again.
- On mobile, use the directional pad below the game.

## Goal
Collect all five light fragments. When the portal awakens, reach it to complete the atlas.

## Status
This is a runnable first-round prototype. Automated engine tests and static checks are part of the repository workflow. Human playtesting and peer review remain pending; see the corresponding records.
