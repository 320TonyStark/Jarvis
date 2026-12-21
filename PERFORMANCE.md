# Jarvis performance and speed

This update reduces repeated setup work without changing the model or weakening the game checks.

## Faster repeat runs
- GitHub Actions caches Python packages through `actions/setup-python`.
- The local Ollama model directory is cached between compatible runs. On a cache hit, Ollama can reuse the downloaded model instead of pulling every layer again. GitHub may evict caches, so a fresh download can still happen.
- Playwright's Chromium browser download is cached between compatible runs.

## Faster multi-task inference
- The worker asks Ollama to keep the model loaded for 30 minutes by default. This helps the four specialist tasks and studio-lead task reuse the same loaded model instead of repeatedly unloading and reloading it.
- Override the duration with `OLLAMA_KEEP_ALIVE` when running Jarvis in another environment.

## Safety and quality preserved
- The same free local model is used; no paid API or paid hosting is added.
- Existing validation, browser smoke tests, repair attempts, and Python tests remain in place.
- This is an infrastructure/startup and model-reuse optimization. It does not claim a measured FPS improvement or a guaranteed wall-clock speedup. GitHub cache hits and runner hardware vary.
- No fixed 60 FPS claim is made for generated games; that requires testing on declared hardware with a real game benchmark.
