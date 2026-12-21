# Jarvis V1.2 — Creative Freedom Update

## Release intent

Jarvis V1.2 is the next incremental release after V1 — not a separate V2 rewrite. It preserves the V1 local-first foundation and introduces a clearly versioned, regression-tested creative-first content policy.

**Release theme:** creative freedom with narrow, predictable hard boundaries.

## Included policy

The V1.2 policy is versioned as `1.2.0` and applies consistently to the game factory's planners, studio workers, reviewers, artifact pipeline, and live-generation text gate.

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

- [x] Base creative-first policy already present on `main` from PR #71.
- [x] Expose a stable `CONTENT_POLICY_VERSION` value in classification metadata.
- [x] Add regression coverage for all five hard boundaries.
- [x] Add regression coverage for allowed mature fictional themes and benign sensitive-topic discussion.
- [x] Run full Python suite and repository validation on the release branch (Python 3.10, 3.11, 3.12; repository validation passed on the recorded candidate).
- [x] Review policy call sites across text, image, audio, video, and live-generation paths; local media prerequisites and uncovered live-media limitations are documented.
- [x] Verify release CI and installer packaging checks on the recorded candidate; all required jobs passed.
- [ ] Publish V1.2 release notes and tag only after final review and explicit release approval.

## Verification and honesty gates

V1.2 is not ready to publish solely because tests are added. Before release:
- Run `python scripts/validate_project.py`.
- Run `python -m unittest discover -s tests -v`.
- Verify the relevant GitHub Actions workflows pass on the exact release candidate commit.
- Review the policy integration points and document local model/tool prerequisites for media checks.
- Do not claim perfect moderation: the text scanner is heuristic; local vision/transcription models can misclassify; sampled video can miss brief events.
- Do not claim a real-model, media, game-build, or playtest result unless that exact check was run and recorded.

## Release shape

- Keep V1.2 local-first and $0-only; no paid moderation API or hosted inference dependency.
- Preserve the existing V1 queue, MCP interface, worker behavior, and artifact format except for additive policy-version metadata.
- Use a release candidate and evidence-based review before creating the final `v1.2.0` tag.
- Keep `main` unchanged until the release PR is reviewed and merged.


## Candidate verification record

Candidate commit: `549184d60647bd86989aa1e83fcecfe9c153a8bf` (PR #72, release branch).

- Python tests: passed on Python 3.10, 3.11, and 3.12.
- Project validation: passed, including registry tests.
- Debian installer: built and inspected successfully; release upload step skipped.
- AppImage: built and inspected successfully; release upload step skipped.
- CI artifacts: `jarvis-downloads` and `jarvis-desktop-appimage` uploaded to the Actions run for inspection.
- Cloudflare preview: external Cloudflare integration reported a failed, non-deployed preview. No Wrangler/Cloudflare configuration is present in this repository tree, and its dashboard build logs are not accessible through repository checks. This is recorded as an external preview issue, not evidence of a failure in the local desktop/Python release artifacts.
- Release status: not published. No V1.2 tag or release asset publication has been created.

The verification above applies to this exact candidate commit. Any further code or workflow changes require rerunning the affected checks.
