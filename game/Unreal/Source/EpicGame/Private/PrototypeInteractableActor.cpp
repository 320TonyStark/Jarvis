#include "PrototypeInteractableActor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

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

    bActivated = true;
    SetActorHiddenInGame(true);
    SetActorEnableCollision(false);

    if (GEngine)
    {
        GEngine->AddOnScreenDebugMessage(
            -1,
            4.0f,
            FColor::Green,
            *InteractionDescription);
    }
}
