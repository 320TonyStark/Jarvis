#!/usr/bin/env python3
"""Offline structural checks for the hand-authored Unreal project scaffold.

These checks do not compile Unreal C++, launch the editor, or prove runtime behavior.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "game" / "Unreal"
REQUIRED = (
    "EpicGame.uproject",
    "Config/DefaultEngine.ini",
    "Config/DefaultInput.ini",
    "Source/EpicGame.Target.cs",
    "Source/EpicGameEditor.Target.cs",
    "Source/EpicGame/EpicGame.Build.cs",
    "Source/EpicGame/Public/EpicGameCharacter.h",
    "Source/EpicGame/Private/EpicGameCharacter.cpp",
    "Source/EpicGame/Public/EpicGameMode.h",
    "Source/EpicGame/Private/EpicGameMode.cpp",
    "Source/EpicGame/Public/PrototypeInteractableActor.h",
    "Source/EpicGame/Private/PrototypeInteractableActor.cpp",
)

def validate():
    missing = [path for path in REQUIRED if not (PROJECT / path).is_file()]
    if missing:
        raise AssertionError(f"Missing UE project files: {missing}")

    descriptor = json.loads((PROJECT / "EpicGame.uproject").read_text(encoding="utf-8"))
    assert descriptor["EngineAssociation"] == "5.9"
    assert any(module["Name"] == "EpicGame" for module in descriptor["Modules"])

    input_config = (PROJECT / "Config/DefaultInput.ini").read_text(encoding="utf-8")
    for required_binding in ('Key=W', 'Key=A', 'Key=S', 'Key=D', 'Key=MouseX',
                             'Key=MouseY', 'Key=SpaceBar', 'Key=E'):
        assert required_binding in input_config, f"Missing input binding: {required_binding}"

    character = (PROJECT / "Source/EpicGame/Private/EpicGameCharacter.cpp").read_text(encoding="utf-8")
    for required_feature in ("MoveForward", "MoveRight", "Turn", "LookUp", "Jump"):
        assert required_feature in character, f"Missing character feature: {required_feature}"

    game_mode = (PROJECT / "Source/EpicGame/Private/EpicGameMode.cpp").read_text(encoding="utf-8")
    assert "DefaultPawnClass = AEpicGameCharacter::StaticClass()" in game_mode
    assert "SpawnActor<AStaticMeshActor>" in game_mode
    assert "SpawnActor<APrototypeInteractableActor>" in game_mode

    interactable = (PROJECT / "Source/EpicGame/Private/PrototypeInteractableActor.cpp").read_text(encoding="utf-8")
    assert "Objective complete" in interactable
    assert "LineTraceSingleByChannel" in character
    return True

if __name__ == "__main__":
    validate()
    print("PASS: UE 5.9 project descriptor, source layout, input bindings, and starter gameplay wiring are present.")
    print("NOTE: This is not an Unreal C++ compile or runtime test.")
