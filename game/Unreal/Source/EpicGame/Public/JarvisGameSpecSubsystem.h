#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "JarvisGameSpecSubsystem.generated.h"

class FJsonObject;

/**
 * Loads and validates the prompt-derived design artifact produced by Jarvis.
 * The runtime consumes data, not generated C++ or executable Blueprint code.
 */
UCLASS()
class EPICGAME_API UJarvisGameSpecSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    /** Load Saved/Jarvis/GameSpec.json, or another filename inside Saved/Jarvis. */
    UFUNCTION(BlueprintCallable, Category = "Jarvis|Game Generation")
    bool LoadGameSpec(const FString& FileName = TEXT("GameSpec.json"));

    UFUNCTION(BlueprintPure, Category = "Jarvis|Game Generation")
    bool IsGameSpecLoaded() const { return bGameSpecLoaded; }

    UFUNCTION(BlueprintPure, Category = "Jarvis|Game Generation")
    bool HasRequestedSystem(FName SystemId) const;

    UFUNCTION(BlueprintPure, Category = "Jarvis|Game Generation")
    TArray<FName> GetRequestedSystems() const;

    UFUNCTION(BlueprintPure, Category = "Jarvis|Game Generation")
    FString GetLoadedGameSpecJson() const { return LoadedGameSpecJson; }

private:
    TSharedPtr<FJsonObject> LoadedGameSpec;
    FString LoadedGameSpecJson;
    bool bGameSpecLoaded = false;
};
