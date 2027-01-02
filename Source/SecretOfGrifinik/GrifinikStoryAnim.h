// How the people of the story move: one animation fades into the next, the head and the chest turn toward what they look
// at, and the body turns after the actor instead of snapping round. Used by BP_StoryActor (AnimTick) and by the player's
// body in the scene in the girl's room.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Components/SceneComponent.h"
#include "GrifinikEyes.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GrifinikStoryAnim.generated.h"

class FGrifinikTentacles;
class UAnimSequenceBase;
class USkeletalMeshComponent;

/** One animation that is playing. The newest lies on top and fades in over the ones below it. */
USTRUCT()
struct FGrifinikTrack
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UAnimSequenceBase> Anim = nullptr;

	double Time = 0.0;
	float Rate = 1.0f;
	float Fade = 0.25f;     // how long it takes to fade in (s)
	float Alpha = 0.0f;     // 0..1, how far it has faded in
	bool bLoop = true;
};

/** The part that works out the pose (on another thread): it only sees copies. */
USTRUCT()
struct FGrifinikStoryProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FGrifinikStoryProxy() {}
	FGrifinikStoryProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	struct FPlaying
	{
		const UAnimSequenceBase* Anim;
		double Time;
		float Weight;
		bool bLoop;
	};
	TArray<FPlaying, TInlineAllocator<4>> Playing;
	float LookYaw = 0.0f;
	float LookPitch = 0.0f;
	TSharedPtr<FGrifinikTentacles> Tentacles;      // only the monster has them
	float Tilt = 0.0f;
	FVector Breath = FVector::ZeroVector;
	FPlaying Gesture = {nullptr, 0.0, 0.0f, false};
	bool bGestureLeft = false, bGestureRight = false, bGestureBack = false;
	FPlaying Arms = {nullptr, 0.0, 0.0f, true};       // his own way to hold them (UGrifinikStoryAnim::OwnWay)
	bool bBehindBack = false;
	float AwayLeft = 0.0f, AwayRight = 0.0f;          // ...on the way from there to the front the upper arm keeps away from the hip (degrees)
	void LayOver(FPoseContext& Output, const FPlaying& What, bool bLeft, bool bRight, bool bBack) const;
	FVector HandGoal = FVector::ZeroVector;           // where his right wrist goes (the mesh's space), and how much of the way
	float HandPull = 0.0f;
	void ReachOut(FPoseContext& Output) const;

	void TurnBone(FPoseContext& Output, const TCHAR* Bone, const FQuat& Turn) const;
};

UCLASS(Transient, NotBlueprintable)
class SECRETOFGRIFINIK_API UGrifinikStoryAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Play(UAnimSequenceBase* Anim, bool bLoop, float Fade);
	/** A loop of the same length takes over where the one before it is, at the same rate (two ways to run, same steps). */
	void PlayInStep(UAnimSequenceBase* Anim, float Fade);
	void SetRate(float Rate);
	void Skip(float Seconds);
	/** The newest animation stands at this second, and somebody else's clock moves it on from now on (call it every frame). */
	void HoldAt(double Seconds);

	/** The animation on top. (The play tests ask every body for it by this name.) */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	UAnimSequenceBase* GetAnimationAsset() const;

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	/** What the head looks at, and how far head and chest have turned toward it (degrees, + = to the right / up). */
	TWeakObjectPtr<AActor> LookTarget;
	float LookYaw = 0.0f;
	float LookPitch = 0.0f;

	/** Nobody stands like a doll. This person says something for so long: the hands help, the head nods along. */
	void Speak(float Seconds);
	/** Somebody near says something: after Delay the head turns to them for a while. */
	void Listen(AActor* Speaker, float Delay, float Seconds);
	/** As soon as he stands right in front of this one (who stands still), he lays his right hand on their shoulder; it stays there until
	 *  he walks away. */
	void LayHandOn(AActor* Whom);
	bool IsHandOn() const;
	/** Who stands and waits looks around by himself (not those who stand at attention, and not Grifinik). */
	bool IsIdle() const;
	/** ...at a person, not only toward a place. */
	bool LooksAtSomebody() const;
	int32 Gestures = 0, Glances = 0;                 // how many so far (for the play tests)
	float GestureWeight = 0.0f;
	FGrifinikEyes Sight;                             // he blinks and looks about (if his model can)

	/** Where the body itself points (world yaw), and how fast it is turning (degrees per second). */
	bool bHasBodyYaw = false;
	/** Somebody turned the actor (perhaps after its own tick): the body stays as it is and follows in TurnBody. */
	void OwnerMoved(USceneComponent* Root, EUpdateTransformFlags Flags, ETeleportType Teleport);
	float BodyYaw = 0.0f;
	float BodyRate = 0.0f;
	FVector LastPlace = FVector::ZeroVector;

	/** How loose the tentacles are (0..1), what that is on its way to, and how fast (1/s). Below 0: this body has none. */
	float Loose = -1.0f;
	float LooseWant = 0.0f;
	float LooseRate = 4.0f;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
	friend struct FGrifinikStoryProxy;

	UPROPERTY(Transient)
	TArray<FGrifinikTrack> Tracks;

	float LookYawRate = 0.0f;
	float LookPitchRate = 0.0f;

	void Live(float DeltaSeconds);
	void StartGesture(bool bLeftOnly);
	void LoadHands();
	void FindOwnWay();
	void MoveOwnArms(float DeltaSeconds);

	/** Who doesn't stand like everybody: the girl holds her arm, the General has his hands behind his back (stand.py). None = MM_Idle. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> OwnWay;
	bool bOwnWaySought = false, bBehindBack = false;
	double OwnTime = 0.0;
	float OwnArms = 0.0f;                            // 0..1: how much the arms are held that way now

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequenceBase>> Hands;     // the gestures (ArtSource/Anims/scripts/talk.py), loaded when he speaks the first time
	FRandomStream Luck;
	bool bKnowsHimself = false;
	float Calm = 1.0f;                               // how much he looks around: 1 = like everybody, 0 = never
	double Clock = 0.0, TalkTill = -1.0, NextGesture = 0.0, NextGlance = 0.0, GlanceTill = -1.0, ListenFrom = 0.0, ListenTill = -1.0;
	TWeakObjectPtr<AActor> Speaker;
	TWeakObjectPtr<AActor> HandFor;                  // on whose shoulder his hand goes
	TWeakObjectPtr<USkeletalMeshComponent> HandBody; // ...their body, and the joint of that shoulder
	FName HandJoint;
	FVector HandGoal = FVector::ZeroVector;
	float HandPull = 0.0f;
	void FindShoulder();
	FVector2D Glance = FVector2D::ZeroVector;        // to the right, up (degrees)
	float Talk = 0.0f, Tilt = 0.0f, GestureRate = 1.0f;
	float Still = 0.0f;                              // 0..1: he stands with his rifle (those animations hardly move)
	FVector Breath = FVector::ZeroVector;            // ...so he breathes and sways here: chest forward, back to the side, back round (degrees)
	double GestureTime = 0.0, HandSince = 0.0;
	int32 GestureNow = INDEX_NONE, GestureLast = INDEX_NONE;
};

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikStoryLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Plays an animation on a body and fades it in over what it did before. The same animation again just goes on. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void PlaySmooth(USkeletalMeshComponent* Body, UAnimSequenceBase* Anim, bool bLoop, float Fade = 0.25f);

	/** Another loop with the same steps takes over in the middle of a step (length and rate must be the same). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void PlayInStep(USkeletalMeshComponent* Body, UAnimSequenceBase* Anim, float Fade = 0.25f);

	/** How fast the newest animation runs (1 = as made). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void SetSmoothRate(USkeletalMeshComponent* Body, float Rate);

	/** The monster's tentacles move by themselves from now on, with a weight of their own (GrifinikTentacles.h): how loose
	 *  they are (0 = exactly the animation, 1 = all of it), and how long the change takes. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void LoosenTentacles(USkeletalMeshComponent* Body, float Amount, float Seconds = 0.25f);

	/** Head and chest turn softly toward this actor's eyes (none = back to straight ahead). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void LookAtActor(USkeletalMeshComponent* Body, AActor* Target);

	/** Turns the body after its actor: softly, at most MaxRate degrees per second. Call it every frame.
	 *  Returns how far it still has to turn (0..180 degrees). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static float TurnBody(USkeletalMeshComponent* Body, float MaxRate = 170.0f);

	/** How far the body still has to turn until it points where its actor points (0..180 degrees). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation")
	static float BodyTurnLeft(const USkeletalMeshComponent* Body);

	/** A falling body has come so close to a wall that the animation would carry it in: time to go limp.
	 *  False once the body is limp. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation")
	static bool FallMeetsWall(const USkeletalMeshComponent* Body);

	/** Puts a person at a place in a vehicle (cm, in the vehicle's own space) and turns them there by Yaw. Call it every
	 *  frame while the vehicle moves. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void SeatIn(AActor* Who, const AActor* Vehicle, FVector Place, float Yaw);

	/** The newest animation starts this much later in its loop, so that two people never move in step. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void SkipAhead(USkeletalMeshComponent* Body, float Seconds);

	/** Hides (or shows again) what somebody carries on their back: the slung rifle and its strap. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void HideCarried(AActor* Who, bool bHide);

	/** The rifle and its strap on somebody's back hang on the back itself (a bone) and move with it, not with the place
	 *  they stand on. Their place on the back is the one they were fitted in: the squad's idle pose. Called once for
	 *  everybody, as soon as their body moves. */
	static void WearOnBack(AActor* Who, USkeletalMeshComponent* Body);

	/** A calm aim: how much the view moves in this frame, up and down and a little to the sides, as slowly as you breathe.
	 *  Size: how far (degrees). It never adds up to anything, and it is the same at every frame rate. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation", meta = (WorldContext = "WorldContextObject"))
	static FRotator AimBreath(const UObject* WorldContextObject, double Size, double DeltaSeconds);

	/** A line has appeared on the screen. "Kade: Move!": Kade (the nearest one of that name) moves his hands and his head
	 *  while he says it, and who stands near and has nothing to do looks at him. The HUD calls it for every line. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation", meta = (WorldContext = "WorldContextObject"))
	static void SomebodySays(const UObject* WorldContextObject, const FString& Text, float Seconds);

	/** This body says something for so long. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void Speak(USkeletalMeshComponent* Body, float Seconds);

	/** As soon as Who stands still right in front of Whom, he lays his right hand on their shoulder, until he walks away. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Animation")
	static void LayHand(AActor* Who, AActor* Whom);

	/** For the play tests: the hand lies on the shoulder. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation")
	static bool IsHandOnShoulder(const USkeletalMeshComponent* Body);

	/** For the play tests: how many gestures and glances this body has made, and how much of a gesture shows right now (0..1). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation")
	static void GetLife(const USkeletalMeshComponent* Body, int32& Gestures, int32& Glances, float& Gesture);

	/** For the play tests: how often this face has blinked (0 = it can't), and how far the eyes are shut right now (0..1). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation")
	static void GetEyes(const USkeletalMeshComponent* Body, int32& Blinks, float& Shut);

	/** Where the head is turned right now, against the body (degrees, + = to the right). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Animation")
	static float GetLookYaw(const USkeletalMeshComponent* Body);

	/** Where an actor's eyes are: the player's camera, a story person's head, otherwise a bit above its middle. */
	static FVector EyesOf(const AActor* Actor);
};
