# Cloud Courier

A performance-focused side-scrolling runner. Collect eight sparks and reach the finish beacon.

## Run
Open `index.html` in a modern browser. If local ES modules are restricted, run `python -m http.server 8000` in this folder and visit `http://localhost:8000`.

## Controls
- Jump: Space, W, or Up arrow.
- Pause: P or Escape.
- Restart: R.
- Touch: use the Jump button on a narrow screen.

## Performance design
The simulation uses a fixed 60 Hz step with a bounded catch-up loop. Collection effects use a fixed-size object pool, and distant world objects are skipped during rendering.

## Status
This is an offline first-round prototype. Automated engine tests are included. Human playtesting and performance benchmarks remain pending.
