#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "JarvisMissionSubsystem.generated.h"

/** Sequential objective state and local save/load for the first generated-game slice. */
UCLASS()
class EPICGAME_API UJarvisMissionSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    bool InitializeFromGameSpecJson(const FString& JsonText);
    bool CompleteObjective(int32 ObjectiveIndex);

    UFUNCTION(BlueprintPure, Category = "Jarvis|Missions")
    int32 GetCompletedObjectiveCount() const { return CompletedObjectiveCount; }

    UFUNCTION(BlueprintPure, Category = "Jarvis|Missions")
    int32 GetTotalObjectiveCount() const { return ObjectiveDescriptions.Num(); }

    UFUNCTION(BlueprintPure, Category = "Jarvis|Missions")
    bool AreAllObjectivesComplete() const { return CompletedObjectiveCount >= ObjectiveDescriptions.Num(); }

private:
    bool SaveProgress() const;
    void LoadProgress();

    TArray<FString> ObjectiveDescriptions;
    int32 CompletedObjectiveCount = 0;
    int64 GameSeed = 0;
    FString GamePrompt;
};
