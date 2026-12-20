# Test Plan — Cloud Courier

## Engine tests
- Initial eight-spark state and locked finish.
- Auto-run movement.
- Jump impulse and grounded state.
- Spark collection and finish unlock.
- Camera clamping at both ends of the world.
- Falling into a gap returns the player to a checkpoint.

## Browser checks
- Start, jump, pause/resume, restart.
- Collect sparks and finish the course.
- Confirm frame-rate HUD updates and no console errors.
- Test a narrow viewport and touch jump control.

## Performance checks
- Record average FPS and frame-time distribution on a stated device/browser.
- Compare object-pool and culling behavior with effects enabled.
- No performance result is claimed until measured.
