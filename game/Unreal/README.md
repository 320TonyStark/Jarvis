# Jarvis UE5 production project

**Engine target:** Unreal Engine 5.9  
**Project:** `EpicGame.uproject`  
**Project type:** C++ desktop game starter

This is the first real engine-specific source scaffold in the repository. It is intentionally a small foundation, not a finished game.

## Included foundation

- UE 5.9 project descriptor and game/editor C++ targets.
- C++ first-person character with capsule collision and a camera attached at eye height.
- WASD movement, mouse-look, and Space jump using project input configuration.
- A simple runtime test floor and four landmark blocks using Unreal's built-in cube mesh.
- A GameMode that spawns the first-person character and a simple test objective.\n- An E-key interaction trace: look at the test console within roughly five metres and press E to activate it. The console disappears and displays an objective-complete message.

## Controls

| Input | Action |
|---|---|
| W / A / S / D | Move |
| Mouse | Look |
| Space | Jump |\n| E | Interact with the test console you are looking at |

## Open and build

1. Install Unreal Engine **5.9** and the C++ toolchain required by your operating system.
2. Open `EpicGame.uproject` in Unreal Editor.
3. Allow Unreal to generate project files and compile the `EpicGame` module.
4. Launch the project. The configured engine Entry map is used as a lightweight startup map; the GameMode creates the test floor and landmarks at runtime.

If Unreal reports that project files need to be generated, use the editor's prompt or the platform's Unreal project-file generation command. Do not change the pinned engine version without updating the project descriptor and running the verification steps again.

## Verification status

The repository can validate the project descriptor, expected source files, and configured controls without Unreal installed. That is **structural validation only**. A real Unreal Editor compile, launch, packaged build, input test, and FPS benchmark still need to be run on a machine with UE 5.9 installed. No such engine build is claimed by this commit.

## Next vertical-slice tasks

1. Add a dedicated authored test map and lighting pass.
2. Replace the temporary test console with the first designed gameplay activity.
3. Add automated in-engine functional tests and a documented manual test checklist.
4. Establish the minimum reference hardware and profile before performance optimization.
