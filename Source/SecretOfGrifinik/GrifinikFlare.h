// A red signal flare that lies on the ground: a burning tip, a red light that flickers, and red smoke that rises about seven
// meters, so you see it from far away. The chase in the abandoned city is marked with them (city_plan.py, show_the_way):
// from each flare you see the next one.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrifinikFlare.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikFlare : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikFlare();

	virtual void Tick(float DeltaSeconds) override;

	/** How many clouds of smoke there are now (for the tests). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|City")
	int32 GetClouds() const;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Flare")
	TObjectPtr<UStaticMeshComponent> Stick;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Flare")
	TObjectPtr<UStaticMeshComponent> Tip;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Flare")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Flare")
	TObjectPtr<UInstancedStaticMeshComponent> Smoke;

protected:
	virtual void BeginPlay() override;

private:
	double Age = 0.0;
	TArray<FTransform> Places;
};
