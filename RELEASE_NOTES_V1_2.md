# Jarvis V1.2 — Creative Freedom Update

<small>Development release notes. This is not a published release; verification is pending.</small>

## Release focus

Jarvis V1.2 carries the creative-first content policy into a versioned release milestone while preserving the V1 local-first task-workshop foundation.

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

Candidate verification (commit `549184d60647bd86989aa1e83fcecfe9c153a8bf`): Python tests passed on 3.10/3.11/3.12; repository validation passed; Debian and AppImage installers built and passed their automated package inspection steps. Build artifacts were uploaded to GitHub Actions for inspection; release publication steps were skipped.

A Cloudflare preview integration separately reported a failed, non-deployed preview. The repository contains no Cloudflare/Wrangler configuration, and the dashboard build logs were not available from the repository checks; this is not evidence that the local desktop installers or Python checks failed.

No V1.2 release tag or GitHub release has been published. No real-model acceptance, local media acceptance with actual installed analyzers, game build, or playtest is claimed.
