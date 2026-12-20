# Performance Budget and Benchmark Policy

## Target

The project aspiration is a stable 60 FPS experience on an explicitly declared reference device. This is a target, not a universal guarantee across unknown hardware.

At 60 FPS, the frame-time budget is approximately 16.67 ms. Track CPU and GPU frame time separately; average FPS alone can hide stutter.

## Required benchmark record

Record build/commit, engine version, OS, CPU, GPU, RAM, resolution, quality settings, scene, test duration, warm-up, average and 1% low FPS, CPU/GPU frame time, memory, and any thermal/power constraints.

## Optimization order

1. Establish a reproducible baseline.
2. Profile and identify the dominant bottleneck.
3. Optimize the measured bottleneck.
4. Re-run the same benchmark and regression suite.
5. Compare image quality and gameplay behavior.
6. Keep or revert based on evidence.

Potential techniques include visibility/occlusion culling, level-of-detail, instancing, batching, texture/mesh budgets, asynchronous streaming, AI update budgets, spatial partitioning, and avoiding unnecessary allocations. Choose techniques based on engine capabilities and profiler evidence.

Do not claim a 60 FPS minimum until the supported hardware matrix and worst-case test scenes demonstrate it.
