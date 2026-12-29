// The people of the story are solid: you can't walk through them, and they have manners. Whoever walks goes round you
// instead of through you, and whoever stands in your way takes a step or two aside when you push, looks at you, lets you
// pass and goes back. Used by BP_StoryActor (MannersTick).

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GrifinikManners.generated.h"

class ACharacter;
class UPrimitiveComponent;
class USkeletalMeshComponent;

/** Every person makes this part for themselves the first time they mind you. */
UCLASS(Transient, NotBlueprintable)
class SECRETOFGRIFINIK_API UGrifinikManners : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Call it every frame, after the person has moved and before they are animated.
	 *  Shape: their upright cylinder (it blocks the player, and nothing else).
	 *  bWalks: they are on their way (a route, following somebody, wandering about).
	 *  bOwn: a scene has given them an animation of their own: solid, but they stay where they are.
	 *  bDown: they lie, sit or dissolve: not solid.
	 *  True while they step aside: then their feet are taken care of here. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static bool MindYou(AActor* Who, USkeletalMeshComponent* Body, UPrimitiveComponent* Shape, bool bWalks, bool bOwn,
		bool bDown, bool bRifle, bool bCalm, float DeltaSeconds);

	/** You stand on the place they are walking to, and they are next to you already: that is close enough. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static bool CloseEnough(const AActor* Who, FVector Place);

	/** For the tests: how often this person has stepped aside, and how often you had to be let through them. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static int32 TimesAside(const AActor* Who);
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static int32 TimesLetThrough(const AActor* Who);

	virtual void OnRegister() override;
	virtual void OnUnregister() override;

private:
	enum class EAside : uint8 { No, Going, Waiting, Back };

	bool Mind(ACharacter& You, USkeletalMeshComponent* Body, UPrimitiveComponent& Shape, bool bWalks, bool bOwn, bool bDown,
		bool bRifle, bool bCalm, float Dt);
	/** One step of somebody who walks, bent round you. */
	FVector GoRound(const FVector& From, const FVector& Step, const FVector& You, float Dt);
	/** Two people who walk don't stand in each other (but nobody gets stuck because of it). */
	FVector KeepApart(const FVector& At, const FVector& Step, float Dt) const;
	/** Finds a place beside your way (Wish), at most two short walks away. */
	bool FindSpot(const FVector& From, const FVector& You, const FVector& Wish);
	bool RoomBeside(const FVector& At, const FVector& Wish) const;
	/** Nothing in the way for somebody upright. bPeople: other people count too. */
	bool IsClear(const FVector& From, const FVector& To, bool bPeople = true) const;
	bool IsGoodPlace(const FVector& Place) const;
	bool FloorAt(const FVector& Place, double& Z) const;
	/** Walks along Path. True at its end. */
	bool WalkPath(FVector& At, float Speed, float Dt);
	void Feet(USkeletalMeshComponent* Body, const FVector& Step, bool bRifle, bool bCalm, float Dt) const;
	void End();

	EAside Aside = EAside::No;
	TArray<FVector, TInlineAllocator<3>> Path;   // where they still have to go
	FVector Home = FVector::ZeroVector;          // where they stood
	FVector Mid = FVector::ZeroVector;           // the corner of the way there
	bool bHasMid = false;
	float HomeYaw = 0.0f;
	bool bReturns = false;                       // whoever was on their way just walks on from there

	FVector Last = FVector::ZeroVector;          // where they were after the last frame
	bool bKnown = false;
	bool bWalked = false;
	bool bSolid = false;
	bool bLetThrough = false;                    // the last way out: you may pass through them until you are apart
	float Touch = 61.0f;                         // your middle and theirs are this far apart when you touch (cm)
	float Push = 0.0f;                           // how long you have been pushing (s), until they make a step
	float Blocked = 0.0f;                        // ...and all in all
	float Narrow = 0.0f;                         // how long you have been walking toward them where nobody fits past (s)
	float Wait = 0.0f;
	float Contact = 0.0f;                        // how long they have been trying to get round you (s)
	float Stuck = 0.0f;
	float Side = 0.0f;                           // which way round
	int32 Count = 0;
	int32 Through = 0;
};
