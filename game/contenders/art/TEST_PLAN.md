# Test Plan — Prism Weave

## Engine tests
- Initial beam does not reach the target.
- Each prism toggles orientation.
- The intended four-prism arrangement routes light to the target.
- Invalid prism identifiers do not mutate state.
- Beam tracing is bounded and loop-safe.

## Browser checks
- Start overlay closes.
- Click and keyboard controls rotate prisms.
- Aligning all four prisms completes the puzzle.
- Reset returns to the initial pattern.
- No console errors or external requests.

No human playtest is claimed yet.
