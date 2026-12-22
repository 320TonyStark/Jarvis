#include "JarvisGeneratedWorldActor.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"
#include "PrototypeInteractableActor.h"
#include "Engine/GameInstance.h"
#include "JarvisMissionSubsystem.h"

namespace
{
    constexpr int32 MaxGeneratedRegions = 16;
    constexpr int32 MaxGeneratedEntities = 128;
    constexpr int32 MaxGeneratedObjectives = 64;
    constexpr float RegionSpacing = 18000.0f;
    constexpr float RegionHalfExtent = 6000.0f;
}

AJarvisGeneratedWorldActor::AJarvisGeneratedWorldActor()
{
    PrimaryActorTick.bCanEverTick = false;

    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
    SetRootComponent(SceneRoot);

    EnvironmentInstances = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("EnvironmentInstances"));
    EnvironmentInstances->SetupAttachment(SceneRoot);
    EnvironmentInstances->SetCollisionProfileName(TEXT("BlockAll"));
    EnvironmentInstances->SetMobility(EComponentMobility::Static);

    EntityInstances = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("EntityInstances"));
    EntityInstances->SetupAttachment(SceneRoot);
    EntityInstances->SetCollisionProfileName(TEXT("BlockAll"));
    EntityInstances->SetMobility(EComponentMobility::Static);

    static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (CubeMesh.Succeeded())
    {
        EnvironmentInstances->SetStaticMesh(CubeMesh.Object);
        EntityInstances->SetStaticMesh(CubeMesh.Object);
    }
}

void AJarvisGeneratedWorldActor::AddBlock(
    UInstancedStaticMeshComponent* Component,
    const FVector& Location,
    const FVector& Scale)
{
    if (Component && Component->GetStaticMesh())
    {
        Component->AddInstance(FTransform(FRotator::ZeroRotator, Location, Scale));
    }
}

bool AJarvisGeneratedWorldActor::BuildFromGameSpecJson(const FString& JsonText)
{
    GeneratedRegionCount = 0;
    GeneratedEntityCount = 0;
    GeneratedObjectiveCount = 0;

    if (!GetWorld() || JsonText.IsEmpty() ||
        !EnvironmentInstances->GetStaticMesh() || !EntityInstances->GetStaticMesh())
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis world builder is missing a world, JSON, or engine cube mesh."));
        return false;
    }

    TSharedPtr<FJsonObject> Root;
    const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
    if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis world builder rejected invalid JSON."));
        return false;
    }

    // Step 1 exports { gameSpec, buildPlan }; also accept a direct GameSpec.
    const TSharedPtr<FJsonObject>* WrappedSpec = nullptr;
    if (Root->TryGetObjectField(TEXT("gameSpec"), WrappedSpec) && WrappedSpec && WrappedSpec->IsValid())
    {
        Root = *WrappedSpec;
    }

    double SchemaVersion = 0.0;
    const TSharedPtr<FJsonObject>* Design = nullptr;
    const TSharedPtr<FJsonObject>* World = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Regions = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Entities = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Objectives = nullptr;

    if (!Root->TryGetNumberField(TEXT("schemaVersion"), SchemaVersion) ||
        (SchemaVersion != 1.0 && SchemaVersion != 2.0) ||
        !Root->TryGetObjectField(TEXT("design"), Design) || !Design || !Design->IsValid() ||
        !(*Design)->TryGetObjectField(TEXT("world"), World) || !World || !World->IsValid() ||
        !(*Design)->TryGetArrayField(TEXT("entities"), Entities) || !Entities)
    {
        UE_LOG(LogTemp, Error, TEXT("Jarvis world builder requires GameSpec v1/v2 with design.world and design.entities."));
        return false;
    }

    (*World)->TryGetArrayField(TEXT("regions"), Regions);
    if (!Regions || Regions->Num() == 0)
    {
        // v1 and generic v2 prompts may only describe environment signals.
        (*World)->TryGetArrayField(TEXT("environment"), Regions);
    }

    const int32 RegionInputCount = Regions ? FMath::Min(Regions->Num(), MaxGeneratedRegions) : 0;
    const int32 RegionCount = FMath::Max(1, RegionInputCount);
    for (int32 Index = 0; Index < RegionCount; ++Index)
    {
        const int32 Column = Index % 3;
        const int32 Row = Index / 3;
        const FVector Center(Column * RegionSpacing, Row * RegionSpacing, 0.0f);

        // Each generated region is a traversable 1.2 km x 1.2 km greybox zone.
        AddBlock(EnvironmentInstances, Center + FVector(0.0f, 0.0f, -25.0f), FVector(120.0f, 120.0f, 0.5f));
        AddBlock(EnvironmentInstances, Center + FVector(0.0f, RegionHalfExtent, 125.0f), FVector(120.0f, 0.15f, 2.5f));
        AddBlock(EnvironmentInstances, Center + FVector(0.0f, -RegionHalfExtent, 125.0f), FVector(12.0f, 0.15f, 2.5f));
        AddBlock(EnvironmentInstances, Center + FVector(RegionHalfExtent, 0.0f, 125.0f), FVector(0.15f, 120.0f, 2.5f));
        AddBlock(EnvironmentInstances, Center + FVector(-RegionHalfExtent, 0.0f, 125.0f), FVector(0.15f, 12.0f, 2.5f));

        // Simple raised landmarks provide visible region identity in the first construction slice.
        AddBlock(EnvironmentInstances, Center + FVector(-3500.0f, 2500.0f, 80.0f), FVector(1.2f, 1.2f, 1.6f));
        AddBlock(EnvironmentInstances, Center + FVector(3000.0f, -2500.0f, 55.0f), FVector(0.8f, 0.8f, 1.1f));
        ++GeneratedRegionCount;
    }

    const int32 EntityCount = FMath::Min(Entities->Num(), MaxGeneratedEntities);
    for (int32 Index = 0; Index < EntityCount; ++Index)
    {
        const TSharedPtr<FJsonObject> Entity = (*Entities)[Index].IsValid() ? (*Entities)[Index]->AsObject() : nullptr;
        if (!Entity.IsValid())
        {
            continue;
        }

        FString EntityId;
        if (!Entity->TryGetStringField(TEXT("id"), EntityId) || EntityId.IsEmpty())
        {
            continue;
        }

        const int32 RegionIndex = Index % RegionCount;
        const FVector Center((RegionIndex % 3) * RegionSpacing, (RegionIndex / 3) * RegionSpacing, 0.0f);
        const float Angle = static_cast<float>(Index) * 2.39996323f;
        const FVector Offset(FMath::Cos(Angle) * 2600.0f, FMath::Sin(Angle) * 2600.0f, 35.0f);
        AddBlock(EntityInstances, Center + Offset, FVector(0.45f, 0.45f, 0.7f));
        ++GeneratedEntityCount;
    }

    if ((*Design)->TryGetArrayField(TEXT("objectives"), Objectives) && Objectives)
    {
        const int32 ObjectiveCount = FMath::Min(Objectives->Num(), MaxGeneratedObjectives);
        const UJarvisMissionSubsystem* Mission = GetWorld()->GetGameInstance()
            ? GetWorld()->GetGameInstance()->GetSubsystem<UJarvisMissionSubsystem>()
            : nullptr;
        const int32 CompletedCount = Mission ? Mission->GetCompletedObjectiveCount() : 0;
        for (int32 Index = CompletedCount; Index < ObjectiveCount; ++Index)
        {
            const TSharedPtr<FJsonObject> Objective = (*Objectives)[Index].IsValid() ? (*Objectives)[Index]->AsObject() : nullptr;
            if (!Objective.IsValid())
            {
                continue;
            }

            FString Description;
            Objective->TryGetStringField(TEXT("description"), Description);
            if (Description.IsEmpty())
            {
                Description = FString::Printf(TEXT("Complete objective %d"), Index + 1);
            }

            const int32 RegionIndex = Index % RegionCount;
            const int32 LocalIndex = Index / RegionCount;
            const FVector Center((RegionIndex % 3) * RegionSpacing, (RegionIndex / 3) * RegionSpacing, 0.0f);
            const float Angle = static_cast<float>(LocalIndex) * 2.39996323f;
            const float Radius = 700.0f + static_cast<float>(LocalIndex % 4) * 900.0f;
            const FVector Location = Center + FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 50.0f);
            FActorSpawnParameters SpawnParameters;
            SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
            APrototypeInteractableActor* ObjectiveActor = GetWorld()->SpawnActor<APrototypeInteractableActor>(
                APrototypeInteractableActor::StaticClass(),
                Location,
                FRotator::ZeroRotator,
                SpawnParameters);
            if (ObjectiveActor)
            {
                ObjectiveActor->SetInteractionDescription(Description);
                ObjectiveActor->SetObjectiveIndex(Index);
                ++GeneratedObjectiveCount;
            }
        }
    }

    UE_LOG(LogTemp, Log, TEXT("Jarvis generated %d greybox regions, %d entity markers, and %d interactable objectives."),
        GeneratedRegionCount, GeneratedEntityCount, GeneratedObjectiveCount);
    return true;
}
