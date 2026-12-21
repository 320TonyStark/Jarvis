#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "EpicGameMode.generated.h"

UCLASS()
class EPICGAME_API AEpicGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    AEpicGameMode();
    virtual void StartPlay() override;
};
