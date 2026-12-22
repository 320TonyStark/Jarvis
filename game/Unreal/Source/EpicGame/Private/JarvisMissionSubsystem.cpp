#include "JarvisMissionSubsystem.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
    constexpr int64 MaxProgressBytes = 64 * 1024;
    constexpr int32 ProgressSchemaVersion = 1;
    constexpr int32 MaxMissionObjectives = 64;
    constexpr int32 MaxObjectiveDescriptionChars = 2048;
}

bool UJarvisMissionSubsystem::InitializeFromGameSpecJson(const FString& JsonText)
{
    ObjectiveDescriptions.Reset();
    CompletedObjectiveCount = 0;
    GameSeed = 0;
    GamePrompt.Reset();

    TSharedPtr<FJsonObject> Root;
    const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
    if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis mission subsystem rejected invalid GameSpec JSON."));
        return false;
    }

    const TSharedPtr<FJsonObject>* WrappedSpec = nullptr;
    if (Root->TryGetObjectField(TEXT("gameSpec"), WrappedSpec) && WrappedSpec && WrappedSpec->IsValid())
    {
        Root = *WrappedSpec;
    }

    const TSharedPtr<FJsonObject>* Design = nullptr;
    const TSharedPtr<FJsonObject>* Source = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Objectives = nullptr;
    if (!Root->TryGetObjectField(TEXT("source"), Source) || !Source || !Source->IsValid() ||
        !(*Source)->TryGetStringField(TEXT("prompt"), GamePrompt) || GamePrompt.TrimStartAndEnd().IsEmpty() ||
        !Root->TryGetObjectField(TEXT("design"), Design) || !Design || !Design->IsValid())
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis mission subsystem requires a design object."));
        return false;
    }

    (*Design)->TryGetArrayField(TEXT("objectives"), Objectives);
    if (Objectives && Objectives->Num() > MaxMissionObjectives)
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis mission objective count exceeds the limit of %d."), MaxMissionObjectives);
        return false;
    }
    if (Objectives)
    {
        for (const TSharedPtr<FJsonValue>& Value : *Objectives)
        {
            const TSharedPtr<FJsonObject> Objective = Value.IsValid() ? Value->AsObject() : nullptr;
            FString Description;
            if (!Objective.IsValid() || !Objective->TryGetStringField(TEXT("description"), Description) ||
                Description.TrimStartAndEnd().IsEmpty() || Description.Len() > MaxObjectiveDescriptionChars)
            {
                UE_LOG(LogTemp, Error, TEXT("Jarvis mission subsystem found a malformed objective."));
                return false;
            }
            ObjectiveDescriptions.Add(Description);
        }
    }

    double SeedValue = 0.0;
    if (Root->TryGetNumberField(TEXT("seed"), SeedValue))
    {
        if (!FMath::IsFinite(SeedValue) || SeedValue < 0.0 ||
            SeedValue > static_cast<double>(MAX_int64) ||
            !FMath::IsNearlyEqual(SeedValue, FMath::RoundToDouble(SeedValue)))
        {
            UE_LOG(LogTemp, Error, TEXT("Jarvis mission subsystem rejected an invalid game seed."));
            return false;
        }
        GameSeed = static_cast<int64>(SeedValue);
    }
    LoadProgress();

    UE_LOG(LogTemp, Log, TEXT("Jarvis mission initialized: %d objectives, %d already complete."),
        ObjectiveDescriptions.Num(), CompletedObjectiveCount);
    return true;
}

bool UJarvisMissionSubsystem::CompleteObjective(int32 ObjectiveIndex)
{
    if (ObjectiveIndex < 0 || ObjectiveIndex >= ObjectiveDescriptions.Num() ||
        ObjectiveIndex != CompletedObjectiveCount)
    {
        return false;
    }

    ++CompletedObjectiveCount;
    if (!SaveProgress())
    {
        UE_LOG(LogTemp, Warning, TEXT("Jarvis objective completed, but local progress could not be saved."));
    }
    return true;
}

bool UJarvisMissionSubsystem::SaveProgress() const
{
    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Jarvis"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    const FString FilePath = FPaths::Combine(Directory, TEXT("Progress.json"));

    TSharedRef<FJsonObject> Progress = MakeShared<FJsonObject>();
    Progress->SetNumberField(TEXT("schemaVersion"), ProgressSchemaVersion);
    Progress->SetNumberField(TEXT("seed"), static_cast<double>(GameSeed));
    Progress->SetNumberField(TEXT("completedObjectives"), CompletedObjectiveCount);
    Progress->SetNumberField(TEXT("totalObjectives"), ObjectiveDescriptions.Num());
    Progress->SetStringField(TEXT("prompt"), GamePrompt);

    FString Output;
    const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
    if (!FJsonSerializer::Serialize(Progress, Writer))
    {
        return false;
    }
    return FFileHelper::SaveStringToFile(Output, *FilePath);
}

void UJarvisMissionSubsystem::LoadProgress()
{
    const FString FilePath = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Jarvis"), TEXT("Progress.json"));
    const int64 FileSize = IFileManager::Get().FileSize(*FilePath);
    if (FileSize <= 0 || FileSize > MaxProgressBytes)
    {
        return;
    }

    FString JsonText;
    if (!FFileHelper::LoadFileToString(JsonText, *FilePath))
    {
        return;
    }

    TSharedPtr<FJsonObject> Progress;
    const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
    if (!FJsonSerializer::Deserialize(Reader, Progress) || !Progress.IsValid())
    {
        UE_LOG(LogTemp, Warning, TEXT("Jarvis ignored malformed local mission progress."));
        return;
    }

    double Version = 0.0;
    double SavedSeed = 0.0;
    double SavedTotal = 0.0;
    double SavedCompleted = 0.0;
    FString SavedPrompt;
    if (!Progress->TryGetNumberField(TEXT("schemaVersion"), Version) ||
        Version != ProgressSchemaVersion ||
        !Progress->TryGetNumberField(TEXT("seed"), SavedSeed) ||
        !Progress->TryGetNumberField(TEXT("totalObjectives"), SavedTotal) ||
        !Progress->TryGetNumberField(TEXT("completedObjectives"), SavedCompleted) ||
        !Progress->TryGetStringField(TEXT("prompt"), SavedPrompt) ||
        !FMath::IsNearlyEqual(SavedSeed, static_cast<double>(GameSeed)) ||
        !FMath::IsNearlyEqual(SavedTotal, static_cast<double>(ObjectiveDescriptions.Num())) ||
        SavedCompleted < 0.0 || SavedCompleted > static_cast<double>(ObjectiveDescriptions.Num()) ||
        !FMath::IsNearlyEqual(SavedCompleted, FMath::RoundToDouble(SavedCompleted)) ||
        SavedPrompt != GamePrompt)
    {
        UE_LOG(LogTemp, Log, TEXT("Jarvis ignored mission progress from a different game specification."));
        return;
    }

    CompletedObjectiveCount = FMath::Clamp(
        static_cast<int32>(SavedCompleted), 0, ObjectiveDescriptions.Num());
}
