// The tentacle monster that hunts you through the abandoned city (Mission 3).
//
// It stands in the street until it sees you, roars, drops onto all fours and comes after you: straight if nothing is between
// you, otherwise along your own way, also through houses and up the stairs. It is faster than you: right behind you it snaps at
// you, falls back a little and comes again. Your breath only lasts to the next place to hide; out of breath, if you dawdle, go
// backwards or try to run round it, it has you at once. What is too narrow for it (a door, a bus across the street) it breaks:
// the gray boxes of actors with the tag "Breaks" get a hole, and what the city looks like there goes with them: instances of actors
// with the tag "Dress" that the hole touches are gone; those of components with the tag "Thrown" (cars, fences) fly aside as a
// whole. Boxes of "Breaks" actors with the tag "Unseen" too are never seen (a "Dress" mesh is their look) and go as a whole. In a small room you can hold your breath: it listens at the wall
// and gives up if you don't move. In the other rooms of the list (the shop) it only waits outside. Caught: the screen goes black
// and you start again a little way back. The safe house ends the hunt.
//
// build_city.py places it and fills in the meshes, sounds and rooms; test_city.py asks GetHunt how it goes.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrifinikHunter.generated.h"

class ACharacter;
class UMaterialInterface;
class UAnimSequence;
class UCapsuleComponent;
class UInstancedStaticMeshComponent;
class USkeletalMeshComponent;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;

UENUM(BlueprintType)
enum class EGrifinikHunt : uint8
{
	Waits,        // at its place, until it sees you
	Roars,        // stands up, arms and tentacles wide
	Drops,        // down onto all fours
	Runs,
	Bangs,        // you crawl under something: it beats on it
	Strikes,      // it is close enough: the long tentacles whip forward
	Listens,      // you are in a room: it stands outside
	GoesAway,     // ...and gives up, a few steps back
	Lurks,        // it stands there and would hear you run
	Caught        // black screen
};

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikHunter : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikHunter();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** How far away it notices you, if nothing is in between (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hunt")
	double SeesAt = 3300.0;

	/** Rooms you can be in (middle, half size). The first SmallRooms of them are huts with thin walls: it hears you move in
	 *  there. In the others it only waits outside. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hunt")
	TArray<FVector> RoomMiddles;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hunt")
	TArray<FVector> RoomHalves;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hunt")
	int32 SmallRooms = 0;

	/** Inside here the hunt is over. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hunt")
	FVector SafeMiddle = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hunt")
	FVector SafeHalf = FVector::ZeroVector;

	/** Idle, Walk, Threat, Strike, and the run with its drop (Alex picked B). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> Idle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> Walk;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> Threat;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> Strike;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> Drop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> Run;

	/** The same run with the tentacles along the back: under a ceiling. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	TObjectPtr<UAnimSequence> RunInside;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	TObjectPtr<USoundBase> StepSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	TObjectPtr<USoundBase> RoarSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	TObjectPtr<USoundBase> SniffSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	TObjectPtr<USoundBase> HeartSound;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<USkeletalMeshComponent> Body;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UCapsuleComponent> Solid;

	/** For the tests. Gap: how far it is from you; Way: how far along your way; Catches, Breaks, Heard, FooledIt: how often;
	 *  bOver: you reached the safe house. */
	UFUNCTION(BlueprintPure, Category = "Hunt")
	void GetHunt(EGrifinikHunt& Now, double& Gap, double& Way, double& Speed, int32& Catches, int32& Breaks, int32& Heard,
		int32& FooledIt, bool& bOver) const;

private:
	/** One gray box that can break. */
	struct FPiece
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Of;
		int32 Index = INDEX_NONE;
		FTransform Place;
		FBox Bounds;
		bool bUnseen = false;              // only its "Dress" is seen: it goes as a whole
	};

	/** One instance of what the city looks like (no collision). */
	struct FDress
	{
		int32 Of = INDEX_NONE;             // in DressOf
		int32 Index = INDEX_NONE;
		FBox3f Bounds;
		bool bGone = false;
	};

	/** Something big that flies aside and stays there. */
	struct FThrown
	{
		TWeakObjectPtr<AActor> Thing;
		FVector Half, Middle;              // its size, and where its middle is from its pivot
		FVector From, To, Slide;           // of its middle
		FQuat Start, End;
		FVector Axis;
		double Spin = 0.0, High = 0.0, Ground = 0.0;
		double Time = 0.0, Long = 1.0;
		bool bLanded = false;
	};

	/** A way on the ground, from point to point, with how far each point is from the first one. */
	struct FWay
	{
		TArray<FVector> Points;
		TArray<double> Far;

		void Start(const FVector& P);
		void Add(const FVector& P);
		double Length() const { return Far.Num() > 0 ? Far.Last() : 0.0; }
		FVector At(double S) const;
		FVector Smooth(double S) const;
		/** Only its last part. Returns how much was cut off at the front. */
		double KeepLast(double Long);
	};

	void Go(EGrifinikHunt To);
	void PlayOn(UAnimSequence* Anim, bool bLoop, float Fade, float Rate = 1.0f);
	void Follow(const ACharacter& You, float Dt);
	void StartHunt(const ACharacter& You);
	void RunOn(const ACharacter& You, float Dt);
	void Move(float Dt, bool bForward = true);
	void TurnTo(double Yaw, float Dt, double MaxRate);
	void Steps(float Dt);
	void Breathe(ACharacter& You, float Dt);
	void BreakThrough();
	void Cut(int32 PieceIndex, const FVector& Ahead, const FVector& Side);
	void Throw(const UInstancedStaticMeshComponent& Of, int32 Index, bool bUnseen, const FBox& Hole, const FTransform& Frame, const FVector& Ahead);
	UMaterialInterface* ChunkLook(const UInstancedStaticMeshComponent& Of, int32 Index, bool bUnseen);
	void FindDress();
	bool Undress(const FTransform& Frame, const FVector& Half, const FBox& Hole, const FVector& Ahead, const FVector& Side);
	void ThrowAside(const UInstancedStaticMeshComponent& Of, int32 Index, const FTransform& Place, const FVector& Ahead, const FVector& Side);
	void FlyOn(float Dt);
	void Loosen(float Amount, float Seconds);
	void Remember(const ACharacter& You, bool bEvenNow);
	void Catch(ACharacter& You);
	void CatchOn(ACharacter& You);

	bool Sees(const ACharacter& You) const;
	bool FreeWay(const FVector& To) const;
	int32 RoomOf(const FVector& Feet) const;
	double FromRoom(int32 Room) const;
	FVector Feet(const ACharacter& You) const;
	void Say(const TCHAR* Function, const FString& Text, double Seconds = 0.0) const;
	void Hear(USoundBase* Sound, float Volume, float Pitch = 1.0f) const;
	void Shake(const FString& Name, float Scale) const;

	EGrifinikHunt Now = EGrifinikHunt::Waits;
	double Since = 0.0;                    // how long it has been doing this (s)
	FVector Home = FVector::ZeroVector;
	double HomeYaw = 0.0;

	FWay Way;                              // from where it started to where you are
	FWay Trail;                            // the same without its short cuts: every step you took
	double S = 0.0;                        // how far along it is
	double Pace = 0.0;
	FVector Off = FVector::ZeroVector;     // what a new way would make it jump: goes away softly
	double TurnRate = 0.0;
	double Tilt = 0.0;                     // nose up or down (stairs)
	double NextLook = 0.0;

	FVector LastFeet = FVector::ZeroVector;
	bool bKnown = false;
	double YourSpeed = 0.0;
	FVector YourVelocity = FVector::ZeroVector;
	double Hunted = 0.0;                   // time
	double Slipped = -10.0;                // when it last snapped at you
	int32 Snaps = 0;
	double Mercy = 0.0;                    // how much longer it brakes for you (s)
	bool bCrawls = false;                  // you crawl under something
	bool bHeldBack = false;                // you go backwards or sideways
	bool bPushes = false;                  // you press a key to move
	bool bBreath = false, bFresh = false;  // your breath is short now; fill it up
	double FreeTime = 9.0, FreeSpeed = 600.0;
	double Lazy = 0.0;                     // how long you have not really run (s)

	int32 Room = INDEX_NONE;
	double Noise = 0.0, Calm = 0.0;
	double NextSniff = 0.0, NextHeart = 0.0, StepWay = 0.0, LastBreak = -10.0;
	bool bHit = false;
	bool bHeard = false;
	bool bHunted = false;
	bool bOver = false;
	bool bToldRoom = false, bToldCrawl = false, bWasTired = false;

	FWay SavedWay;                         // where you start again
	bool bAgain = false;                   // it has just had you
	double SavedYaw = 0.0;
	double SavedAt = 0.0;                  // how far you had run then
	double YourWay = 0.0;

	int32 Catches = 0, Broken = 0, HeardYou = 0, Fooled = 0;

	TArray<FPiece> Pieces;
	TArray<TWeakObjectPtr<AActor>> Flying;
	TArray<FDress> Dress;
	TArray<TPair<TWeakObjectPtr<UInstancedStaticMeshComponent>, bool>> DressOf;      // (and: is it thrown?)
	TMap<FIntPoint, TArray<int32>> DressAt;      // which ones are in which square of the city
	TArray<int32> DressBig;                // ...and those that are in too many
	TArray<FThrown> Thrown;
	double NextRoof = 0.0;
	bool bUnderRoof = false;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Around;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> Cube;

	/** A broken piece of wall and what it is made of where nothing else is known; only if the city has its art. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> Broke;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> BrokeLook;

	/** The walls' surfaces in the colours of the houses, for the flying pieces. */
	UPROPERTY(Transient)
	TMap<FString, TObjectPtr<UMaterialInterface>> ChunkLooks;
};
