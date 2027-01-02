// The fight you see from the school's window on floor 2 (Mission 3, Alex's scene 7): Kade, Mira and Lukas stand back to back in
// the street, about 25 Watchers shoot at them from all sides, and Ash hits one after the other from a roof far away.
//
// Nobody can be hurt or hurts you: it is a picture that moves. Everybody's place and targets come from Scripts/street_fight.py
// (it checks them without Unreal). The bodies are made one by one while you are in the school, they show only while you are
// upstairs, and they are gone for good when you go down after the scene. GrifinikRescue.cpp says when Ash shoots.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrifinikStreetFight.generated.h"

class UAnimSequence;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UPointLightComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikStreetFight : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikStreetFight();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** You stand at the window: Ash shoots now and again a little later. */
	void Watch();

	/** The scene in the school is over: when you go down, the fight is not needed any more. */
	void Over() { bSceneOver = true; }

	/** One line for everybody: who|scale|yaw|dead|places|targets. who: 0 a Watcher, 1 to 3 ours, -1 the gun of a truck. Places:
	 *  x,y,z;x,y,z. Targets: for every place a list x,y,z;x,y,z, the lists divided by a slash. World places, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	TArray<FString> Plan;

	/** Whom Ash hits, in this order (numbers of Plan), and where she lies. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	TArray<int32> Victims;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	FVector Sniper = FVector::ZeroVector;

	/** The school (middle, half size): inside it the bodies are made. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	FVector SchoolMiddle = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	FVector SchoolHalf = FVector::ZeroVector;

	/** How high your feet are when the fight appears and when it goes (from nowhere on the stairs between them you see the street). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	double ShownAbove = 220.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	double GoneBelow = 180.0;

	/** The parts of the Watchers' trucks: they stand there only during the fight. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight")
	TArray<TObjectPtr<AActor>> Trucks;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	TObjectPtr<USkeletalMesh> WatcherBody;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	TObjectPtr<UStaticMesh> WatcherRifle;

	/** Kade, Mira, Lukas, and two materials for each of them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	TArray<TObjectPtr<USkeletalMesh>> OurBodies;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	TArray<TObjectPtr<UMaterialInterface>> OurSkins;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	TObjectPtr<UStaticMesh> OurRifle;

	/** How a rifle lies in the right hand. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	FTransform RiflePlace;

	/** From the middle of somebody who aims to the end of his barrel: ahead, to his right, up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	FVector Muzzle = FVector(81.0, 15.2, 148.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	bool bShadows = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> Aim;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequence> Run;

	/** Hit from the front, from behind, from the left, from the right. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TArray<TObjectPtr<UAnimSequence>> Deaths;

	/** M_Tracer: its colour is the instance's number 0 to 2. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Shots")
	TObjectPtr<UInstancedStaticMeshComponent> Tracers;

	/** A warm light beside Kade, Mira and Lukas that flares with their shots: without it they are dark spots beside the wreck. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Bodies")
	TObjectPtr<UPointLightComponent> OurLight;

	/** Where it is (in the world), between them and the window. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	FVector OurLightAt = FVector(58385.0, 505.0, 265.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bodies")
	float OurLightLumens = 800.0f;

	/** M_MuzzleFlash, for the flames and for where a shot ends. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shots")
	TObjectPtr<UMaterialInterface> FlashMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shots")
	TObjectPtr<USoundBase> ShotSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shots")
	TObjectPtr<USoundBase> FightSound;

	/** For the tests: how many bodies there are, how many still stand, how many shots were fired, how many Ash hit. */
	UFUNCTION(BlueprintPure, Category = "Fight")
	void GetFight(int32& OutBodies, int32& Standing, int32& OutShots, int32& OutHits, bool& bOutShown) const;

private:
	struct FFighter
	{
		int32 Who = 0;
		double Scale = 1.0, Yaw = 0.0;
		bool bDead = false, bRuns = false;
		TArray<FVector> Places;
		TArray<TArray<FVector>> Targets;
		TWeakObjectPtr<USkeletalMeshComponent> Body;
		FVector Where = FVector::ZeroVector;
		int32 Place = 0, Target = 0, Left = 0;             // where he is, what he shoots at, how many shots of the burst are left
		double NextShot = 0.0, NextRun = 0.0;
		double LimpIn = -1.0;                              // the falling animations end half-way: so long until the body goes limp (s)
	};

	struct FShot
	{
		FVector From = FVector::ZeroVector, To = FVector::ZeroVector;
		double Born = -100.0, Far = 0.0;
		bool bEnds = false;                                // (its end has not been shown yet)
	};

	struct FFlash
	{
		TWeakObjectPtr<UStaticMeshComponent> Card;
		double Until = -1.0;
		int32 Pictures = 0;
	};

	void Read();
	void MakeBody(int32 i);
	double GroundAt(const FVector& Place) const;
	void ShowAll(bool bShow);
	void Fight(float Dt);
	void GoLimp(float Dt);
	void Fire(FFighter& F, const FVector& Target);
	void Shoot(const FVector& From, const FVector& To, const FLinearColor& Colour);
	void Flame(const FVector& Place, double Size);
	void AshShoots();
	void MoveShots();
	void Hear(USoundBase* Sound, const FVector& Place, float Volume, float Pitch) const;

	TArray<FFighter> All;
	TArray<FShot> Shots;
	TArray<FFlash> Flashes;
	double Clock = 0.0, NextFight = 0.0, NextKill = -1.0;
	int32 Made = 0, NextVictim = 0, NextShotSlot = 0, NextFlash = 0, Fired = 0, Hits = 0;
	bool bShown = false, bSceneOver = false, bWatched = false;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Cards;
	double OurFlare = 0.0;             // 1 at every shot of our three, then it fades

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Around;
};
