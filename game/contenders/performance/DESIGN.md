# Design — Cloud Courier

- Format: side-scrolling auto-runner in Canvas 2D.
- Controls: Space/W/Up to jump; P/Escape to pause; R to restart; touch jump button on narrow screens.
- Objective: collect eight sparks and reach the finish beacon.
- Challenge: timed jumps over gaps and cloud gates; falling returns the player to the last checkpoint.
- Performance systems: fixed 60 Hz simulation step, bounded catch-up steps, object-pooled particles, camera following, and off-screen culling.
- HUD: timer, progress, misses, and measured frame-rate estimate.
- Offline: no external assets, libraries, APIs, or services.
