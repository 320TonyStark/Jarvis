# Jarvis performance and speed update

This update improves factory execution time without adding paid services or changing the game studios' creative direction.

## Changes

- **Python package cache:** GitHub Actions setup-python caches pip downloads, reducing repeat dependency downloads.
- **Chromium cache:** compatible workflow runs reuse the Playwright browser download cache instead of fetching the browser again when the cache is available.
- **Keep the local model warm:** Ollama receives a 30-minute keep-alive request, helping it retain model weights between sequential specialist and lead tasks instead of repeatedly unloading and reloading them.

## Why these choices

They target repeated setup and model startup overhead while preserving the existing free local-inference design. They do not add another provider, paid API, paid hosting, or extra model processes.

## Limits and measurement

- GitHub-hosted runners are temporary; caches can miss, expire, or be evicted.
- Chromium system dependencies may still need setup on a fresh runner.
- Ollama model download and inference remain major costs when a fresh runner starts.
- This change does not claim a measured percentage speedup. A before/after benchmark on the same runner and workload is needed for that.
- This is factory/runtime speed work, not a promise that generated games reach a particular frame rate.
