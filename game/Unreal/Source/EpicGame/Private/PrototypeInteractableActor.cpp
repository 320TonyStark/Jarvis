#include "PrototypeInteractableActor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"
#include "Engine/GameInstance.h"
#include "JarvisMissionSubsystem.h"

APrototypeInteractableActor::APrototypeInteractableActor()
{
    PrimaryActorTick.bCanEverTick = false;

    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    SetRootComponent(Mesh);
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));

    static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(
        TEXT("/Engine/BasicShapes/Cube.Cube"));

    if (CubeMesh.Succeeded())
    {
        Mesh->SetStaticMesh(CubeMesh.Object);
    }
}

void APrototypeInteractableActor::SetInteractionDescription(const FString& Description)
{
    InteractionDescription = Description.IsEmpty() ? TEXT("Objective complete: interaction activated.") : Description;
}

void APrototypeInteractableActor::Interact()
{
    if (bActivated)
    {
        return;
    }

    if (ObjectiveIndex != INDEX_NONE)
    {
        UJarvisMissionSubsystem* Mission = GetWorld() && GetWorld()->GetGameInstance()
            ? GetWorld()->GetGameInstance()->GetSubsystem<UJarvisMissionSubsystem>()
            : nullptr;
        if (!Mission || !Mission->CompleteObjective(ObjectiveIndex))
        {
            if (GEngine)
            {
                GEngine->AddOnScreenDebugMessage(-1, 2.5f, FColor::Yellow,
                    TEXT("Complete the previous objective first."));
            }
            return;
        }
    }

    bActivated = true;
    SetActorHiddenInGame(true);
    SetActorEnableCollision(false);

    if (GEngine)
    {
        GEngine->AddOnScreenDebugMessage(-1, 4.0f, FColor::Green,
            *FString::Printf(TEXT("Objective complete: %s"), *InteractionDescription));
    }
}
