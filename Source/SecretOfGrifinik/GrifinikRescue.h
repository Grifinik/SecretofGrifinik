// The scene on floor 2 of the school (Mission 3): Bronn waits at the corridor's window. The monster breaks through the
// ceiling, Bronn throws you into the next room, jumps in after you and shoots from beside the door. Through the door you see
// one of Grifinik's soldiers cut the monster to pieces. He looks at you and is gone.
//
// Everything follows one clock (the times are at the top of the .cpp). The actor stands on the floor in the middle of the
// hiding room's door, turned like the world: x into the room, -x the corridor, -y north, where the monster comes down.
// school_scene.py places it and fills in the meshes, animations and sounds; test_city.py -Phase rescue plays it.

#pragma once

#include "CoreMinimal.h"
#include "Components/SlateWrapperTypes.h"
#include "GameFramework/Actor.h"
#include "GrifinikRescue.generated.h"

class ACharacter;
class UAnimSequence;
class UCapsuleComponent;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class USoundAttenuation;
class USoundBase;
class UUserWidget;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikRescue : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikRescue();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** The monster with the seams of the first two cuts (slots: its skin, Tips, Hand, Cut_Tips, Cut_Hand). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<USkeletalMeshComponent> Monster;

	/** What is cut off, and at the end the whole monster in pieces (slots: Tips, Hand, its skin, Cut, Line). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<USkeletalMeshComponent> Pieces;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<USkeletalMeshComponent> Bronn;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UStaticMeshComponent> Rifle;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UCapsuleComponent> BronnSolid;

	/** The weak place in the ceiling. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UStaticMeshComponent> Ceiling;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UInstancedStaticMeshComponent> Dust;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UPointLightComponent> Muzzle;

	/** The flame at the end of the barrel (M_MuzzleFlash). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UStaticMeshComponent> Flash;

	/** The gray light that falls through the hole as soon as the ceiling is gone. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UPointLightComponent> HoleLight;

	/** What the room's wall throws back onto Bronn while he talks to you: his face would be nearly black before the bright door. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UPointLightComponent> FaceLight;

	/** Grifinik's soldier is an actor of his own (only he dissolves), made when the game starts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Soldier")
	TObjectPtr<USkeletalMesh> SoldierMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Soldier")
	TObjectPtr<UStaticMesh> SwordMesh;

	/** How the sword lies in his right hand (soldier_anims.json). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Soldier")
	FTransform SwordPlace;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Soldier")
	double SoldierScale = 1.055;

	/** How far he has gone after every frame of his animation (cm, before his scale). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Soldier")
	TArray<float> SoldierForward;

	/** The orange particles of Grifinik's army around him. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Soldier")
	TObjectPtr<AActor> Aura;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> Land;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> Drop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> RunInside;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> Slain;

	/** The pieces: its frame 0 is frame 99 of Slain. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> Apart;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> SoldierWalk;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> SoldierRescue;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> BronnIdle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> BronnAim;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> BronnRun;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> BronnBack;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> BronnShove;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	TMap<FName, TObjectPtr<USoundBase>> Sounds;

	/** The school (middle, half size): when you come in, Bronn calls you. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene")
	FVector SchoolMiddle = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene")
	FVector SchoolHalf = FVector::ZeroVector;

	/** For the tests. Clock: seconds since the scene began (-1: not yet); Cuts: 0 to 3; where the monster's head and the
	 *  soldier are; bOver: you have your hands back. */
	UFUNCTION(BlueprintPure, Category = "Scene")
	void GetScene(double& OutClock, int32& Cuts, FVector& Head, FVector& Soldier, bool& bSoldierSeen, bool& bOutOver) const;

private:
	struct FPuff
	{
		FVector At;
		FVector Drift;
		double Born;
		double Life;
		double Size;
	};

	struct FHeat
	{
		TWeakObjectPtr<USkeletalMeshComponent> Body;
		int32 Slot;
		TWeakObjectPtr<UMaterialInstanceDynamic> Skin;
		double Cut;            // when it was cut (on the clock)
	};

	void Call(const ACharacter& You);
	void Begin(ACharacter& You);
	void MoveYou(ACharacter& You);
	void MoveMonster(float Dt);
	void MoveSoldier();
	void MoveBronn(float Dt);
	void Break();
	void Puffs(const FVector& Middle, const FVector& Spread, int32 Count, double Size, double Up);
	void MoveDust(float Dt);
	void MoveHeat();
	void MakeHeap();
	void End(ACharacter& You);

	/** The clock passes this time now. */
	bool At(double Time) const { return Before < Time && Clock >= Time; }
	FVector Here(double X, double Y, double Z = 0.0) const { return GetActorLocation() + FVector(X, Y, Z); }
	void Show(USkeletalMeshComponent* Body, const TCHAR* Slot, bool bShow) const;
	/** Its animation began at Start (on the clock) and keeps to the clock, also when the picture stutters. */
	void Keep(USkeletalMeshComponent* Body, double Start) const;
	void Glow(USkeletalMeshComponent* Body, const TCHAR* Slot, double Cut);
	void Chunks(const FVector& Middle, const FVector& Size, const FIntVector& Parts, double Down);
	void MakeKnight();

	static void Ask(UObject* Who, const TCHAR* Function, const FString& Text, double Number, bool bOn);
	void Hud(const TCHAR* Function, const FString& Text, double Seconds = 0.0, bool bOn = false) const;
	void Hear(const TCHAR* Sound, const FVector& Place, float Volume, float Pitch = 1.0f) const;
	void Shake(const TCHAR* Name, float Scale) const;
	void ShowBreath(bool bShow);

	double Clock = -1.0, Before = -1.0;
	double Called = -1.0;                  // since you came into the school (s)
	bool bOver = false, bKnown = false;    // (it has seen you once)
	FVector MonsterAt = FVector::ZeroVector;     // (all places here are in the scene)
	double MonsterYaw = 90.0, MonsterPace = 0.0;
	FVector BronnAt = FVector::ZeroVector;
	double BronnYaw = 85.0;                          // (half towards you while he says hello)
	FVector BronnGoal = FVector::ZeroVector;
	double BronnSpeed = 0.0, BronnLooks = 85.0;     // how fast he goes there, and where he turns
	FVector FallFrom = FVector::ZeroVector;
	double FallStart = -1.0;
	double FiresUntil = -1.0, NextShot = 0.0, LastShot = -1.0, FlashOf = -1.0;
	int32 Shots = 0, NextCloud = 0;
	TArray<FPuff> Clouds;
	TArray<FHeat> Hot;
	TMap<TWeakObjectPtr<UUserWidget>, ESlateVisibility> Bars;      // (how they were)

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;      // (so that they live as long as the scene)

	UPROPERTY(Transient)
	TObjectPtr<AActor> Knight;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> KnightBody;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> KnightLight;

	UPROPERTY(Transient)
	TObjectPtr<AActor> Away;               // where his sparks fly

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Around;
};
