# Test Plan — Lumenfall

## Automated engine checks
- Initial state has five active fragments and a dormant portal.
- Directional movement changes the player's position.
- Diagonal movement is normalized.
- Stone formations block movement.
- Each fragment is collected only once.
- The portal opens only after all fragments are collected.
- Entering the open portal changes the game state to won.

## Manual browser checks
1. Start the game with the button and with Enter.
2. Move in all four directions and diagonally.
3. Try moving through each stone formation.
4. Collect fragments and verify the counter updates.
5. Pause and resume; verify the player does not move while paused.
6. Collect all fragments, reach the portal, and complete the run.
7. Restart and verify a clean new run.
8. Check keyboard controls and the touch pad at a narrow viewport.

## Performance and accessibility
- Confirm animation remains smooth on a typical desktop browser.
- Confirm layout scales down on a narrow viewport.
- Confirm focus indicators are visible and reduced-motion preference is respected.

No browser playtest or performance measurement is claimed until those checks are actually run.
