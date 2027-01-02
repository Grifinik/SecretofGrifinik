#include "GrifinikStreetFight.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GrifinikFlare.h"
#include "GrifinikStoryAnim.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr int32 FightShots = 72, FightCards = 28;
	constexpr double FightSpeed = 26000.0;                     // how fast a shot flies (cm/s; slower than a real one: you should see it)
	constexpr double FightTrail = 420.0, FightThick = 4.5;     // how long and how thick its light is (cm)
	constexpr double FightNoFlares = 5000.0;                  // so near to the school no red flare burns while they fight (cm)
	constexpr double FightRunSpeed = 440.0;
	const FLinearColor FightPurple(0.62f, 0.16f, 1.0f), FightYellow(1.0f, 0.78f, 0.36f), FightWhite(1.0f, 0.95f, 0.85f);

	double FightYaw(const FVector& From, const FVector& To)
	{
		return FMath::RadiansToDegrees(FMath::Atan2(To.Y - From.Y, To.X - From.X));
	}

	TArray<FVector> FightPlaces(const FString& Text)
	{
		TArray<FVector> Out;
		TArray<FString> Some;
		Text.ParseIntoArray(Some, TEXT(";"));
		for (const FString& One : Some)
		{
			TArray<FString> N;
			if (One.ParseIntoArray(N, TEXT(",")) == 3)
			{
				Out.Add(FVector(FCString::Atod(*N[0]), FCString::Atod(*N[1]), FCString::Atod(*N[2])));
			}
		}
		return Out;
	}
}

AGrifinikStreetFight::AGrifinikStreetFight()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	Tracers = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Tracers"));
	Tracers->SetupAttachment(RootComponent);
	Tracers->SetMobility(EComponentMobility::Movable);
	Tracers->SetStaticMesh(CubeMesh.Object);
	Tracers->NumCustomDataFloats = 3;
	Tracers->SetCastShadow(false);
	Tracers->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Tracers->SetCanEverAffectNavigation(false);
	Tracers->SetBoundsScale(3.0f);

	OurLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("OurLight"));
	OurLight->SetupAttachment(RootComponent);
	OurLight->SetMobility(EComponentMobility::Movable);
	OurLight->SetIntensityUnits(ELightUnits::Lumens);
	OurLight->SetIntensity(0.0f);
	OurLight->SetAttenuationRadius(650.0f);
	OurLight->SetSourceRadius(30.0f);
	OurLight->SetSpecularScale(0.3f);
	OurLight->SetLightColor(FLinearColor(1.0f, 0.56f, 0.26f));
	OurLight->SetCastShadows(false);
	OurLight->SetVisibility(false);
}

void AGrifinikStreetFight::BeginPlay()
{
	Super::BeginPlay();
	Read();
	Around = NewObject<USoundAttenuation>(this);
	Around->Attenuation.bAttenuate = true;
	Around->Attenuation.bSpatialize = true;
	Around->Attenuation.AttenuationShapeExtents = FVector(1500.0, 0.0, 0.0);
	Around->Attenuation.FalloffDistance = 9000.0f;

	Shots.SetNum(FightShots);
	TArray<FTransform> None;
	None.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector(0.001)), FightShots);
	Tracers->ClearInstances();
	Tracers->AddInstances(None, false, false);
	Tracers->SetVisibility(false);
	for (AActor* Part : Trucks)
	{
		if (Part)
		{
			Part->SetActorHiddenInGame(true);
			Part->SetActorEnableCollision(false);
		}
	}
}

/** Plan -> All. */
void AGrifinikStreetFight::Read()
{
	All.Reset();
	for (const FString& Line : Plan)
	{
		TArray<FString> Parts;
		Line.ParseIntoArray(Parts, TEXT("|"), false);
		if (Parts.Num() != 6)
		{
			UE_LOG(LogTemp, Warning, TEXT("[StreetFight] a line of the plan has %d parts: %s"), Parts.Num(), *Line);
			continue;
		}
		FFighter F;
		F.Who = FCString::Atoi(*Parts[0]);
		F.Scale = FCString::Atod(*Parts[1]);
		F.Yaw = FCString::Atod(*Parts[2]);
		F.bDead = FCString::Atoi(*Parts[3]) != 0;
		F.Places = FightPlaces(Parts[4]);
		TArray<FString> Lists;
		Parts[5].ParseIntoArray(Lists, TEXT("/"));
		for (const FString& List : Lists)
		{
			F.Targets.Add(FightPlaces(List));
		}
		if (F.Places.IsEmpty() || (!F.bDead && F.Targets.Num() != F.Places.Num()))
		{
			UE_LOG(LogTemp, Warning, TEXT("[StreetFight] this line of the plan is not complete: %s"), *Line);
			continue;
		}
		F.Where = F.Places[0];
		F.NextShot = FMath::FRandRange(0.0, 1.6);
		F.NextRun = FMath::FRandRange(1.2, 5.0);
		All.Add(F);
	}
}

/** How high the street or the pavement is there: nobody stands with their feet in the kerb. */
double AGrifinikStreetFight::GroundAt(const FVector& Place) const
{
	FCollisionQueryParams Not(FName("StreetFight"), false, this);
	for (const AActor* Part : Trucks)
	{
		Not.AddIgnoredActor(Part);
	}
	FHitResult Hit;
	const FVector Flat(Place.X, Place.Y, 0.0);
	return GetWorld()->LineTraceSingleByObjectType(Hit, Flat + FVector(0.0, 0.0, 60.0), Flat - FVector(0.0, 0.0, 60.0),
		FCollisionObjectQueryParams(ECC_WorldStatic), Not) ? Hit.ImpactPoint.Z : Place.Z;
}

/** One body a picture, so that nothing stutters. */
void AGrifinikStreetFight::MakeBody(int32 i)
{
	FFighter& F = All[i];
	const int32 Our = F.Who - 1;
	USkeletalMesh* Mesh = F.Who == 0 ? WatcherBody.Get() : OurBodies.IsValidIndex(Our) ? OurBodies[Our].Get() : nullptr;
	if (F.Who < 0 || !Mesh)
	{
		return;
	}
	for (FVector& Place : F.Places)
	{
		Place.Z = GroundAt(Place);
	}
	F.Where = F.Places[0];
	USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(this);
	Body->SetupAttachment(RootComponent);
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetSkeletalMeshAsset(Mesh);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCanEverAffectNavigation(false);
	Body->SetCastShadow(bShadows);
	Body->SetBoundsScale(1.8f);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	Body->bEnableUpdateRateOptimizations = true;
	Body->SetVisibility(false);
	Body->RegisterComponent();
	for (int32 Slot = 0; Slot < 2 && F.Who > 0; ++Slot)
	{
		if (OurSkins.IsValidIndex(Our * 2 + Slot) && OurSkins[Our * 2 + Slot] && Slot < Body->GetNumMaterials())
		{
			Body->SetMaterial(Slot, OurSkins[Our * 2 + Slot]);
		}
	}
	Body->SetWorldScale3D(FVector(F.Scale));
	Body->SetWorldLocationAndRotation(F.Where, FRotator(0.0, F.Yaw - 90.0, 0.0));
	Bodies.Add(Body);
	F.Body = Body;

	UStaticMeshComponent* Rifle = NewObject<UStaticMeshComponent>(this);
	Rifle->SetupAttachment(Body, TEXT("hand_r"));
	Rifle->SetMobility(EComponentMobility::Movable);
	Rifle->SetStaticMesh(F.Who == 0 ? WatcherRifle : OurRifle);
	Rifle->SetRelativeTransform(RiflePlace);
	Rifle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rifle->SetCanEverAffectNavigation(false);
	Rifle->SetCastShadow(bShadows);
	Rifle->SetVisibility(false);
	Rifle->RegisterComponent();

	if (F.bDead && Deaths.Num() > 0)
	{
		UGrifinikStoryLibrary::PlaySmooth(Body, Deaths[i % Deaths.Num()], false, 0.0f);
		UGrifinikStoryLibrary::SkipAhead(Body, 20.0f);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Body->bEnableUpdateRateOptimizations = false;
		F.LimpIn = 0.3;                                                  // (long before you can see him)
	}
	else
	{
		UGrifinikStoryLibrary::PlaySmooth(Body, Aim, true, 0.0f);
		UGrifinikStoryLibrary::SkipAhead(Body, FMath::FRandRange(0.0f, 3.0f));
	}
}

void AGrifinikStreetFight::ShowAll(bool bShow)
{
	bShown = bShow;
	OurLight->SetWorldLocation(OurLightAt);
	OurLight->SetVisibility(bShow);
	for (USkeletalMeshComponent* Body : Bodies)
	{
		Body->SetVisibility(bShow, true);
	}
	for (AActor* Part : Trucks)
	{
		if (Part)
		{
			Part->SetActorHiddenInGame(!bShow);
		}
	}
	for (FFlash& F : Flashes)
	{
		F.Until = -1.0;
	}
	for (FShot& S : Shots)
	{
		S.Born = -100.0;
		S.bEnds = false;
	}
	Tracers->SetVisibility(bShow);
	for (TActorIterator<AGrifinikFlare> It(GetWorld()); It; ++It)      // (they show the way of the chase; here their smoke would hide the street)
	{
		if (FVector::Dist2D(It->GetActorLocation(), SchoolMiddle) < FightNoFlares)
		{
			It->SetActorHiddenInGame(bShow);
		}
	}
	for (UStaticMeshComponent* Card : Cards)
	{
		Card->SetVisibility(false);
	}
	UE_LOG(LogTemp, Display, TEXT("[StreetFight] %s: %d bodies, %d shots, Ash hit %d"), bShow ? TEXT("begins") : TEXT("is out of sight"), Bodies.Num(), Fired, Hits);
}

void AGrifinikStreetFight::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!You || SchoolHalf.X <= 0.0)
	{
		return;
	}
	const FVector In = (You->GetActorLocation() - SchoolMiddle).GetAbs();
	const double Feet = You->GetActorLocation().Z - You->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const bool bInside = In.X < SchoolHalf.X && In.Y < SchoolHalf.Y && In.Z < SchoolHalf.Z;
	if (bInside && Made < All.Num())
	{
		MakeBody(Made++);
		if (bShown && Bodies.Num() > 0)
		{
			Bodies.Last()->SetVisibility(true, true);
		}
		if (Flashes.IsEmpty())
		{
			UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
			for (int32 i = 0; i < FightCards; ++i)
			{
				UStaticMeshComponent* Card = NewObject<UStaticMeshComponent>(this);
				Card->SetupAttachment(RootComponent);
				Card->SetMobility(EComponentMobility::Movable);
				Card->SetStaticMesh(Plane);
				Card->SetMaterial(0, FlashMaterial);
				Card->SetCastShadow(false);
				Card->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Card->SetCanEverAffectNavigation(false);
				Card->SetVisibility(false);
				Card->RegisterComponent();
				Cards.Add(Card);
				FFlash Flash;
				Flash.Card = Card;
				Flashes.Add(Flash);
			}
		}
	}
	if (!bShown && bInside && Feet > ShownAbove && Made > 0)
	{
		ShowAll(true);
	}
	else if (bShown && (Feet < GoneBelow || !bInside))
	{
		ShowAll(false);
		if (bSceneOver)
		{
			for (USkeletalMeshComponent* Body : Bodies)
			{
				TArray<USceneComponent*> Held = Body->GetAttachChildren();
				for (USceneComponent* One : Held)
				{
					One->DestroyComponent();
				}
				Body->DestroyComponent();
			}
			Bodies.Reset();
			All.Reset();
			SetActorTickEnabled(false);
			return;
		}
	}
	GoLimp(DeltaSeconds);
	if (bShown)
	{
		Clock += DeltaSeconds;
		Fight(FMath::Min(DeltaSeconds, 0.1f));
		OurFlare *= FMath::Exp(-14.0 * DeltaSeconds);
		OurLight->SetIntensity(float(OurLightLumens * (1.0 + 1.6 * OurFlare)));
		MoveShots();
	}
}

/** Who was hit falls the rest of the way as a loose body, like everybody who dies in the other missions. */
void AGrifinikStreetFight::GoLimp(float Dt)
{
	for (FFighter& F : All)
	{
		if (F.LimpIn < 0.0)
		{
			continue;
		}
		F.LimpIn -= Dt;
		USkeletalMeshComponent* Body = F.Body.Get();
		if (F.LimpIn < 0.0 && Body)
		{
			Body->SetCollisionProfileName(TEXT("Ragdoll"));
			Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
			Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
			Body->SetSimulatePhysics(true);
		}
	}
}

void AGrifinikStreetFight::Fight(float Dt)
{
	for (FFighter& F : All)
	{
		USkeletalMeshComponent* Body = F.Body.Get();
		if (F.bDead || (F.Who >= 0 && !Body))
		{
			continue;
		}
		if (F.bRuns)
		{
			const FVector Way = F.Places[F.Place] - F.Where;
			const double Left = Way.Size2D(), Step = FightRunSpeed * Dt;
			const double Was = F.Where.Z;
			F.Where = Step >= Left ? F.Places[F.Place] : F.Where + Way / FMath::Max(Left, 0.1) * Step;
			F.Where.Z = Step >= Left ? F.Where.Z : FMath::FInterpConstantTo(Was, GroundAt(F.Where), Dt, 120.0);          // (up and down the kerb)
			if (Step >= Left)
			{
				F.bRuns = false;
				UGrifinikStoryLibrary::PlaySmooth(Body, Aim, true, 0.25f);
				UGrifinikStoryLibrary::SetSmoothRate(Body, 1.0f);
				F.NextShot = Clock + 0.45;
				F.NextRun = Clock + FMath::FRandRange(3.5, 7.5);
				F.Target = 0;
				F.Left = 0;
			}
		}
		else if (F.Places.Num() > 1 && Clock > F.NextRun)
		{
			F.bRuns = true;
			F.Place = (F.Place + 1) % F.Places.Num();
			UGrifinikStoryLibrary::PlaySmooth(Body, Run, true, 0.2f);
			UGrifinikStoryLibrary::SetSmoothRate(Body, 1.05f);
		}
		const TArray<FVector>& Goals = F.Targets[F.Place];
		if (Goals.IsEmpty())
		{
			continue;
		}
		const FVector Goal = F.bRuns ? F.Places[F.Place] : Goals[F.Target % Goals.Num()];
		const double Turn = FMath::FindDeltaAngleDegrees(F.Yaw, FightYaw(F.Where, Goal));
		F.Yaw += FMath::Clamp(Turn * FMath::Min(1.0, Dt * 9.0), -420.0 * Dt, 420.0 * Dt);
		if (Body)
		{
			Body->SetWorldLocationAndRotation(F.Where, FRotator(0.0, F.Yaw - 90.0, 0.0));
		}
		if (!F.bRuns && Clock >= F.NextShot && FMath::Abs(Turn) < 6.0)
		{
			if (F.Left <= 0)
			{
				F.Left = F.Who < 0 ? 9 : FMath::RandRange(2, 5);
			}
			Fire(F, Goals[F.Target % Goals.Num()]);
			--F.Left;
			F.NextShot = Clock + 0.1;
			if (F.Left == 0)
			{
				F.NextShot = Clock + (F.Who > 0 ? FMath::FRandRange(0.35, 0.9) : FMath::FRandRange(0.8, 2.6));
				F.Target = FMath::RandRange(0, Goals.Num() - 1);
			}
		}
	}
	if (Clock > NextFight)
	{
		NextFight = Clock + FMath::FRandRange(2.6, 4.0);
		Hear(FightSound, SchoolMiddle + FVector(-3500.0, FMath::FRandRange(-500.0, 800.0), 0.0), 0.55f, FMath::FRandRange(0.92f, 1.06f));
	}
	if (NextKill > 0.0 && Clock > NextKill)
	{
		AshShoots();
		NextKill = Clock + (Hits < 2 ? 2.9 : FMath::FRandRange(9.0, 14.0));
	}
}

void AGrifinikStreetFight::Fire(FFighter& F, const FVector& Target)
{
	FVector From = F.Where;
	if (F.Who >= 0)
	{
		const FVector Ahead = FRotator(0.0, F.Yaw, 0.0).Vector(), Right(-Ahead.Y, Ahead.X, 0.0);
		From += (Ahead * Muzzle.X + Right * Muzzle.Y + FVector(0.0, 0.0, Muzzle.Z)) * F.Scale;
	}
	const double Off = F.Who > 0 ? 14.0 : 22.0;
	Shoot(From, Target + FVector(FMath::FRandRange(-Off, Off), FMath::FRandRange(-Off, Off), FMath::FRandRange(0.0, Off)), F.Who > 0 ? FightYellow : FightPurple);
	OurFlare = F.Who > 0 ? 1.0 : OurFlare;
	Flame(From, F.Who < 0 ? FMath::FRandRange(1.1, 1.5) : FMath::FRandRange(0.6, 0.95));
	if (F.Left % 3 == 1)
	{
		Hear(ShotSound, From, 0.16f, FMath::FRandRange(0.72f, 0.9f));
	}
}

void AGrifinikStreetFight::Shoot(const FVector& From, const FVector& To, const FLinearColor& Colour)
{
	const int32 i = NextShotSlot++ % FightShots;
	FShot& S = Shots[i];
	S.From = From;
	S.To = To;
	S.Born = Clock;
	S.Far = FVector::Dist(From, To);
	S.bEnds = true;
	Tracers->SetCustomDataValue(i, 0, Colour.R, false);
	Tracers->SetCustomDataValue(i, 1, Colour.G, false);
	Tracers->SetCustomDataValue(i, 2, Colour.B, false);
	++Fired;
}

void AGrifinikStreetFight::Flame(const FVector& Place, double Size)
{
	if (Flashes.IsEmpty())
	{
		return;
	}
	FFlash& F = Flashes[NextFlash++ % Flashes.Num()];
	if (UStaticMeshComponent* Card = F.Card.Get())
	{
		F.Until = Clock + 0.05;
		F.Pictures = 2;                                                  // (at least two pictures, also when they are slow)
		Card->SetCustomPrimitiveDataFloat(0, FMath::FRandRange(0.0f, 10.0f));
		Card->SetWorldScale3D(FVector(Size));
		Card->SetWorldLocation(Place);
		Card->SetVisibility(true);
	}
}

void AGrifinikStreetFight::Watch()
{
	if (!bWatched)
	{
		bWatched = true;
		NextKill = Clock + 2.4;
	}
}

/** Ash, 120 m away: the light of her shot, and he falls. */
void AGrifinikStreetFight::AshShoots()
{
	while (NextVictim < Victims.Num())
	{
		const int32 i = Victims[NextVictim++];
		if (!All.IsValidIndex(i) || All[i].bDead || !All[i].Body.IsValid())
		{
			continue;
		}
		FFighter& F = All[i];
		Shoot(Sniper, F.Where + FVector(0.0, 0.0, 130.0), FightWhite);
		F.bDead = true;
		++Hits;
		const double From = FMath::FindDeltaAngleDegrees(F.Yaw, FightYaw(F.Where, Sniper));
		const int32 Side = FMath::Abs(From) < 45.0 ? 0 : FMath::Abs(From) > 135.0 ? 1 : From < 0.0 ? 2 : 3;
		if (Deaths.IsValidIndex(Side))
		{
			UGrifinikStoryLibrary::PlaySmooth(F.Body.Get(), Deaths[Side], false, 0.1f);
			F.LimpIn = 1.0;
		}
		Hear(ShotSound, F.Where + FVector(-2500.0, 0.0, 900.0), 0.5f, 0.55f);
		UE_LOG(LogTemp, Display, TEXT("[StreetFight] Ash hits number %d"), i);
		return;
	}
	NextKill = -1.0;
}

void AGrifinikStreetFight::MoveShots()
{
	FVector Eye = FVector::ZeroVector;
	FRotator Look;
	if (const APlayerController* Eyes = GetWorld()->GetFirstPlayerController())
	{
		Eyes->GetPlayerViewPoint(Eye, Look);
	}
	TArray<FTransform> Places;
	Places.Reserve(Shots.Num());
	for (FShot& S : Shots)
	{
		const double Head = (Clock - S.Born) * FightSpeed + 60.0, Tail = FMath::Max(Head - FightTrail, 0.0);
		if (!S.bEnds)
		{
			Places.Add(FTransform(FQuat::Identity, GetActorLocation(), FVector(0.001)));
			continue;
		}
		const FVector Way = (S.To - S.From) / FMath::Max(S.Far, 1.0);
		const double A = FMath::Min(Tail, S.Far), B = FMath::Min(Head, S.Far);
		const double Far = FMath::Max(1.0, FVector::Dist(Eye, S.From + Way * B) / 5000.0);          // (not thinner than a pixel far away)
		Places.Add(FTransform(FRotationMatrix::MakeFromX(Way).ToQuat(), S.From + Way * (A + B) * 0.5,
			FVector(FMath::Max(B - A, 1.0), FightThick * Far, FightThick * Far) / 100.0));
		if (Tail >= S.Far)
		{
			S.bEnds = false;
			Flame(S.To - Way * 6.0, FMath::FRandRange(0.22, 0.4));
		}
	}
	Tracers->BatchUpdateInstancesTransforms(0, Places, true, true, true);
	for (FFlash& F : Flashes)
	{
		UStaticMeshComponent* Card = F.Card.Get();
		if (!Card || !Card->IsVisible())
		{
			continue;
		}
		if (F.Pictures-- <= 0 && Clock > F.Until)
		{
			Card->SetVisibility(false);
			continue;
		}
		Card->SetWorldRotation(FRotationMatrix::MakeFromZ(Eye - Card->GetComponentLocation()).Rotator());
	}
}

void AGrifinikStreetFight::Hear(USoundBase* Sound, const FVector& Place, float Volume, float Pitch) const
{
	if (Sound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Place, FRotator::ZeroRotator, Volume, Pitch, 0.0f, Around);
	}
}

void AGrifinikStreetFight::GetFight(int32& OutBodies, int32& Standing, int32& OutShots, int32& OutHits, bool& bOutShown) const
{
	OutBodies = Bodies.Num();
	Standing = 0;
	for (const FFighter& F : All)
	{
		Standing += F.Who >= 0 && !F.bDead && F.Body.IsValid() ? 1 : 0;
	}
	OutShots = Fired;
	OutHits = Hits;
	bOutShown = bShown;
}
