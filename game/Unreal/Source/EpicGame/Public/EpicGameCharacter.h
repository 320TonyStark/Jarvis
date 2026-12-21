#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "EpicGameCharacter.generated.h"

class UCameraComponent;

UCLASS()
class EPICGAME_API AEpicGameCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    AEpicGameCharacter();

protected:
    virtual void BeginPlay() override;
    virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

private:
    void MoveForward(float Value);
    void MoveRight(float Value);
    void Turn(float Value);
    void LookUp(float Value);
    void Interact();

    UPROPERTY(VisibleAnywhere, Category = "Camera")
    TObjectPtr<UCameraComponent> FirstPersonCamera;
};
