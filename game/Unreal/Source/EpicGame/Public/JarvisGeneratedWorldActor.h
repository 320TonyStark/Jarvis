#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JarvisGeneratedWorldActor.generated.h"

class UInstancedStaticMeshComponent;
class USceneComponent;
class FJsonObject;

/**
 * Builds a deterministic, collision-enabled greybox from a validated Jarvis
 * GameSpec. Greybox geometry is a construction scaffold, not final art.
 */
UCLASS()
class EPICGAME_API AJarvisGeneratedWorldActor : public AActor
{
    GENERATED_BODY()

public:
    AJarvisGeneratedWorldActor();

    /** Returns false when the JSON or required Unreal primitives are invalid. */
    bool BuildFromGameSpecJson(const FString& JsonText);

    UFUNCTION(BlueprintPure, Category = "Jarvis|Generation")
    int32 GetGeneratedRegionCount() const { return GeneratedRegionCount; }

    UFUNCTION(BlueprintPure, Category = "Jarvis|Generation")
    int32 GetGeneratedEntityCount() const { return GeneratedEntityCount; }

    UFUNCTION(BlueprintPure, Category = "Jarvis|Generation")
    int32 GetGeneratedObjectiveCount() const { return GeneratedObjectiveCount; }

private:
    void AddBlock(UInstancedStaticMeshComponent* Component, const FVector& Location, const FVector& Scale);

    UPROPERTY(VisibleAnywhere, Category = "Jarvis|Generation")
    TObjectPtr<USceneComponent> SceneRoot;

    UPROPERTY(VisibleAnywhere, Category = "Jarvis|Generation")
    TObjectPtr<UInstancedStaticMeshComponent> EnvironmentInstances;

    UPROPERTY(VisibleAnywhere, Category = "Jarvis|Generation")
    TObjectPtr<UInstancedStaticMeshComponent> EntityInstances;

    int32 GeneratedRegionCount = 0;
    int32 GeneratedEntityCount = 0;
    int32 GeneratedObjectiveCount = 0;
};
