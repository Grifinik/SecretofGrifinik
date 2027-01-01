// A fire or a tall column of smoke: one card with a picture book (T_CityFire, T_CitySmoke; made by ArtSource/City/Tools/fire_sim.py)
// that always turns to you, a warm light that flickers, and the crackling. build_city.py puts them on the burning cars.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrifinikFire.generated.h"

class UAudioComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikFire : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikFire();

	virtual void Tick(float DeltaSeconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fire")
	TObjectPtr<UStaticMeshComponent> Card;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fire")
	TObjectPtr<UPointLightComponent> Glow;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fire")
	TObjectPtr<UAudioComponent> Crackle;

	/** How bright the light is (lumens); 0: only smoke, no light and no sound. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fire")
	float Brightness = 9000.0f;

private:
	double Burning = 0.0;
};
