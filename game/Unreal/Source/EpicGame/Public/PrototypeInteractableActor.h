#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PrototypeInteractableActor.generated.h"

class UStaticMeshComponent;

UCLASS()
class EPICGAME_API APrototypeInteractableActor : public AActor
{
    GENERATED_BODY()

public:
    APrototypeInteractableActor();

    void Interact();
    void SetInteractionDescription(const FString& Description);
    void SetObjectiveIndex(int32 Index) { ObjectiveIndex = Index; }

private:
    UPROPERTY(VisibleAnywhere, Category = "Interaction")
    TObjectPtr<UStaticMeshComponent> Mesh;

    bool bActivated = false;

    FString InteractionDescription = TEXT("Interaction activated.");
    int32 ObjectiveIndex = INDEX_NONE;
};
