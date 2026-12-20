# Test Plan — The Maze of Legends

## Engine tests
- Same seed generates the same maze; a new seed changes it.
- Maze dimensions and outer boundary are correct.
- All five story fragments and the exit are reachable.
- Walls block movement.
- Story fragments are collected once.
- Hints always indicate a walkable next tile.
- Reaching the exit after all fragments wins.

## Browser checks
- Start, move, collect stories, request a hint, and generate a new maze.
- Verify no blocking alert dialogs, console errors, or external network requests.

No human playtest is claimed yet.
