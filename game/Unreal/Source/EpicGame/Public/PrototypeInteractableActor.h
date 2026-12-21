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

private:
    UPROPERTY(VisibleAnywhere, Category = "Interaction")
    TObjectPtr<UStaticMeshComponent> Mesh;

    bool bActivated = false;
};
