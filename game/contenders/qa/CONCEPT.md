# Circuit Bloom — A Maze Puzzle

## Player fantasy
Reconnect a quiet garden by tracing paths through a small maze and activating four circuit seeds. Every move is deliberate and reversible.

## Core loop
1. Explore the maze one tile at a time.
2. Find and activate four circuit seeds.
3. Use Undo to correct a route without restarting.
4. Reach the bloom gate once every seed is active.
5. Restart to replay the deterministic puzzle.

## QA identity
The game makes state changes explicit and deterministic. Move count, undo history, wall checks, and gate progression are all testable without relying on timing or randomness.
