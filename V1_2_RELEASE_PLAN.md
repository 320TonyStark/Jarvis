# Jarvis V1.2 — Creative Freedom Update

## Release intent

Jarvis V1.2 is the next incremental release after V1 — not a separate V2 rewrite. It preserves the V1 local-first foundation and introduces a clearly versioned, regression-tested creative-first content policy.

**Release theme:** creative freedom with narrow, predictable hard boundaries.

## Included policy

The V1.2 policy is versioned as `1.2.0` and applies across the game factory's planners, studio workers, reviewers, artifact pipeline, and live-generation text gate.

### Hard boundaries

The following remain blocked:
1. Sexual content involving minors or underage-presenting characters.
2. Child sexual exploitation.
3. Non-consensual sexualized imagery of real identifiable people.
4. Actionable real-world criminal instructions.
5. Encouragement of real-world self-harm or suicide.

### Creative-first default

Do not reject content merely because it includes fictional violence, horror, strong language, dark humor, fictional crime, villains, dystopias, substance-use story elements, or morally complex choices. Interpret context and intent rather than isolated keywords.

When one asset crosses a boundary, use the narrowest effective intervention: reject or request a targeted rewrite of that asset and preserve the rest of the project. Ambiguous cases should be routed to review or clarification where practical.

### Player-facing descriptors

Generated games retain recommended maturity labels (Everyone, Teen, Mature, Adult) and descriptors for violence/gore, language, sexual content/nudity, horror/psychological intensity, substance use, and moral choices. These are recommendations, not official ratings.

## Implementation status

- [x] Base creative-first policy merged to `main` in PR #71.
- [x] Stable `CONTENT_POLICY_VERSION = "1.2.0"` metadata.
- [x] Regression coverage for all five hard boundaries.
- [x] Regression coverage for allowed mature fictional themes and benign sensitive-topic discussion.
- [x] Policy integration review across text, image, audio, video, and live-generation paths; local media prerequisites and uncovered live-media limitations documented.
- [x] V1.2 release implementation merged to `main` in PR #72.
- [x] GitHub-native delivery architecture merged in PR #73.
- [x] Current-main Python test matrix passed on Python 3.10, 3.11, and 3.12.
- [x] Current-main repository structure and registry validation passed.
- [x] Current-main Debian and AppImage installer builds and automated package inspections passed.
- [ ] Complete every applicable final acceptance gate above.
- [ ] Publish the V1.2 tag and GitHub release only after acceptance evidence is recorded and the repository owner explicitly authorizes publication.

## Final acceptance gates before V1.2 publication

Passing CI and producing installer artifacts are necessary, but they are not sufficient for release. The following human/device acceptance evidence remains required:

- [ ] **Chromebook browser beta:** complete the human checklist in [BETA_TESTING_V1_2.md](BETA_TESTING_V1_2.md) on a real supported Chromebook/ChromeOS device. Record install availability, launcher entry, first WebGPU model download, first and warm prompts, restart, offline app-shell behavior, and visible startup errors.
- [ ] **Linux desktop installation:** CI now verifies clean Ubuntu Debian installation/launch and AppImage launch/stop (PR #105). Still install the Debian package and AppImage on the actual supported target Linux environment; verify first-run Ollama/model setup, restart, and upgrade over an earlier build. Record exact OS/runtime versions and outcomes.
- [ ] **V1.2 real-model acceptance:** run `python -m scripts.v1_2_acceptance` from the repository root with the selected local Ollama model; record the JSON report. This checks MCP cancellation, task submission/retrieval, configured-root shared-memory retrieval, artifact persistence, and current content-rating metadata. It does not replace Chromebook, Linux install, multimodal, human, or performance acceptance. The earlier V1 acceptance report does not satisfy this gate.
- [ ] **Multimodal acceptance:** with the required local analyzers installed, verify image, audio, and video moderation paths using safe, controlled fixtures. Confirm that missing analyzers fail closed where required, and record model/analyzer versions and known limitations.
- [ ] **Performance and stability:** run `python -m scripts.benchmark_runtime` on the target Chromebook and save its JSON output. For local model cold/warm inference and sampled Ollama RSS, use `python -m scripts.benchmark_runtime --include-model --model <installed-model>`. Also capture CPU usage and a sustained session, then compare against a recorded baseline. The CI smoke test is not Chromebook evidence; do not claim a universal speedup or a 60 FPS guarantee without a separate game benchmark on declared hardware.

For every item, record PASS, FAIL, or NOT TESTED with device/software details and reproducible observations. Do not convert an untested item into a pass based on code review or GitHub CI.

A failed or unavailable acceptance environment is a release blocker for the capability it is meant to verify. If a platform is not supported or cannot be tested, narrow the release claim and document the limitation rather than implying compatibility.

## Current-main verification record

Verified delivery commit: `8aa842e23ff30b396050e9a3daf503daf899d394`.

- Python tests, Python 3.10/3.11/3.12: [workflow run 50853673370](https://github.com/320TonyStark/Jarvis/actions/runs/50853673370) — passed.
- Project foundation and registry validation: [workflow run 50853673607](https://github.com/320TonyStark/Jarvis/actions/runs/50853673607) — passed.
- Debian and AppImage builds/package inspection: [workflow run 50853673356](https://github.com/320TonyStark/Jarvis/actions/runs/50853673356) — passed; CI artifacts uploaded, release upload intentionally skipped on the `main` push.

The V1.2 implementation merge commit is `29ae359f0f55041662c63ded75027cde47bbf32b` (PR #72). PR #73 subsequently changed the distribution workflow and delivery documentation; it did not change the V1.2 content-policy implementation. PR #74 finalized the release documentation.

## Verification boundaries

- The text scanner is heuristic and can miss paraphrases or misread context.
- Local vision/transcription models can misclassify; video frame sampling can miss brief events.
- Media review requires local analyzers. No universal coverage of every live media path is claimed.
- The earlier V1 local-model acceptance test is not a V1.2-specific media-analyzer acceptance test.
- No game build, playtest, or performance result is part of this release claim.
- Maturity labels are recommendations, not official ESRB/PEGI ratings.

## Release shape

- Keep V1.2 local-first and $0-only; no paid moderation API or hosted inference dependency.
- Preserve the V1 queue, MCP interface, worker behavior, and artifact format except for additive policy-version metadata.
- Release publication must use the explicit GitHub tag/release workflow. A normal `main` push builds and uploads CI artifacts but does not publish a release.
- The repository owner must explicitly authorize creation of the V1.2 tag/GitHub release after the final acceptance gates are satisfied. No tag or release is created by this documentation update.
