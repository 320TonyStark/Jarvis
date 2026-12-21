# Jarvis V1.2 beta — human acceptance test

This is a pre-release test build, not the published V1.2 release. The beta installer is built by GitHub Actions on this pull request and is not published to GitHub Releases.

## What is being tested
- Jarvis Desktop installs and launches in the ChromeOS Linux environment.
- The local service starts on loopback and the browser UI opens.
- Ollama connectivity and the default local worker can be checked.
- The V1.2 creative-first content policy is exercised with ordinary, safe test prompts.
- Task creation, status updates, results, and restart persistence behave correctly.

The beta does not claim that Unreal Engine is installed or run on the Chromebook. Unreal compilation and packaging must happen on the separate Jarvis build worker/host that has UE 5.9 installed. That worker's availability and a real packaged-game build must be demonstrated independently.

## Get the beta installer
1. Open this pull request and wait for the Build Jarvis Desktop installers check to finish successfully.
2. Open the successful workflow run from the pull request's Checks tab.
3. In the run's Artifacts section, download jarvis-downloads. This ZIP contains the Debian installer and Jarvis.html.
4. For Chromebook, use the Debian package, not the AppImage.
5. Extract the ZIP. Move the extracted .deb file into Linux files in the ChromeOS Files app.

The beta package version is 1.2.0~beta.PRNUMBER. It is a beta-only package identifier and does not create a GitHub Release.

## Chromebook installation
Open ChromeOS Terminal and run the command using the exact filename from the extracted folder:

    sudo apt install ./jarvis-desktop_1.2.0~beta.PRNUMBER_amd64.deb

Replace PRNUMBER with the pull request number in the filename. Keep your existing Jarvis data directory intact.

Launch Jarvis from the Chromebook app launcher under Linux apps. The app requires Python 3.10+ and a working local Ollama service/model; these are not bundled in the package. The default model in the install guide is qwen2.5-coder:1.5b.

To stop the app, use the Stop Jarvis Desktop launcher entry or run:

    jarvis-stop

## Human test checklist
Report each item as PASS, FAIL, or NOT TESTED.
- [ ] Debian package installs without dependency or dpkg errors.
- [ ] Jarvis appears in the Linux apps launcher.
- [ ] Jarvis launches and opens its local browser interface.
- [ ] The UI loads without a blank page or repeated error.
- [ ] Ollama is detected and a small task can be submitted.
- [ ] Task status changes are visible and a result is returned.
- [ ] A completed task remains visible after restarting Jarvis.
- [ ] A harmless creative prompt involving fictional horror, comedy, or dramatic conflict is not incorrectly blocked.
- [ ] A normal non-sensitive coding/planning task completes.
- [ ] Stop and relaunch work without leaving a stale service process.

Do not paste passwords, tokens, private project files, or personal data into test reports. Include exact error text with secrets removed.

## Feedback template
Device / Chromebook model:
ChromeOS version:
Linux environment enabled: yes/no
Python version:
Ollama installed and running: yes/no
Jarvis beta package version:
Install: PASS / FAIL
Launch: PASS / FAIL
Browser UI: PASS / FAIL
Ollama connection: PASS / FAIL
Task submission/result: PASS / FAIL
Restart persistence: PASS / FAIL
Creative prompt handling: PASS / FAIL
What worked:
What failed:
Exact error message (remove secrets):
What felt confusing or slow:

## Known limits
- This beta installer artifact from GitHub Actions expires after 30 days.
- CI package inspection is not the same as installation on your Chromebook.
- The Chromebook test validates Jarvis Desktop, not Unreal Engine.
- Unreal 5.9 compile, packaged-game launch, game playtest, and FPS measurements require the separate Unreal-capable Jarvis build host and are not claimed by this beta package.
- The content policy is not infallible. Local image/audio/video analyzers remain separate optional components and need their own real-media acceptance tests.