# Jarvis V1.2 — Creative Freedom Update

<small>Release-candidate notes. The V1.2 changes are merged and verified on `main`; the V1.2 GitHub release has not been published.</small>

## Release focus

Jarvis V1.2 carries the creative-first content policy into a versioned release while preserving the V1 local-first task-workshop foundation.

## Included changes

- Stable content policy version metadata: `1.2.0`.
- Five narrow hard boundaries remain enforced.
- Mature fictional themes are not automatic rejection triggers.
- Context-sensitive regression tests cover mature fiction, benign sensitive-topic discussion, and each hard-block category.
- Existing player-facing maturity labels and content descriptors remain in place.
- The policy remains local-first; no paid moderation API is introduced.

## Creative content that remains available

Fictional violence, horror, strong language, dark humor, fictional crime, villains, dystopias, substance-use story elements, and morally complex choices are not blanket-blocked.

## Known limitations

- The text scanner is heuristic and can miss paraphrases or misread context.
- Local vision and transcription models can misclassify media.
- Video frame sampling can miss brief events.
- Media review requires locally installed analyzers; this release does not claim every modality is universally covered in every live-generation path.
- Maturity labels are recommendations, not official ESRB/PEGI ratings.

## Verification status

The V1.2 implementation was merged by PR #72 (merge commit `29ae359f0f55041662c63ded75027cde47bbf32b`). The subsequent GitHub-native delivery change was merged by PR #73 (current main commit `8aa842e23ff30b396050e9a3daf503daf899d394`).

All three post-merge GitHub Actions workflows passed on the current `main` commit:

- Python tests passed on Python 3.10, 3.11, and 3.12: [run 50853673370](https://github.com/320TonyStark/Jarvis/actions/runs/50853673370).
- Repository foundation validation, including registry tests, passed: [run 50853673607](https://github.com/320TonyStark/Jarvis/actions/runs/50853673607).
- Debian and AppImage installers built and passed automated package inspection; both artifact sets uploaded successfully: [run 50853673356](https://github.com/320TonyStark/Jarvis/actions/runs/50853673356). Release-publishing steps were correctly skipped on a normal `main` push.

The release workflow now uses GitHub Actions and GitHub Releases; Cloudflare is not part of the selected delivery architecture.

## What this verification does not claim

- No V1.2 tag or GitHub release has been published.
- The V1 acceptance smoke test is separate evidence and is not represented as a V1.2-specific media-analyzer acceptance run.
- No local image/audio/video analyzer acceptance, game build, game playtest, or performance benchmark is claimed.
- Automated checks do not prove perfect moderation; the limitations above remain.

## Publication

The implementation and current-main CI checks are complete. The remaining publication step is the V1.2 tag/GitHub release, which the repository owner will create. This documentation update does not create a tag, publish a release, or upload release assets.
