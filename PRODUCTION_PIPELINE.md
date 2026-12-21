# Coordinated production pipeline

The production runner connects the ten existing studio and QA components into
one ordered, fail-fast run. It does not create 500 simultaneous agents: it
activates four specialist tasks and one lead task per studio, sequentially.

## Preconditions

- Each of the ten contender folders must already contain a package that passes
  `scripts.validate_contender`.
- Use a **new, empty SQLite database for each full pipeline run**. This prevents
  old idempotency keys and prior task records from being mistaken for fresh work.
- Start Ollama and ensure the selected model is already available locally.
- Install Node.js and the Chromium/browser dependencies used by the existing QA
  scripts. The runner does not install packages or download a model.

## Run

```bash
python -m scripts.run_production_pipeline \
  --db artifacts/production-run-001.sqlite3 \
  --workspace game/contenders \
  --model qwen2.5-coder:7b
```

Use a new database filename for the next run. To omit provisional AI scorecards:

```bash
python -m scripts.run_production_pipeline \
  --db artifacts/production-run-002.sqlite3 \
  --workspace game/contenders \
  --skip-judging
```

## Ordered stages

1. Static package preflight across all ten studios.
2. Four specialist contributions and one lead synthesis for each studio.
3. Ten cross-studio lead-to-lead peer reviews.
4. Evidence-based revisions. Each contender must pass package validation,
   JavaScript syntax checking, Chromium smoke checks, and automated input
   simulation before its revision is accepted. Failed checks are fed back into
   a bounded revision retry loop.
5. Evidence-labelled provisional final judging (unless skipped).

The stages are sequential. A failed or timed-out stage stops the pipeline;
later stages do not run. The runner uses the same SQLite queue for all stages.

## Measurement and honesty

The runner writes
`game/contenders/workforce/PRODUCTION_PIPELINE_REPORT.json` incrementally.
It records stage order, exit status, duration, short output tails, overall
status, and explicit acceptance labels. A failed run remains recorded as failed
and can be diagnosed without treating later stages as complete.

A passing automated run does **not** mean human playtesting occurred. It does
not certify target-hardware frame rate, long-session stability, multiplayer,
or a final integrated release. AI peer review is not independent human review.
The final scorecards are provisional and evidence-labelled.

The production runner itself is a coordinator. It launches bounded local
commands and uses the configured local Ollama backend; it is not a cloud daemon
and does not provision services.

## Automated integration trial

`tests/test_production_pipeline_integration.py` drives all ten studios through
the same coordinator with a deterministic fake model backend. It verifies
completion of 80 queue tasks (50 specialist/lead tasks, 10 peer reviews, 10
revisions, and 10 scorecards) and checks the expected artifacts for every
studio. Browser and simulation results are deterministic test doubles in this
integration test; they are not actual browser playtests.

A separate real-model trial still requires a machine with Ollama and the
browser dependencies installed. Run the command above on that machine and
retain the resulting `PRODUCTION_PIPELINE_REPORT.json`. Record actual duration,
failed attempts, model errors, browser checks, and any studios that need
manual attention. Do not label a fake-backend CI run as a real inference trial.
