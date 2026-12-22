#include "EpicGameMode.h"

#include "EpicGameCharacter.h"
#include "PrototypeInteractableActor.h"
#include "JarvisGameSpecSubsystem.h"
#include "JarvisGeneratedWorldActor.h"
#include "JarvisMissionSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"


AEpicGameMode::AEpicGameMode()
{
    DefaultPawnClass = AEpicGameCharacter::StaticClass();
}

void AEpicGameMode::StartPlay()
{
    Super::StartPlay();

    if (GetWorld() && GetWorld()->GetGameInstance())
    {
        UJarvisGameSpecSubsystem* GameSpec = GetWorld()->GetGameInstance()->GetSubsystem<UJarvisGameSpecSubsystem>();
        if (GameSpec && GameSpec->LoadGameSpec())
        {
            UJarvisMissionSubsystem* Mission = GetWorld()->GetGameInstance()->GetSubsystem<UJarvisMissionSubsystem>();
            if (!Mission || !Mission->InitializeFromGameSpecJson(GameSpec->GetLoadedGameSpecJson()))
            {
                UE_LOG(LogTemp, Error, TEXT("Jarvis could not initialize mission state; loading the safe starter environment."));
            }
            else
            {
                FActorSpawnParameters BuilderParameters;
                BuilderParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                AJarvisGeneratedWorldActor* GeneratedWorld = GetWorld()->SpawnActor<AJarvisGeneratedWorldActor>(
                    AJarvisGeneratedWorldActor::StaticClass(),
                    FVector::ZeroVector,
                    FRotator::ZeroRotator,
                    BuilderParameters);
                if (GeneratedWorld && GeneratedWorld->BuildFromGameSpecJson(GameSpec->GetLoadedGameSpecJson()))
                {
                    UE_LOG(LogTemp, Log, TEXT("Jarvis constructed the prompt-derived Unreal greybox world."));
                    return;
                }
                if (GeneratedWorld)
                {
                    GeneratedWorld->Destroy();
                }
                UE_LOG(LogTemp, Error, TEXT("Jarvis could not construct the generated world; loading the safe starter environment."));
            }
        }
    }

    UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(
        nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));

    if (!CubeMesh || !GetWorld())
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis test environment could not load the engine cube mesh."));
        return;
    }

    const auto SpawnBlock = [this, CubeMesh](const FVector& Location, const FVector& Scale)
    {
        FActorSpawnParameters SpawnParameters;
        SpawnParameters.SpawnCollisionHandlingOverride =
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

        AStaticMeshActor* Block = GetWorld()->SpawnActor<AStaticMeshActor>(
            AStaticMeshActor::StaticClass(), Location, FRotator::ZeroRotator, SpawnParameters);

        if (Block)
        {
            Block->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
            Block->GetStaticMeshComponent()->SetStaticMesh(CubeMesh);
            Block->SetActorScale3D(Scale);
        }
    };

    // A simple engine-provided test floor and landmarks; replace with authored level art later.
    SpawnBlock(FVector(0.0f, 0.0f, -150.0f), FVector(30.0f, 30.0f, 1.0f));
    SpawnBlock(FVector(700.0f, 0.0f, 100.0f), FVector(2.0f, 2.0f, 2.0f));
    SpawnBlock(FVector(-700.0f, 0.0f, 100.0f), FVector(2.0f, 2.0f, 2.0f));
    SpawnBlock(FVector(0.0f, 700.0f, 100.0f), FVector(2.0f, 2.0f, 2.0f));
    SpawnBlock(FVector(0.0f, -700.0f, 100.0f), FVector(2.0f, 2.0f, 2.0f));

    FActorSpawnParameters ObjectiveSpawnParameters;
    ObjectiveSpawnParameters.SpawnCollisionHandlingOverride =
        ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    GetWorld()->SpawnActor<APrototypeInteractableActor>(
        APrototypeInteractableActor::StaticClass(),
        FVector(400.0f, 0.0f, 64.0f),
        FRotator::ZeroRotator,
        ObjectiveSpawnParameters);
}
