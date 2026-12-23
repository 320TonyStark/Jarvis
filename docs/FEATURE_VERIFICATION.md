# Feature verification contracts

The scoped Godot implementation runner now requires an acceptance contract
authored independently of the model-generated source. A package cannot be
published merely because its JSON envelope is valid or because Godot can open
the project.

## Contract format

Create a JSON file outside the generated script set:

```json
{
  "schema_version": 1,
  "files": {
    "scripts/city_hud.gd": {
      "required_symbols": ["_ready", "_process", "_unhandled_input"],
      "required_tokens": [
        "Engine.get_frames_per_second()",
        "get_viewport().set_input_as_handled()"
      ],
      "forbidden_tokens": [
        "Clock.get_real_time",
        "toggle_visibility"
      ]
    }
  },
  "behavior_test": "tests/performance_monitor_test.gd"
}
```

The `files` keys must exactly match the implementation paths selected on the
command line. Every selected file needs at least one required function or
required token. Tokens are literal source checks; function names are checked
as GDScript function declarations. Empty or pass-only functions are rejected.

The behavior test must be an existing `.gd` file inside the Godot project. It
must not be one of the files being generated. Write it independently of the
model output as a `SceneTree` test script containing at least one GDScript
`assert(...)`. Assertions should exercise the requested feature's observable
behavior, not merely assert a constant or appear only in comments. The loader
rejects trivial/comment-only assertions and limits the source to 64 KB. The
scoped model receives this source as a read-only executable specification; it
cannot modify or include the test in its output. Exit with a non-zero code when
a behavior check fails. The sandbox executes this script after editor import
and the headless scene smoke test. Its exit status and engine errors determine
whether publication is allowed.

## Run

```bash
python3 -m scripts.run_godot_implementation \
  --objective "Implement the requested feature" \
  --paths scripts/city_hud.gd \
  --contract /path/to/feature-contract.json
```

The runner performs these gates in order:

1. Validate the selected source paths and independent contract.
2. Generate complete replacement files.
3. Check required symbols/tokens, forbidden tokens, and empty functions.
4. Stage the generated files in a temporary project copy.
5. Run Godot editor import and headless scene startup in Bubblewrap.
6. Execute the independent behavior test in the same isolated sandbox.
7. If an independent static check or a Godot-reported script/parse error
   fails, make at most one focused repair generation and rerun every gate.
   Infrastructure failures do not trigger a model repair.
8. Publish only after every gate passes and the original files still match
   their generation-time hashes.

Ollama responses that report truncation or an incomplete generation are
rejected. A single bounded repair attempt is available for contract failures
and Godot script/parse errors; sandbox infrastructure failures are surfaced
without wasting another generation. `OLLAMA_NUM_PREDICT` can raise the output budget from its default;
the accepted range is 256–32768 tokens.

The GitHub Godot workflow also runs a small project-resource check through
the same Bubblewrap sandbox and behavior-test execution path before its normal
editor-import and headless-scene checks. This guards the isolation runner itself
without depending on the not-yet-implemented F8 overlay.

## What a pass means

A pass means the explicit static contract matched and the named independent
Godot test script exited successfully in the sandbox, in addition to project
import and scene startup. It does **not** prove that every aspect of the
feature is correct, that the UI looks good, that controls feel natural, or
that the game meets a frame-rate target. Those require additional independent
tests, visual review, human playtesting, and target-device benchmarks.

Contracts are deliberately explicit rather than inferred from a model's own
summary or self-authored checklist. The model does not get to define what
counts as success for the change it is implementing.

## First end-to-end feature challenge: HUD performance monitor

The repository includes an independent test and contract for the first real
feature verification challenge:

- Test: `game/Godot/tests/performance_monitor_test.gd`
- Contract: `game/Godot/tests/performance_monitor_contract.json`
- Target: `game/Godot/scripts/city_hud.gd`

From the repository root, after checking out the feature-verification branch
(and its PR #133 dependency), run:

```bash
export OLLAMA_HOST="http://127.0.0.1:11434"
export OLLAMA_MODEL="qwen2.5-coder:1.5b"
export OLLAMA_TIMEOUT=900
export OLLAMA_NUM_PREDICT=10000
export GODOT_EXECUTABLE="$HOME/Godot/Godot_v4.8-stable_linux.x86_64"

python3 -m scripts.run_godot_implementation \
  --objective "Implement a reliable F8 performance overlay in the city HUD. Create and attach a performance label that starts hidden. F8 toggles it on and off without requiring the mouse button. While visible, show Engine FPS and frame time in milliseconds. Use Godot 4.8 APIs, ignore key echo, mark the input handled, and preserve the existing cash, status, and hint HUD behavior." \
  --paths scripts/city_hud.gd \
  --contract game/Godot/tests/performance_monitor_contract.json
```

The independent test instantiates the actual HUD scene, checks that the
performance label exists and is attached/initially hidden, sends F8 key events,
checks visibility toggling, and checks that FPS and frame-time text are shown.
A successful result is still a headless behavior test, not a substitute for
testing the Chromebook's physical keyboard and visual layout.
