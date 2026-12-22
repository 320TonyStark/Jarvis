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
    "Source/EpicGame/Public/JarvisGameSpecSubsystem.h",
    "Source/EpicGame/Private/JarvisGameSpecSubsystem.cpp",
    "Source/EpicGame/Public/JarvisGeneratedWorldActor.h",
    "Source/EpicGame/Private/JarvisGeneratedWorldActor.cpp",
    "Source/EpicGame/Public/JarvisMissionSubsystem.h",
    "Source/EpicGame/Private/JarvisMissionSubsystem.cpp",
    "Content/Python/import_jarvis_assets.py",
)


def validate():
    missing = [path for path in REQUIRED if not (PROJECT / path).is_file()]
    if missing:
        raise AssertionError(f"Missing UE project files: {missing}")

    descriptor = json.loads((PROJECT / "EpicGame.uproject").read_text(encoding="utf-8"))
    assert descriptor["EngineAssociation"] == "5.9"
    assert any(module["Name"] == "EpicGame" for module in descriptor["Modules"])

    engine_config = (PROJECT / "Config/DefaultEngine.ini").read_text(encoding="utf-8")
    assert "GameDefaultMap=/Engine/Maps/Entry" in engine_config
    assert "GlobalDefaultGameMode=/Script/EpicGame.EpicGameMode" in engine_config

    input_config = (PROJECT / "Config/DefaultInput.ini").read_text(encoding="utf-8")
    for required_binding in (
        'AxisName="MoveForward",Scale=1.000000,Key=W',
        'AxisName="MoveForward",Scale=-1.000000,Key=S',
        'AxisName="MoveRight",Scale=-1.000000,Key=A',
        'AxisName="MoveRight",Scale=1.000000,Key=D',
        'AxisName="Turn",Scale=1.000000,Key=MouseX',
        'AxisName="LookUp",Scale=-1.000000,Key=MouseY',
        'ActionName="Jump",Key=SpaceBar',
        'ActionName="Interact",Key=E',
    ):
        assert required_binding in input_config, f"Missing input binding: {required_binding}"

    character = (PROJECT / "Source/EpicGame/Private/EpicGameCharacter.cpp").read_text(encoding="utf-8")
    for required_feature in (
        'BindAxis(TEXT("MoveForward")',
        'BindAxis(TEXT("MoveRight")',
        'BindAxis(TEXT("Turn")',
        'BindAxis(TEXT("LookUp")',
        'BindAction(TEXT("Jump")',
        'BindAction(TEXT("Interact")',
        "MoveForward",
        "MoveRight",
        "LineTraceSingleByChannel",
        "APrototypeInteractableActor",
    ):
        assert required_feature in character, f"Missing character feature: {required_feature}"

    game_mode = (PROJECT / "Source/EpicGame/Private/EpicGameMode.cpp").read_text(encoding="utf-8")
    assert "DefaultPawnClass = AEpicGameCharacter::StaticClass()" in game_mode
    assert "SpawnActor<AStaticMeshActor>" in game_mode
    assert "SpawnActor<APrototypeInteractableActor>" in game_mode
    assert "UJarvisGameSpecSubsystem" in game_mode
    assert "BuildFromGameSpecJson" in game_mode
    assert "InitializeFromGameSpecJson" in game_mode

    interactable = (PROJECT / "Source/EpicGame/Private/PrototypeInteractableActor.cpp").read_text(encoding="utf-8")
    assert "Objective complete" in interactable
    assert "SetActorHiddenInGame(true)" in interactable
    assert "SetActorEnableCollision(false)" in interactable

    build_rules = (PROJECT / "Source/EpicGame/EpicGame.Build.cs").read_text(encoding="utf-8")
    assert '"Json"' in build_rules and '"JsonUtilities"' in build_rules

    spec_header = (PROJECT / "Source/EpicGame/Public/JarvisGameSpecSubsystem.h").read_text(encoding="utf-8")
    spec_source = (PROJECT / "Source/EpicGame/Private/JarvisGameSpecSubsystem.cpp").read_text(encoding="utf-8")
    for required_api in ("LoadGameSpec", "HasRequestedSystem", "GetRequestedSystems"):
        assert required_api in spec_header and required_api in spec_source
    for safety_check in ("MaxGameSpecBytes", "GetCleanFilename", "MinSupportedSchemaVersion", "MaxSupportedSchemaVersion", "SchemaVersion != 2.0", 'TryGetArrayField(TEXT("entities")', "EntityKind"):
        assert safety_check in spec_source
    assert "Saved" in spec_source and "Jarvis" in spec_source

    world_builder = (PROJECT / "Source/EpicGame/Private/JarvisGeneratedWorldActor.cpp").read_text(encoding="utf-8")
    for generated_feature in ("BuildFromGameSpecJson", "MaxGeneratedRegions", "MaxGeneratedEntities", "MaxGeneratedObjectives", "AddInstance", "SpawnActor<APrototypeInteractableActor>", "CompletedCount", "schemaVersion"):
        assert generated_feature in world_builder, f"Missing generated-world feature: {generated_feature}"
    assert 'TryGetObjectField(TEXT("gameSpec")' in world_builder

    mission_header = (PROJECT / "Source/EpicGame/Public/JarvisMissionSubsystem.h").read_text(encoding="utf-8")
    mission_source = (PROJECT / "Source/EpicGame/Private/JarvisMissionSubsystem.cpp").read_text(encoding="utf-8")
    for mission_feature in ("InitializeFromGameSpecJson", "CompleteObjective", "SaveProgress", "LoadProgress", "MaxProgressBytes", "MaxMissionObjectives", "MaxObjectiveDescriptionChars", "Progress.json", "completedObjectives", "SavedPrompt"):
        assert mission_feature in mission_header + mission_source, f"Missing mission feature: {mission_feature}"
    assert "CompleteObjective(ObjectiveIndex)" in interactable
    return True


if __name__ == "__main__":
    validate()
    print("PASS: UE 5.9 project structure, controls, GameSpec v1/v2 bridge, and data-driven greybox construction are present.")
    print("NOTE: This is structural validation only—not an Unreal C++ compile or runtime test.")
