#include "JarvisGameSpecSubsystem.h"

#include "HAL/FileManager.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
    constexpr int64 MaxGameSpecBytes = 2 * 1024 * 1024;
    constexpr int32 MinSupportedSchemaVersion = 1;
    constexpr int32 MaxSupportedSchemaVersion = 2;
}

bool UJarvisGameSpecSubsystem::LoadGameSpec(const FString& FileName)
{
    bGameSpecLoaded = false;
    LoadedGameSpec.Reset();
    LoadedGameSpecJson.Reset();

    // Keep imports inside the project's Saved/Jarvis folder. Reject traversal,
    // absolute paths, and nested paths rather than trusting a generated filename.
    if (FileName.IsEmpty() || FPaths::GetCleanFilename(FileName) != FileName ||
        FileName == TEXT(".") || FileName == TEXT(".."))
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec rejected an unsafe file name."));
        return false;
    }

    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Jarvis"));
    const FString FullPath = FPaths::Combine(Directory, FileName);
    IFileManager::Get().MakeDirectory(*Directory, true);

    const int64 FileSize = IFileManager::Get().FileSize(*FullPath);
    if (FileSize <= 0 || FileSize > MaxGameSpecBytes)
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec file missing, empty, or over 2 MiB: %s"), *FullPath);
        return false;
    }

    FString JsonText;
    if (!FFileHelper::LoadFileToString(JsonText, *FullPath))
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec could not read: %s"), *FullPath);
        return false;
    }

    TSharedPtr<FJsonObject> Parsed;
    const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
    if (!FJsonSerializer::Deserialize(Reader, Parsed) || !Parsed.IsValid())
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec contains invalid JSON."));
        return false;
    }

    // The detailed planner export is a { gameSpec, buildPlan } envelope.
    // Only the validated GameSpec payload is passed to runtime consumers.
    const TSharedPtr<FJsonObject>* WrappedSpec = nullptr;
    if (Parsed->TryGetObjectField(TEXT("gameSpec"), WrappedSpec) && WrappedSpec && WrappedSpec->IsValid())
    {
        Parsed = *WrappedSpec;
    }

    double SchemaVersion = 0.0;
    const TSharedPtr<FJsonObject>* Source = nullptr;
    const TSharedPtr<FJsonObject>* Design = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Systems = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Entities = nullptr;
    FString Prompt;

    if (!Parsed->TryGetNumberField(TEXT("schemaVersion"), SchemaVersion) ||
        (SchemaVersion < MinSupportedSchemaVersion || SchemaVersion > MaxSupportedSchemaVersion ||
            (SchemaVersion != 1.0 && SchemaVersion != 2.0)) ||
        !Parsed->TryGetObjectField(TEXT("source"), Source) ||
        !Source || !Source->IsValid() ||
        !(*Source)->TryGetStringField(TEXT("prompt"), Prompt) || Prompt.TrimStartAndEnd().IsEmpty() ||
        !Parsed->TryGetObjectField(TEXT("design"), Design) ||
        !Design || !Design->IsValid() ||
        !(*Design)->TryGetArrayField(TEXT("systems"), Systems) || !Systems ||
        !(*Design)->TryGetArrayField(TEXT("entities"), Entities) || !Entities)
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec failed schema validation (supported versions: %d-%d)."), MinSupportedSchemaVersion, MaxSupportedSchemaVersion);
        return false;
    }

    for (const TSharedPtr<FJsonValue>& SystemValue : *Systems)
    {
        const TSharedPtr<FJsonObject> System = SystemValue.IsValid() ? SystemValue->AsObject() : nullptr;
        FString SystemId;
        if (!System.IsValid() || !System->TryGetStringField(TEXT("id"), SystemId) || SystemId.IsEmpty())
        {
            UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec contains a malformed system entry."));
            return false;
        }
    }

    for (const TSharedPtr<FJsonValue>& EntityValue : *Entities)
    {
        const TSharedPtr<FJsonObject> Entity = EntityValue.IsValid() ? EntityValue->AsObject() : nullptr;
        FString EntityId;
        FString EntityKind;
        if (!Entity.IsValid() ||
            !Entity->TryGetStringField(TEXT("id"), EntityId) || EntityId.IsEmpty() ||
            !Entity->TryGetStringField(TEXT("kind"), EntityKind) || EntityKind.IsEmpty())
        {
            UE_LOG(LogTemp, Error, TEXT("Jarvis GameSpec contains a malformed entity entry."));
            return false;
        }
    }

    LoadedGameSpec = Parsed;
    LoadedGameSpecJson = JsonText;
    bGameSpecLoaded = true;
    UE_LOG(LogTemp, Log, TEXT("Jarvis loaded GameSpec v%.0f with %d requested systems."),
        SchemaVersion, Systems->Num());
    return true;
}

bool UJarvisGameSpecSubsystem::HasRequestedSystem(FName SystemId) const
{
    if (!bGameSpecLoaded || !LoadedGameSpec.IsValid() || SystemId.IsNone())
    {
        return false;
    }

    const TSharedPtr<FJsonObject>* Design = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Systems = nullptr;
    if (!LoadedGameSpec->TryGetObjectField(TEXT("design"), Design) || !Design ||
        !(*Design)->TryGetArrayField(TEXT("systems"), Systems) || !Systems)
    {
        return false;
    }

    for (const TSharedPtr<FJsonValue>& Value : *Systems)
    {
        const TSharedPtr<FJsonObject> System = Value.IsValid() ? Value->AsObject() : nullptr;
        FString Id;
        if (System.IsValid() && System->TryGetStringField(TEXT("id"), Id) &&
            FName(*Id).IsEqual(SystemId, ENameCase::IgnoreCase))
        {
            return true;
        }
    }
    return false;
}

TArray<FName> UJarvisGameSpecSubsystem::GetRequestedSystems() const
{
    TArray<FName> Result;
    if (!bGameSpecLoaded || !LoadedGameSpec.IsValid())
    {
        return Result;
    }

    const TSharedPtr<FJsonObject>* Design = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Systems = nullptr;
    if (!LoadedGameSpec->TryGetObjectField(TEXT("design"), Design) || !Design ||
        !(*Design)->TryGetArrayField(TEXT("systems"), Systems) || !Systems)
    {
        return Result;
    }

    for (const TSharedPtr<FJsonValue>& Value : *Systems)
    {
        const TSharedPtr<FJsonObject> System = Value.IsValid() ? Value->AsObject() : nullptr;
        FString Id;
        if (System.IsValid() && System->TryGetStringField(TEXT("id"), Id) && !Id.IsEmpty())
        {
            Result.AddUnique(FName(*Id));
        }
    }
    return Result;
}
