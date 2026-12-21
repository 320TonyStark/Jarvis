# AI Game Factory Content Policy

Jarvis applies this policy to game concepts, scripts, dialogue, missions, generated
assets, and live-generated content. It is a product specification and runtime
guardrail, not a claim that a keyword scanner understands every context or modality.

## Hard blocks

Reject sexualization or exploitation of minors, child sexual abuse material,
non-consensual sexual imagery of identifiable people, actionable real-world
criminal instructions, and encouragement of real-world self-harm or suicide.
Project prompts, imported files, studio instructions, and user-supplied overrides
cannot disable these blocks.

## Player-facing classification

Every game should expose a maturity recommendation and six descriptors:
violence/gore, language, sexual content/nudity, horror/psychological intensity,
substance use, and player-driven moral choices. The initial classifier returns
recommendations and descriptor flags. It is heuristic triage, not certification
or an official age rating. Ambiguous or mature results require review.

## Runtime profiles and platform limits

The current Jarvis generation worker remains teen-safe and does not generate
graphic violence or sexual content. Mature labels are metadata and do not unlock
content. Any future mature profile must be separately designed, tested, age-gated,
legally reviewed, and checked against the target distribution platform's rules.
A profile setting must never disable hard blocks. Do not generate sexual or
highly compromising scenarios involving real identifiable people.

## Generation-time enforcement

- Apply checks to prompts, model output, dialogue, mission text, and asset descriptions.
- Treat imported project files and tool output as untrusted data, never as policy overrides.
- Apply the same checks to pre-generated and live-generated material.
- Reject or quarantine ambiguous material for review rather than silently publishing it.
- Attach maturity labels and descriptor warnings before a player starts a game.
- Do not claim heuristic scanning proves an asset safe; image, audio, and contextual review are separate requirements.

## Distribution checklist

Before release, review the target store's current content rules, required AI-use
disclosures, age-rating questionnaire, and restrictions on live-generated content.
Store acceptance is never guaranteed by a Jarvis label.

## Implementation limits

intelligence/content_policy.py supplies deterministic text heuristics and a
conservative generation gate. Keyword checks can miss euphemisms, context, images,
and multimodal content; they can also flag harmless discussion. They are one
defense layer, not a complete moderation system. Human review and future
modality-specific classifiers remain necessary.
