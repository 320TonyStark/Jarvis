# Jarvis Game Diagnostics

Jarvis Desktop can open a separate live diagnostics window while the Godot 4.8
city game runs. The dashboard is read-only and does not affect gameplay.

## Start and open

1. Start Jarvis Desktop as usual:

       cd ~/Jarvis
       python3 -m desktop.server --port 8765

2. Open the Jarvis page printed by the launcher.
3. Click **Game diagnostics** in the top bar.
4. Launch the Godot city project. The dashboard changes from **Waiting for game**
   to **Game connected** when the first sample arrives.

The game can run without Jarvis Desktop; telemetry is optional and silently
retries when the local service is unavailable.

## Metrics

The game sends one sample approximately every 0.5 seconds:

- FPS from Godot's engine frame-rate counter.
- Frame interval in milliseconds, calculated from the latest process-frame delta.
- Godot MEMORY_STATIC memory monitor in bytes.
- Object and node counts.
- Rendered draw calls, objects, and primitives for the sampled frame.
- NPC and vehicle counts from the game_npcs and game_vehicles groups.

The FPS chart includes a 60 FPS reference line; the frame-interval chart includes
a 16.67 ms reference line. The charts show the most recent samples held in memory.

## Important measurement limits

- MEMORY_STATIC is Godot's engine memory monitor, not the operating system's
  total process resident-set size (RSS).
- The portable Godot telemetry feed does not expose reliable CPU or GPU
  utilization on every supported device. The dashboard labels these unavailable
  rather than inventing readings.
- Frame interval is the time between process frames, not a GPU-only render-time
  measurement.
- The current version does not automatically stream Godot editor/runtime log
  messages. Script errors remain visible in Godot's Output/debugger.
- A live 60 FPS reading is a momentary observation, not proof that the game
  maintains 60 FPS in every scene. Acceptance still requires repeatable,
  representative stress tests on the target hardware.

## Local transport and retention

The Godot autoload posts telemetry to 127.0.0.1:8765. The ingest endpoint
accepts only loopback clients, packets up to 8 KiB, a strict versioned schema,
finite bounded metrics, and at most 10 samples per second per session. The
dashboard read endpoint requires Jarvis's temporary bearer token.

Samples are kept in a bounded in-memory history of at most 300 entries (about
150 seconds at the normal sample rate). They are not written to disk and are
discarded when Jarvis Desktop exits.
