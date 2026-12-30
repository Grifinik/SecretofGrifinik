// Your squad climbs into the helicopter, one after the other: each one walks to the ground in front of the door
// (BP_StoryActor does the walking), climbs in (A_ClimbIn), and goes over to a seat while the climb blends into sitting.
// On the helicopter the same component keeps the order: who goes next, and when the door is free.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GrifinikBoarding.generated.h"

class UAnimSequence;
class USceneComponent;
class USkeletalMeshComponent;

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikBoarding : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrifinikBoarding();

	/** This one flies with the helicopter; the first who joins is the leader. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static void Join(AActor* Helicopter, AActor* Who);

	/** Whose turn it is to go to the helicopter's door now (0 = who joined first), or -1. The nearest goes first, the leader
	 *  last, so that they arrive there one Gap (s) after the other at this Speed (cm/s). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static int32 NextOne(AActor* Helicopter, float Speed);

	/** The one before is off the ground: the next can put a hand on the door. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static bool IsDoorFree(const AActor* Helicopter);

	/** Who stands in front of the door: climbs in, goes over to Seat (a place in the world, for the middle of the actor) and
	 *  sits down there with the animation Sit, from its second Skip on. Rifle: the one in the hands, seen when sitting. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static void ClimbIn(AActor* Who, USkeletalMeshComponent* Body, USceneComponent* Rifle, bool bRifle, AActor* Helicopter, FVector Seat,
		float SeatYaw, UAnimSequence* Sit, float Skip);

	/** How many of them have climbed in and sit. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static int32 CountSeated(const AActor* Helicopter);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick) override;

private:
	static UGrifinikBoarding* On(AActor* Owner);

	// ---- on the helicopter
	UPROPERTY(Transient)
	TArray<TObjectPtr<AActor>> People;

	TArray<bool> Sent;

	double LastArrival = -1.0e9;     // when the last one who was sent is at the door (s)
	double LastClimb = -1.0e9;       // when the last climb began (s)

	// ---- on the one who climbs
	enum class EStep : uint8 { None, Climb, Sit, Seated };

	void Stand(const FVector& Place, double Yaw) const;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Body;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Rifle;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> SitAnim;

	EStep Step = EStep::None;
	bool bRifle = false;
	float Time = 0.0f, ClimbLength = 2.6f, Skip = 0.0f;
	FVector From = FVector::ZeroVector, Door = FVector::ZeroVector, Seat = FVector::ZeroVector;
	double FromYaw = 0.0, DoorYaw = 0.0, SeatYaw = 0.0;
};
