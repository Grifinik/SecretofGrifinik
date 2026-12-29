// What becomes of the dead: the body dissolves from the hands and feet inward into small orange sparks, and the sparks fly
// to Grifinik and join his swarm. The body wears copies of its materials that can dissolve (M_..._Dissolve, made by
// Scripts/make_dissolve.py) only for these few seconds.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrifinikSoul.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class USkeletalMeshComponent;

UCLASS(NotPlaceable)
class SECRETOFGRIFINIK_API AGrifinikSoul : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikSoul();

	/** Dissolve takes Seconds; then the sparks need Flight seconds to Target. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Story")
	static AGrifinikSoul* Dissolve(AActor* Who, USkeletalMeshComponent* Body, AActor* Target, float Seconds, float Flight);

	/** 0 = whole, 1 = gone */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Story")
	float GetDissolved() const { return Seconds > 0.0f ? FMath::Clamp(Age / Seconds, 0.0f, 1.0f) : 0.0f; }

	/** How many of the body's materials can dissolve, and how many had no such copy. */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik|Story")
	int32 Dissolving = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik|Story")
	int32 Missing = 0;

	/** Sparks that have reached Grifinik. */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik|Story")
	int32 Arrived = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik|Story")
	int32 Count = 0;

	virtual void Tick(float DeltaSeconds) override;

private:
	struct FSpark
	{
		FVector Start;      // on the body
		FVector Drift;      // how it rises (cm/s)
		FVector Bend;       // how far its way bends out (cm)
		FVector Goal;       // where in his swarm it ends (from the middle of his chest)
		FVector Last;
		float Born;         // s
		float Leaves;       // s
		float Flight;       // s
		float Size;         // cm
		float Phase;
		bool bArrived;
	};

	void Begin(USkeletalMeshComponent* Body);

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> Sparks;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;

	TWeakObjectPtr<AActor> Target;
	TArray<FSpark> All;
	TArray<FTransform> Places;
	float Age = 0.0f;
	float Seconds = 4.5f;
	float Flight = 3.0f;
};
