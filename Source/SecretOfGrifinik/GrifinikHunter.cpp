#include "GrifinikHunter.h"

#include "Algo/BinarySearch.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraShakeBase.h"
#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GrifinikStoryAnim.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/StructOnScope.h"
#include "UObject/UnrealType.h"

namespace
{
	const FName BreaksTag(TEXT("Breaks"));
	const FName UnseenTag(TEXT("Unseen"));
	const FName DressTag(TEXT("Dress"));
	const FName ThrownTag(TEXT("Thrown"));

	constexpr double DressSquare = 500.0;      // (cm)
	constexpr int32 DressMostSquares = 60;
	constexpr double DressFace = 30.0;         // what hangs on a wall is this far in front of it at most
	constexpr double DressEdge = 3.0;          // what only touches the hole's edge stays
	constexpr double DressGround = 6.0;        // ...and what lies on the ground

	constexpr int32 ThrownMost = 8;            // in the air at once
	constexpr double ThrownSlide = 0.3;        // it slides on after it has come down (s)

	constexpr float LooseRun = 1.0f, LooseInside = 0.25f, LooseStand = 0.6f, LooseHit = 0.08f;      // its tentacles

	// its body (cm): on all fours the head is 2.5 m in front of its middle, the long tentacles 5.2 m; 2.3 m wide, 3.2 m high
	constexpr double HuntHalfWide = 125.0;
	constexpr double HuntHigh = 320.0;
	constexpr double HuntCore = 85.0;          // (what only brushes its side stays whole)
	constexpr double HuntReach = 330.0;            // it breaks what is this close in front of it...
	constexpr double HuntDeep = 620.0;             // ...all the way through
	constexpr double HuntBehind = 60.0;
	constexpr double HuntThin = 55.0;          // less than this does not stay beside the hole (over a loose wagon it is 50)

	// how fast it is (cm/s); you sprint 600, it runs at least 4 km/h (120 cm/s) faster
	constexpr double PaceFastest = 1150.0;         // further behind than LeftVeryFar
	constexpr double PaceFast = 1000.0;
	constexpr double PaceClosing = 860.0;
	constexpr double PaceMore = 120.0;             // close behind you: this much faster than you
	constexpr double PaceKill = 900.0;             // you don't run away: it comes to kill
	constexpr double LeftVeryFar = 4000.0, LeftFar = 2200.0, LeftNear = 1300.0;
	// right behind you it snaps at you, and that costs it a moment (then it comes again)
	constexpr double SlipAt = 620.0, SlipTime = 0.9, SlipAgain = 1.4, SlipPace = 0.5;
	// at a corner it brakes so as not to run into you, but all in all only this long (s); then it kills. So nobody runs round it.
	constexpr double TouchAt = 520.0, TouchStop = 430.0, TouchBrakes = 3000.0;
	constexpr double MercyFull = 1.4, MercyBack = 0.2, MercyAt = 560.0, MercyNone = 300.0;
	constexpr double HuntGetsUp = 900.0, HuntBrakes = 1500.0;
	constexpr double PaceOfRun = 700.0, PaceOfWalk = 150.0;      // the speeds the animations are made for
	constexpr double YouReallyRun = 480.0;         // you run at least this fast (or crawl under something this fast: 50)
	constexpr double LazyGive = 0.5;               // you may hesitate this long (s)
	constexpr double CoverNear = 130.0;
	constexpr double YouBackwards = 330.0, YouSideways = 450.0;      // nobody sprints backwards

	constexpr double StrikeAt = 520.0, StrikeHits = 590.0, StrikeRate = 1.5, StrikeTime = 0.63 / StrikeRate, StrikeEnd = 1.1;
	constexpr double StrikeLunge = 450.0;          // it throws itself forward
	// your breath while it hunts you (s of sprint), and how much of it you get back in one second
	constexpr double BreathFull = 46.0, BreathCrawl = 6.0, BreathHide = 1.5, BreathAgain = 8.0;
	constexpr double HuntRoomStop = 470.0;         // it stands this far from a room's wall
	constexpr double HuntCalm = 9.0;           // hold your breath this long (s)
	constexpr double HuntNoise = 0.7;
	constexpr double HuntBackOff = 1300.0;         // then it goes this far back
	constexpr double HuntLoses = 7000.0;         // further along the way than this, and it can't see you: it gives up
	constexpr double HuntCrumb = 60.0;
	constexpr double AgainBehind = 2300.0;     // after you were caught it starts this far behind you
	constexpr double AgainAway = 2000.0;       // and in a straight line at least this far
	constexpr double AgainEvery = 8000.0;

	double FlatGap(const FVector& A, const FVector& B)
	{
		return FVector::Dist2D(A, B);
	}
}

// ---------------------------------------------------------------------------------------------------------------
// The way
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikHunter::FWay::Start(const FVector& P)
{
	Points = {P};
	Far = {0.0};
}

void AGrifinikHunter::FWay::Add(const FVector& P)
{
	if (Points.Num() == 0)
	{
		Start(P);
		return;
	}
	const double Step = FlatGap(Points.Last(), P);
	if (Step > 1.0)
	{
		Far.Add(Far.Last() + Step);
		Points.Add(P);
	}
}

FVector AGrifinikHunter::FWay::At(double Along) const
{
	if (Points.Num() == 0)
	{
		return FVector::ZeroVector;
	}
	if (Along <= 0.0 || Points.Num() == 1)
	{
		return Points[0];
	}
	if (Along >= Length())
	{
		return Points.Last();
	}
	const int32 i = FMath::Clamp(Algo::UpperBound(Far, Along), 1, Points.Num() - 1);
	return FMath::Lerp(Points[i - 1], Points[i], (Along - Far[i - 1]) / FMath::Max(Far[i] - Far[i - 1], 0.001));
}

FVector AGrifinikHunter::FWay::Smooth(double Along) const
{
	FVector Sum = FVector::ZeroVector;
	for (int32 i = -3; i <= 3; ++i)            // (it can't turn on the spot: corners become round)
	{
		Sum += At(Along + i * 50.0);
	}
	return Sum / 7.0;
}

double AGrifinikHunter::FWay::KeepLast(double Long)
{
	const double Cut = Length() - Long;
	int32 First = 0;
	while (First + 2 < Points.Num() && Far[First + 1] < Cut)
	{
		++First;
	}
	if (First == 0)
	{
		return 0.0;
	}
	const double Gone = Far[First];
	Points.RemoveAt(0, First);
	Far.RemoveAt(0, First);
	for (double& F : Far)
	{
		F -= Gone;
	}
	return Gone;
}

// ---------------------------------------------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------------------------------------------

AGrifinikHunter::AGrifinikHunter()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));          // (the mesh looks along its +Y)
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetBoundsScale(2.0f);                                    // (the tentacles reach far out)

	Solid = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Solid"));
	Solid->SetupAttachment(RootComponent);
	Solid->InitCapsuleSize(90.0f, 150.0f);
	Solid->SetRelativeLocation(FVector(0.0, 0.0, 151.0));
	Solid->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Solid->SetCollisionObjectType(ECC_WorldDynamic);
	Solid->SetCollisionResponseToAllChannels(ECR_Ignore);
	Solid->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);     // you can't walk through it
	Solid->SetCanEverAffectNavigation(false);
}

void AGrifinikHunter::BeginPlay()
{
	Super::BeginPlay();
	Body->AddTickPrerequisiteActor(this);                          // (first it moves, then the tentacles follow)
	Home = GetActorLocation();
	HomeYaw = GetActorRotation().Yaw;
	Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (FPackageName::DoesPackageExist(TEXT("/Game/Art/City/Meshes/SM_City_Chunk")))      // (the level uses both, so they are in the finished game too)
	{
		Broke = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/City/Meshes/SM_City_Chunk.SM_City_Chunk"));
		BrokeLook = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/City/Materials/MI_CityConcrete.MI_CityConcrete"));
	}
	Around = NewObject<USoundAttenuation>(this);
	Around->Attenuation.bAttenuate = true;
	Around->Attenuation.bSpatialize = true;
	Around->Attenuation.AttenuationShapeExtents = FVector(700.0, 0.0, 0.0);
	Around->Attenuation.FalloffDistance = 4500.0f;

	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(BreaksTag))
		{
			continue;
		}
		const bool bUnseen = It->ActorHasTag(UnseenTag);
		if (bUnseen)
		{
			It->SetActorHiddenInGame(true);
		}
		TArray<UInstancedStaticMeshComponent*> Boxes;
		It->GetComponents(Boxes);
		for (UInstancedStaticMeshComponent* Of : Boxes)
		{
			const FBox Shape = Of->GetStaticMesh() ? Of->GetStaticMesh()->GetBoundingBox() : FBox(FVector(-50.0), FVector(50.0));
			for (int32 i = 0; i < Of->GetInstanceCount(); ++i)
			{
				FTransform T;
				if (Of->GetInstanceTransform(i, T, true))
				{
					Pieces.Add({Of, i, T, Shape.TransformBy(T), bUnseen});
				}
			}
		}
	}
	FindDress();
	UE_LOG(LogTemp, Display, TEXT("[Hunter] %d boxes can break, %d rooms (%d small), %d pieces of decoration"), Pieces.Num(), RoomMiddles.Num(), SmallRooms,
		Dress.Num());
	Go(EGrifinikHunt::Waits);
}

// ---------------------------------------------------------------------------------------------------------------
// Small things
// ---------------------------------------------------------------------------------------------------------------

FVector AGrifinikHunter::Feet(const ACharacter& You) const
{
	return You.GetActorLocation() - FVector(0.0, 0.0, You.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

int32 AGrifinikHunter::RoomOf(const FVector& P) const
{
	for (int32 i = 0; i < RoomMiddles.Num() && i < RoomHalves.Num(); ++i)
	{
		const FVector D = (P - RoomMiddles[i]).GetAbs();
		if (D.X < RoomHalves[i].X && D.Y < RoomHalves[i].Y && D.Z < RoomHalves[i].Z + 60.0)
		{
			return i;
		}
	}
	return INDEX_NONE;
}

double AGrifinikHunter::FromRoom(int32 Which) const
{
	const FVector D = (GetActorLocation() - RoomMiddles[Which]).GetAbs() - RoomHalves[Which];
	return FVector2D(FMath::Max(D.X, 0.0), FMath::Max(D.Y, 0.0)).Size();
}

bool AGrifinikHunter::Sees(const ACharacter& You) const
{
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(HunterSees), false, this);
	const FVector Eyes = GetActorLocation() + FVector(0.0, 0.0, Now == EGrifinikHunt::Runs || bUnderRoof ? 170.0 : 280.0);
	return !GetWorld()->LineTraceTestByObjectType(Eyes, You.GetActorLocation() + FVector(0.0, 0.0, 40.0),
		FCollisionObjectQueryParams(ECC_WorldStatic), Params);
}

bool AGrifinikHunter::FreeWay(const FVector& To) const
{
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(HunterWay), false, this);
	const FVector Up(0.0, 0.0, 130.0);
	return FMath::Abs(To.Z - GetActorLocation().Z) < 60.0
		&& !GetWorld()->SweepTestByObjectType(GetActorLocation() + Up, To + Up, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
			FCollisionShape::MakeSphere(85.0f), Params);
}

/** ShowSubtitle, ShowBigText and SetObjective are the HUD Blueprint's own functions. */
void AGrifinikHunter::Say(const TCHAR* Function, const FString& Text, double Seconds) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	AHUD* Hud = Controller ? Controller->GetHUD() : nullptr;
	UFunction* Call = Hud ? Hud->FindFunction(Function) : nullptr;
	if (!Call)
	{
		return;
	}
	FStructOnScope Values(Call);
	for (TFieldIterator<FProperty> It(Call); It && It->HasAnyPropertyFlags(CPF_Parm); ++It)
	{
		void* At = It->ContainerPtrToValuePtr<void>(Values.GetStructMemory());
		if (const FStrProperty* String = CastField<FStrProperty>(*It))
		{
			String->SetPropertyValue(At, Text);
		}
		else if (const FNumericProperty* Number = CastField<FNumericProperty>(*It); Number && Number->IsFloatingPoint())
		{
			Number->SetFloatingPointPropertyValue(At, Seconds);
		}
		else if (const FStructProperty* Struct = CastField<FStructProperty>(*It); Struct && Struct->Struct == TBaseStructure<FLinearColor>::Get())
		{
			*static_cast<FLinearColor*>(At) = FLinearColor(1.0f, 0.95f, 0.85f, 1.0f);
		}
	}
	Hud->ProcessEvent(Call, Values.GetStructMemory());
}

void AGrifinikHunter::Hear(USoundBase* Sound, float Volume, float Pitch) const
{
	if (Sound && Volume > 0.01f)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation() + FVector(0.0, 0.0, 120.0), FRotator::ZeroRotator, Volume, Pitch,
			0.0f, Around);
	}
}

void AGrifinikHunter::Shake(const FString& Name, float Scale) const
{
	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (Controller && Scale > 0.02f)
	{
		if (const TSubclassOf<UCameraShakeBase> Class = LoadClass<UCameraShakeBase>(nullptr,
			*FString::Printf(TEXT("/Game/Breakout/Blueprints/%s.%s_C"), *Name, *Name)))
		{
			Controller->ClientStartCameraShake(Class, Scale);
		}
	}
}

void AGrifinikHunter::PlayOn(UAnimSequence* Anim, bool bLoop, float Fade, float Rate)
{
	UGrifinikStoryLibrary::PlaySmooth(Body, Anim, bLoop, Fade);
	UGrifinikStoryLibrary::SetSmoothRate(Body, Rate);
}

/** How freely its tentacles swing. Under a ceiling they stay close. */
void AGrifinikHunter::Loosen(float Amount, float Seconds)
{
	UGrifinikStoryLibrary::LoosenTentacles(Body, bUnderRoof ? FMath::Min(Amount, LooseInside) : Amount, Seconds);
}

void AGrifinikHunter::GetHunt(EGrifinikHunt& OutNow, double& Gap, double& OutWay, double& Speed, int32& OutCatches, int32& Breaks, int32& Heard,
	int32& FooledIt, bool& bOutOver) const
{
	const ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0);
	OutNow = Now;
	Gap = You ? FlatGap(GetActorLocation(), You->GetActorLocation()) : -1.0;
	OutWay = You && Way.Points.Num() > 0 ? Way.Length() - S + FlatGap(Way.Points.Last(), You->GetActorLocation()) : -1.0;
	Speed = Pace;
	OutCatches = Catches;
	Breaks = Broken;
	Heard = HeardYou;
	FooledIt = Fooled;
	bOutOver = bOver;
}

// ---------------------------------------------------------------------------------------------------------------
// What it does
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikHunter::Go(EGrifinikHunt To)
{
	const APlayerController* Yours = GetWorld()->GetFirstPlayerController();
	UE_LOG(LogTemp, Display, TEXT("[Hunter] %.1f %s: %.0f cm from you; you %.0f cm/s at (%.0f, %.0f, %.0f), dawdling %.1f s, patience %.1f s, snaps %d, %s%s"),
		GetWorld()->GetTimeSeconds(), *StaticEnum<EGrifinikHunt>()->GetNameStringByValue(static_cast<int64>(To)),
		FlatGap(GetActorLocation(), LastFeet), YourSpeed, LastFeet.X, LastFeet.Y, LastFeet.Z, Lazy, Mercy, Snaps,
		bPushes ? TEXT("you press a way") : TEXT("no key"), Yours && Yours->IsMoveInputIgnored() ? TEXT(", KEYS OFF") : TEXT(""));
	Now = To;
	Since = 0.0;
	bHit = false;
	bAgain = bAgain && To == EGrifinikHunt::Roars;
	Solid->SetCollisionEnabled(To == EGrifinikHunt::Waits ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryOnly);
	switch (To)
	{
	case EGrifinikHunt::Waits:
	case EGrifinikHunt::Lurks:
		Pace = 0.0;
		PlayOn(Idle, true, 0.4f);
		Loosen(LooseStand, 0.6f);
		break;
	case EGrifinikHunt::Roars:
		Pace = 0.0;
		PlayOn(Threat, false, 0.25f);
		Loosen(LooseStand, 0.4f);
		break;
	case EGrifinikHunt::Drops:
		PlayOn(Drop, false, 0.15f, 1.2f);
		Loosen(LooseRun, 0.4f);
		break;
	case EGrifinikHunt::Runs:
		bUnderRoof = false;
		NextRoof = 0.0;
		PlayOn(Run, true, 0.1f);
		Loosen(LooseRun, 0.3f);
		break;
	case EGrifinikHunt::Bangs:
		PlayOn(Strike, false, 0.16f);
		Loosen(LooseHit, float(0.45 * StrikeTime * StrikeRate));         // (they hit where the animation hits)
		break;
	case EGrifinikHunt::Strikes:
		PlayOn(Strike, false, 0.1f, StrikeRate);
		Loosen(LooseHit, float(0.45 * StrikeTime));
		break;
	case EGrifinikHunt::Listens:
		Noise = Calm = 0.0;
		NextSniff = 0.6;
		NextHeart = 0.2;
		PlayOn(Idle, true, 0.4f);
		Loosen(LooseStand, 0.6f);
		break;
	case EGrifinikHunt::GoesAway:
		PlayOn(Walk, true, 0.4f, 1.1f);
		Loosen(LooseRun, 0.5f);
		break;
	case EGrifinikHunt::Caught:
		break;
	}
}

/** Your way, every step of it: where you got through is where it comes from. */
void AGrifinikHunter::Follow(const ACharacter& You, float Dt)
{
	const FVector P = Feet(You);
	const double Step = bKnown ? FlatGap(P, LastFeet) : 0.0;
	if (!bKnown || Step > 300.0 + 1500.0 * Dt)                     // a scene (or a test) has put you there
	{
		YourSpeed = 0.0;
		YourVelocity = FVector::ZeroVector;
		Way.Start(P);
		Trail.Start(P);
		S = 0.0;
		if (Now != EGrifinikHunt::Waits && Now != EGrifinikHunt::Caught)
		{
			SetActorLocationAndRotation(Home, FRotator(0.0, HomeYaw, 0.0));
			Go(EGrifinikHunt::Waits);
		}
	}
	else if (Dt > 0.0f)
	{
		YourSpeed = FMath::FInterpTo(YourSpeed, Step / Dt, Dt, 8.0);
		YourVelocity = FMath::VInterpTo(YourVelocity, FVector(P.X - LastFeet.X, P.Y - LastFeet.Y, 0.0) / Dt, Dt, 8.0);
		YourWay += Step;
	}
	LastFeet = P;
	bKnown = true;
	if (You.GetCharacterMovement()->IsMovingOnGround() && FlatGap(Way.Points.Last(), P) > HuntCrumb)
	{
		Way.Add(P);
		Trail.Add(P);
		if (Trail.Length() > 30000.0)
		{
			Trail.KeepLast(20000.0);
		}
		if (Way.Length() > 30000.0)
		{
			S -= Way.KeepLast(20000.0);
		}
	}
	// (crawling only counts under something, and in the last step before it and after it)
	const auto Under = [this, &You](double Ahead)
	{
		const FVector Back = You.GetActorLocation() + YourVelocity.GetSafeNormal2D() * Ahead;
		return GetWorld()->LineTraceTestByObjectType(Back, Back + FVector(0.0, 0.0, 130.0), FCollisionObjectQueryParams(ECC_WorldStatic),
			FCollisionQueryParams(SCENE_QUERY_STAT(HunterCover), false, this));
	};
	bCrawls = You.IsCrouched() && (Under(0.0) || Under(CoverNear) || Under(-CoverNear));
	const bool bRuns = YourSpeed > (bCrawls ? 50.0 : YouReallyRun);
	Lazy = bRuns ? 0.0 : Lazy + Dt;
}

void AGrifinikHunter::StartHunt(const ACharacter& You)
{
	SavedWay = FWay();
	Mercy = MercyFull;
	Way.Start(GetActorLocation());
	Way.Add(Feet(You));
	Trail = Way;
	S = 0.0;
	Off = GetActorLocation() - Way.Smooth(0.0);
	Hear(RoarSound, 1.0f, 0.72f);
	Shake(TEXT("BP_FearShake"), 1.5f);
	Go(EGrifinikHunt::Roars);
}

namespace
{
	/** The player is a Blueprint: its numbers by their names. */
	double YourValue(const ACharacter& You, const TCHAR* Name, double Otherwise)
	{
		const FNumericProperty* Number = FindFProperty<FNumericProperty>(You.GetClass(), Name);
		return Number && Number->IsFloatingPoint() ? Number->GetFloatingPointPropertyValue(Number->ContainerPtrToValuePtr<void>(&You)) : Otherwise;
	}

	void SetYourValue(ACharacter& You, const TCHAR* Name, double Value)
	{
		const FNumericProperty* Number = FindFProperty<FNumericProperty>(You.GetClass(), Name);
		if (Number && Number->IsFloatingPoint())
		{
			Number->SetFloatingPointPropertyValue(Number->ContainerPtrToValuePtr<void>(&You), Value);
		}
	}

	bool YourFlag(const ACharacter& You, const TCHAR* Name)
	{
		const FBoolProperty* Flag = FindFProperty<FBoolProperty>(You.GetClass(), Name);
		return Flag && Flag->GetPropertyValue_InContainer(&You);
	}

	void SetYourPace(ACharacter& You)
	{
		You.GetCharacterMovement()->MaxWalkSpeed = YourFlag(You, TEXT("Recovering")) ? YourValue(You, TEXT("Recovering Walk Speed"), 430.0)
			: YourFlag(You, TEXT("Wants to Sprint")) ? YourValue(You, TEXT("Sprint Speed"), 600.0)
			: YourValue(You, TEXT("Walk Speed"), 170.0);
	}

	/** You have breath again: no more staggering. */
	void CanSprint(ACharacter& You)
	{
		if (const FBoolProperty* Flag = FindFProperty<FBoolProperty>(You.GetClass(), TEXT("Recovering")))
		{
			Flag->SetPropertyValue_InContainer(&You, false);
		}
		SetYourPace(You);
	}
}

/** While it hunts you, you can't sprint without end: your breath lasts about as far as the next place to hide. There, and while
 *  you crawl, you get some of it back. The player's own FearLegs (the chase in Mission 1) makes the heart beat louder then. */
void AGrifinikHunter::Breathe(ACharacter& You, float Dt)
{
	const bool bWant = Now != EGrifinikHunt::Waits && !bOver;
	if (bWant != bBreath)
	{
		bBreath = bWant;
		if (bWant)
		{
			FreeTime = YourValue(You, TEXT("Sprint Time"), 9.0);
			FreeSpeed = YourValue(You, TEXT("Sprint Speed"), 600.0);
		}
		if (UFunction* Call = You.FindFunction(TEXT("FearLegs")))
		{
			FStructOnScope Values(Call);
			if (const FBoolProperty* On = CastField<FBoolProperty>(Call->PropertyLink))
			{
				On->SetPropertyValue_InContainer(Values.GetStructMemory(), bWant);
			}
			You.ProcessEvent(Call, Values.GetStructMemory());
		}
		SetYourValue(You, TEXT("Sprint Speed"), FreeSpeed);
		SetYourValue(You, TEXT("Sprint Time"), bWant ? BreathFull : FreeTime);
		bFresh = true;
	}
	const bool bTired = bBreath && YourFlag(You, TEXT("Recovering"));
	if (bTired && !bWasTired)
	{
		Say(TEXT("ShowSubtitle"), TEXT("You are out of breath!"), 2.5);
	}
	bWasTired = bTired;
	// backwards and sideways you are slower
	const FVector Push = You.GetLastMovementInputVector().GetSafeNormal2D();
	bPushes = !Push.IsZero();
	const double Forward = bWant && !Push.IsZero() ? FVector::DotProduct(Push, You.GetControlRotation().RotateVector(FVector::ForwardVector).GetSafeNormal2D()) : 1.0;
	const double Limit = Forward < -0.3 ? YouBackwards : Forward < 0.3 ? YouSideways : 0.0;
	if (Limit > 0.0 && You.GetCharacterMovement()->MaxWalkSpeed > Limit)
	{
		You.GetCharacterMovement()->MaxWalkSpeed = Limit;
		bHeldBack = true;
	}
	else if (Limit <= 0.0 && bHeldBack)
	{
		bHeldBack = false;
		SetYourPace(You);
	}

	double Breath = YourValue(You, TEXT("Sprint Meter"), 0.0);
	if (bFresh)
	{
		bFresh = false;
		Breath = bBreath ? BreathFull : FreeTime;
		CanSprint(You);
	}
	else
	{
		const double Rest = !bBreath || Now == EGrifinikHunt::Caught ? 0.0 : You.IsCrouched() ? BreathCrawl
			: Room != INDEX_NONE && YourSpeed < 200.0 ? BreathHide : 0.0;
		if (Rest <= 0.0)
		{
			return;
		}
		Breath = FMath::Min(BreathFull, Breath + Rest * Dt);
		if (Breath > BreathAgain && YourFlag(You, TEXT("Recovering")))
		{
			CanSprint(You);
		}
	}
	SetYourValue(You, TEXT("Sprint Meter"), Breath);
	SetYourValue(You, TEXT("LastBreath"), Breath);                 // (FearLegs: on your own you get nearly nothing back)
}

/** One step along the way, rounded at the corners. */
void AGrifinikHunter::Move(float Dt, bool bForward)
{
	S = FMath::Clamp(S + (bForward ? Pace : -Pace) * Dt, 0.0, Way.Length());
	Off *= FMath::Exp(-5.0 * Dt);
	const FVector P = Way.Smooth(S) + Off;
	const FVector D = Way.At(S + (bForward ? 260.0 : -200.0)) - P;
	SetActorLocation(P, false, nullptr, ETeleportType::None);
	const double Climb = FMath::RadiansToDegrees(FMath::Atan2(Way.Smooth(S + 130.0).Z - Way.Smooth(S - 130.0).Z, 260.0));     // (stairs)
	Tilt = FMath::FInterpTo(Tilt, bForward ? Climb : -Climb, Dt, 8.0);
	if (D.Size2D() > 40.0)
	{
		TurnTo(FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)), Dt, bForward ? 300.0 : 130.0);
	}
}

void AGrifinikHunter::TurnTo(double Yaw, float Dt, double MaxRate)
{
	const double Left = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, Yaw);
	TurnRate = FMath::FInterpTo(TurnRate, FMath::Clamp(Left * 6.0, -MaxRate, MaxRate), Dt, 12.0);
	const double Step = FMath::Clamp(TurnRate * Dt, -FMath::Abs(Left), FMath::Abs(Left));
	SetActorRotation(FRotator(Pace > 1.0 ? Tilt : 0.0, GetActorRotation().Yaw + Step, 0.0));
}

/** You hear and feel it come. */
void AGrifinikHunter::Steps(float Dt)
{
	StepWay += Pace * Dt;
	if (StepWay < PaceOfRun * 0.3)                                  // (two landings in every jump of 0.6 s)
	{
		return;
	}
	StepWay = 0.0;
	Hear(StepSound, 1.0f, FMath::FRandRange(0.62f, 0.74f));
	const ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0);
	const double Gap = You ? FlatGap(GetActorLocation(), You->GetActorLocation()) : 9999.0;
	Shake(TEXT("BP_FlinchShake"), 0.35f * FMath::Square(FMath::Clamp(1.3 - Gap / 2200.0, 0.0, 1.0)));
}

void AGrifinikHunter::RunOn(const ACharacter& You, float Dt)
{
	const FVector P = Feet(You);
	const double Left = Way.Length() - S + FlatGap(Way.Points.Last(), P);
	const bool bOtherFloor = FMath::Abs(P.Z - GetActorLocation().Z) > 150.0;       // (right above it you are still far away)
	const double Gap = bOtherFloor ? FMath::Max(Left, FlatGap(GetActorLocation(), P)) : FlatGap(GetActorLocation(), P);

	// nothing in between: straight at you
	if (Since > NextLook)
	{
		NextLook = Since + 0.2;
		if (Left > Gap * 1.08 + 60.0 && FreeWay(P))
		{
			const FVector Here = GetActorLocation();
			Way.Start(Here);
			Way.Add(P);
			S = 0.0;
			Off = Here - Way.Smooth(0.0);
		}
		else if (Left > HuntLoses && !Sees(You))
		{
			Say(TEXT("ShowSubtitle"), TEXT("It has lost you. For now."), 4.0);
			SetActorLocationAndRotation(Home, FRotator(0.0, HomeYaw, 0.0));
			Go(EGrifinikHunt::Waits);
			return;
		}
	}

	double Want, Brake = HuntBrakes;
	bool bTouch = false;
	if (Lazy < LazyGive)
	{
		Want = Left > LeftVeryFar ? PaceFastest : Left > LeftFar ? PaceFast : Left > LeftNear ? PaceClosing : YourSpeed + PaceMore;
		const bool bPatient = Mercy > 0.0;                         // (used up: nothing holds it back any more)
		if (bPatient && Left < SlipAt && Hunted > Slipped + SlipAgain)
		{
			Slipped = Hunted;
			++Snaps;
			if (Snaps % 3 == 1)
			{
				Hear(RoarSound, 0.45f, FMath::FRandRange(0.95f, 1.15f));
			}
		}
		if (bPatient && Hunted < Slipped + SlipTime)
		{
			Want = SlipPace * YourSpeed;
		}
		const double Soon = bOtherFloor ? Gap : FMath::Min(Gap, FlatGap(GetActorLocation(), P + YourVelocity * 0.5));
		if (bPatient && (Left < TouchAt || Soon < TouchAt))
		{
			Want = Soon < TouchStop ? 0.0 : 0.3 * YourSpeed;
			Brake = TouchBrakes;
			bTouch = true;
		}
		if (bCrawls && Left < LeftNear)
		{
			if (Left < 760.0 && Gap < 760.0)
			{
				Hear(RoarSound, 0.6f, 0.9f);
				if (!bToldCrawl)
				{
					bToldCrawl = true;
					Say(TEXT("ShowSubtitle"), TEXT("It doesn't fit under here. Catch your breath, but keep crawling!"), 3.5);
				}
				Go(EGrifinikHunt::Bangs);
				return;
			}
			Want = 380.0;
		}
	}
	else
	{
		Want = Left > LeftFar ? PaceFast : PaceKill;
	}
	Mercy = bTouch ? FMath::Max(0.0, Mercy - Dt) : Gap > SlipAt ? FMath::Min(MercyFull, Mercy + MercyBack * Dt) : Mercy;
	Pace = FMath::FInterpConstantTo(Pace, Want, Dt, Want > Pace ? HuntGetsUp : Brake);

	// you are in a room: it stops outside
	if (Room != INDEX_NONE && !bHeard && FromRoom(Room) < HuntRoomStop + Pace * 0.25)
	{
		Go(EGrifinikHunt::Listens);
		return;
	}
	if (((Gap < StrikeAt && Lazy > LazyGive) || (Gap < MercyAt && Mercy <= 0.0) || Gap < MercyNone)
		&& (!bCrawls || Lazy > LazyGive) && Sees(You))
	{
		Hear(RoarSound, 0.8f, 0.85f);
		Go(EGrifinikHunt::Strikes);
		return;
	}
	Move(Dt);
	if (RunInside && Since > NextRoof)
	{
		NextRoof = Since + 0.25;
		const FVector Back = GetActorLocation() + GetActorForwardVector().GetSafeNormal2D() * 120.0 + FVector(0.0, 0.0, 130.0);
		const bool bRoof = GetWorld()->LineTraceTestByObjectType(Back, Back + FVector(0.0, 0.0, 330.0),
			FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(HunterRoof), false, this));
		if (bRoof != bUnderRoof)
		{
			bUnderRoof = bRoof;
			UGrifinikStoryLibrary::PlayInStep(Body, bRoof ? RunInside : Run, 0.3f);
			Loosen(LooseRun, bRoof ? 0.2f : 0.5f);
		}
	}
	UGrifinikStoryLibrary::SetSmoothRate(Body, FMath::Clamp(Pace / PaceOfRun, 0.55, 1.45));
	Steps(Dt);
	BreakThrough();
}

void AGrifinikHunter::Tick(float Dt)
{
	Super::Tick(Dt);
	FlyOn(Dt);
	ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!You)
	{
		return;
	}
	if (!bKnown && FParse::Param(FCommandLine::Get(), TEXT("NearHunter")))      // (play_city.ps1 -Monster: start close to it)
	{
		const FVector At = Home + GetActorForwardVector() * 5600.0;
		You->SetActorLocation(At + FVector(0.0, 0.0, You->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 5.0), false, nullptr,
			ETeleportType::TeleportPhysics);
		if (You->GetController())
		{
			You->GetController()->SetControlRotation(FRotator(0.0, HomeYaw + 180.0, 0.0));
		}
	}
	Since += Dt;
	Hunted += Dt;
	Breathe(*You, Dt);
	if (Now == EGrifinikHunt::Caught)
	{
		CatchOn(*You);
		return;
	}
	Follow(*You, Dt);
	const FVector P = Feet(*You);
	const double Gap = FlatGap(GetActorLocation(), P);
	const int32 WasIn = Room;
	Room = RoomOf(P);
	bHeard = bHeard && Room != INDEX_NONE;
	if (WasIn != INDEX_NONE && Room == INDEX_NONE)
	{
		Remember(*You, true);                                      // a new start behind every room
	}

	// the safe house: over
	const FVector InSafe = (P - SafeMiddle).GetAbs();
	if (bHunted && !bOver && SafeHalf.X > 0.0 && InSafe.X < SafeHalf.X && InSafe.Y < SafeHalf.Y)
	{
		bOver = true;
		Say(TEXT("SetObjective"), FString());
		Say(TEXT("ShowBigText"), TEXT("You got away"), 4.0);
		if (Now == EGrifinikHunt::Runs || Now == EGrifinikHunt::Drops)
		{
			Hear(RoarSound, 0.8f, 0.72f);
		}
	}

	switch (Now)
	{
	case EGrifinikHunt::Waits:
		if (Gap < SeesAt && Room == INDEX_NONE && FMath::Abs(P.Z - GetActorLocation().Z) < 250.0 && Sees(*You)
			&& !(SafeHalf.X > 0.0 && InSafe.X < SafeHalf.X && InSafe.Y < SafeHalf.Y))
		{
			bHunted = true;
			bOver = false;
			StartHunt(*You);
			Say(TEXT("SetObjective"), TEXT("RUN! (Shift) Follow the red flares"));
			Say(TEXT("ShowSubtitle"), TEXT("Bronn: RUN! Follow the red flares!"), 4.5);
			Remember(*You, true);
		}
		break;

	case EGrifinikHunt::Roars:
		TurnTo((P - GetActorLocation()).Rotation().Yaw, Dt, 160.0);
		if (Gap < StrikeAt && Since > 0.4 && Sees(*You))           // (you come close to have a look)
		{
			Go(EGrifinikHunt::Strikes);
		}
		else if (Since > 2.6 || (Since > 0.6 && Gap < 1200.0 && !bAgain))      // (after a catch you always get that long)
		{
			Go(EGrifinikHunt::Drops);
		}
		break;

	case EGrifinikHunt::Drops:
		Pace = FMath::FInterpConstantTo(Pace, 320.0, Dt, HuntGetsUp);
		Move(Dt);
		BreakThrough();
		if (Since > 0.43)
		{
			NextLook = 0.0;
			Go(EGrifinikHunt::Runs);
		}
		break;

	case EGrifinikHunt::Runs:
		if (bOver && Room == INDEX_NONE)
		{
			Pace = FMath::FInterpConstantTo(Pace, 0.0, Dt, HuntBrakes);
			Move(Dt);
			if (Pace < 60.0)
			{
				Go(EGrifinikHunt::GoesAway);
			}
			break;
		}
		RunOn(*You, Dt);
		break;

	case EGrifinikHunt::Bangs:
		Pace = FMath::FInterpConstantTo(Pace, 0.0, Dt, HuntBrakes);
		Move(Dt);
		if (!bHit && Since > StrikeTime * StrikeRate)
		{
			bHit = true;
			Loosen(LooseRun, 0.35f);                               // (and now they swing on)
			Hear(StepSound, 1.0f, 0.5f);
			Shake(TEXT("BP_FlinchShake"), 0.9f);
		}
		if (Since > 1.35)
		{
			Go(EGrifinikHunt::Drops);
		}
		break;

	case EGrifinikHunt::Strikes:
		Pace = Since < StrikeTime ? FMath::Max(StrikeLunge, Pace - HuntBrakes * Dt) : FMath::FInterpConstantTo(Pace, 0.0, Dt, TouchBrakes);
		if (Gap > 200.0)
		{
			Move(Dt);
		}
		TurnTo((P - GetActorLocation()).Rotation().Yaw, Dt, 300.0);
		if (!bHit && Since > StrikeTime)
		{
			bHit = true;
			Loosen(LooseRun, 0.35f);
			Hear(StepSound, 1.0f, 0.5f);
			if (!bOver && Gap < StrikeHits && FMath::Abs(P.Z - GetActorLocation().Z) < 250.0 && Sees(*You))
			{
				Catch(*You);
				break;
			}
			Shake(TEXT("BP_FlinchShake"), 0.7f);
		}
		if (Since > StrikeEnd)
		{
			Go(EGrifinikHunt::Drops);
		}
		break;

	case EGrifinikHunt::Listens:
	{
		if (Pace > 0.0)                                            // (it comes to a stop)
		{
			Pace = FMath::FInterpConstantTo(Pace, 0.0, Dt, 2.0 * HuntBrakes);
			Move(Dt);
		}
		const bool bSmall = Room != INDEX_NONE && Room < SmallRooms;
		if (bSmall && !bToldRoom && Since > 0.3)
		{
			bToldRoom = true;
			Say(TEXT("ShowSubtitle"), TEXT("Don't move. Hold your breath. It listens."), 5.0);
		}
		if (Since > NextSniff)
		{
			NextSniff = Since + FMath::FRandRange(2.6, 3.4);
			Hear(SniffSound, 1.0f, 0.75f);
		}
		if (bSmall && Since > NextHeart)
		{
			NextHeart = Since + 4.3;
			UGameplayStatics::PlaySound2D(this, HeartSound, 0.9f);
		}
		if (Room == INDEX_NONE)                                    // you came out
		{
			if (Gap < StrikeAt && Sees(*You))
			{
				Go(EGrifinikHunt::Strikes);
			}
			else
			{
				Hear(RoarSound, 0.9f, 0.8f);
				Go(Gap < 900.0 ? EGrifinikHunt::Drops : EGrifinikHunt::Roars);
			}
			break;
		}
		TurnTo((RoomMiddles[Room] - GetActorLocation()).Rotation().Yaw, Dt, 120.0);
		if (bSmall && Since > 1.5)                                 // (the first steps to a corner don't count)
		{
			Noise += YourSpeed > 300.0 ? 2.5 * Dt : YourSpeed > 30.0 ? Dt : 0.0;
			if (Noise > HuntNoise)
			{
				++HeardYou;
				Say(TEXT("ShowSubtitle"), TEXT("It heard you. RUN!"), 2.5);
				Hear(RoarSound, 1.0f, 0.8f);
				bHeard = true;                                     // (now the walls don't help you: it comes through)
				Go(EGrifinikHunt::Bangs);
				break;
			}
		}
		Calm += Dt;
		if (Calm > HuntCalm)
		{
			if (bSmall)
			{
				++Fooled;
				Say(TEXT("ShowSubtitle"), TEXT("It gives up... Now! Out the other side!"), 4.0);
			}
			Go(EGrifinikHunt::GoesAway);
		}
		break;
	}

	case EGrifinikHunt::GoesAway:
	case EGrifinikHunt::Lurks:
		if (Now == EGrifinikHunt::GoesAway)
		{
			Pace = PaceOfWalk * 1.1;
			Move(Dt, false);
			if (Pace * Since > (bOver ? 4.0 : 1.0) * HuntBackOff || S < 20.0)
			{
				Go(EGrifinikHunt::Lurks);
			}
		}
		if (bOver)
		{
			const bool bSafe = InSafe.X < SafeHalf.X && InSafe.Y < SafeHalf.Y;
			if (!bSafe && Gap < 1300.0 && Sees(*You))              // you go out to it again
			{
				bOver = false;
				StartHunt(*You);
				Say(TEXT("SetObjective"), TEXT("RUN! (Shift) Don't stop"));
				Remember(*You, true);
			}
			else if (Since > 2.0 && (!Body->WasRecentlyRendered(0.4f) || Gap > 9000.0))      // gone when nobody looks
			{
				SetActorLocationAndRotation(Home, FRotator(0.0, HomeYaw, 0.0));
				Go(EGrifinikHunt::Waits);
			}
			break;
		}
		if (Room == INDEX_NONE && Gap < StrikeAt && Sees(*You))
		{
			Go(EGrifinikHunt::Strikes);
		}
		else if (Room == INDEX_NONE && !(You->IsCrouched() && Gap > 700.0) && (YourSpeed > 30.0 || Gap < 900.0))
		{
			Hear(RoarSound, 1.0f, 0.75f);
			Shake(TEXT("BP_FearShake"), 1.2f);
			Go(EGrifinikHunt::Roars);
		}
		break;

	default:
		break;
	}

	if (Now == EGrifinikHunt::Runs && !bOver && YourWay - SavedAt > AgainEvery)
	{
		Remember(*You, false);
	}
}

// ---------------------------------------------------------------------------------------------------------------
// Too narrow: it breaks it
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikHunter::BreakThrough()
{
	const FVector Here = GetActorLocation();
	const FVector Ahead = GetActorForwardVector().GetSafeNormal2D();
	const FVector Side(-Ahead.Y, Ahead.X, 0.0);
	const FTransform Own(FRotationMatrix::MakeFromXZ(Ahead, FVector::UpVector).ToQuat(), Here);
	const FBox Front(FVector(-HuntBehind, -HuntCore, 25.0), FVector(HuntReach, HuntCore, HuntHigh));
	const FBox FrontBounds = Front.TransformBy(Own);
	const FBox Unit(FVector(-50.0), FVector(50.0));
	const int32 Count = Pieces.Num();                              // (new ones come at the end: they are what is left over)
	for (int32 i = 0; i < Count; ++i)
	{
		if (!Pieces[i].Bounds.IsValid || !Pieces[i].Bounds.Intersect(FrontBounds))
		{
			continue;
		}
		// really in the way, not only beside it? (each one seen in the other one's directions)
		const FTransform Frame(Pieces[i].Place.GetRotation(), Pieces[i].Place.GetLocation());
		const FVector Half = Pieces[i].Place.GetScale3D().GetAbs() * 50.0;
		if (Unit.TransformBy(Pieces[i].Place * Own.Inverse()).Intersect(Front)
			&& Front.TransformBy(Own * Frame.Inverse()).Intersect(FBox(-Half, Half)))
		{
			Cut(i, Ahead, Side);
		}
	}
}

/** The piece gets a hole as big as the monster; what is left stays as up to six smaller boxes. */
void AGrifinikHunter::Cut(int32 PieceIndex, const FVector& Ahead, const FVector& Side)
{
	const FPiece Piece = Pieces[PieceIndex];
	UInstancedStaticMeshComponent* Of = Piece.Of.Get();
	if (!Of)
	{
		return;
	}
	// in the box's own directions, in cm
	const FTransform Frame(Piece.Place.GetRotation(), Piece.Place.GetLocation());
	const FVector Half = Piece.Place.GetScale3D().GetAbs() * 50.0;
	const FVector Here = GetActorLocation();

	// seen from above: the strip it runs through, cut off at the box's sides
	TArray<FVector> Strip;
	for (const FVector2D& P : {FVector2D(-HuntBehind, -HuntHalfWide), FVector2D(HuntDeep, -HuntHalfWide), FVector2D(HuntDeep, HuntHalfWide),
		FVector2D(-HuntBehind, HuntHalfWide)})
	{
		Strip.Add(Frame.InverseTransformPosition(Here + Ahead * P.X + Side * P.Y));
	}
	for (int32 Edge = 0; Edge < 4 && Strip.Num() > 0; ++Edge)
	{
		const int32 Axis = Edge / 2;
		const double Sign = Edge % 2 ? 1.0 : -1.0;
		TArray<FVector> In;
		for (int32 i = 0; i < Strip.Num(); ++i)
		{
			const FVector& A = Strip[i];
			const FVector& B = Strip[(i + 1) % Strip.Num()];
			const double Da = Half[Axis] - Sign * A[Axis], Db = Half[Axis] - Sign * B[Axis];
			if (Da >= 0.0)
			{
				In.Add(A);
			}
			if ((Da >= 0.0) != (Db >= 0.0))
			{
				In.Add(FMath::Lerp(A, B, Da / (Da - Db)));
			}
		}
		Strip = MoveTemp(In);
	}
	if (Strip.Num() < 3)
	{
		return;
	}
	const FBox All(-Half, Half);
	FBox Hole(Strip);
	Hole.Min.Z = -Half.Z;
	Hole.Max.Z = FMath::Min(Half.Z, Frame.InverseTransformPosition(FVector(Frame.GetLocation().X, Frame.GetLocation().Y, Here.Z + HuntHigh)).Z);
	if (Hole.GetSize().GetMin() < 1.0)
	{
		return;
	}
	for (int32 Axis = 0; Axis < 3; ++Axis)                         // (no thin slices that hang in the air)
	{
		if (Hole.Min[Axis] + Half[Axis] < HuntThin)
		{
			Hole.Min[Axis] = -Half[Axis];
		}
		if (Half[Axis] - Hole.Max[Axis] < HuntThin)
		{
			Hole.Max[Axis] = Half[Axis];
		}
	}

	TArray<FBox> Rest;
	FBox Left = All;
	for (int32 Axis = 0; Axis < 3; ++Axis)
	{
		if (Hole.Min[Axis] - Left.Min[Axis] > 1.0)
		{
			FBox B = Left;
			B.Max[Axis] = Hole.Min[Axis];
			Rest.Add(B);
		}
		if (Left.Max[Axis] - Hole.Max[Axis] > 1.0)
		{
			FBox B = Left;
			B.Min[Axis] = Hole.Max[Axis];
			Rest.Add(B);
		}
		Left.Min[Axis] = Hole.Min[Axis];
		Left.Max[Axis] = Hole.Max[Axis];
	}
	if (Piece.bUnseen)                                             // (nobody would see what is left of it)
	{
		Rest.Reset();
	}
	Of->UpdateInstanceTransform(Piece.Index, FTransform(Piece.Place.GetRotation(), Piece.Place.GetLocation(), FVector::ZeroVector), true, true, true);
	Pieces[PieceIndex].Bounds.Init();
	for (const FBox& B : Rest)
	{
		if (B.GetSize().GetMin() < 8.0 || B.GetVolume() < 60000.0)     // (crumbs are left out)
		{
			continue;
		}
		const FTransform T(Piece.Place.GetRotation(), Frame.TransformPosition(B.GetCenter()), B.GetSize() / 100.0);
		const int32 New = Of->AddInstance(T, true);
		if (const int32 Floats = Of->NumCustomDataFloats; Floats > 0 && Of->PerInstanceSMCustomData.IsValidIndex((Piece.Index + 1) * Floats - 1))
		{
			const TArray<float> Own(&Of->PerInstanceSMCustomData[Piece.Index * Floats], Floats);      // (its colour and the like)
			Of->SetCustomData(New, Own, true);
		}
		Pieces.Add({Of, New, T, FBox(FVector(-50.0), FVector(50.0)).TransformBy(T)});
	}
	const bool bAside = Undress(Frame, Half, Piece.bUnseen ? All : Hole, Ahead, Side);
	if (!Piece.bUnseen || !bAside)                                 // (a car flies away as a whole, no stones come out of it)
	{
		Throw(*Of, Piece.Index, Piece.bUnseen, Hole, Frame, Ahead);
	}
	if (GetWorld()->GetTimeSeconds() - LastBreak > 0.35)
	{
		LastBreak = GetWorld()->GetTimeSeconds();
		++Broken;
		Hear(StepSound, 1.0f, 0.45f);
		const ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0);
		const double Gap = You ? FlatGap(Here, You->GetActorLocation()) : 9999.0;
		Shake(TEXT("BP_FlinchShake"), 1.0f * FMath::Clamp(1.2 - Gap / 2500.0, 0.0, 1.0));
	}
}

/** What the flying pieces of this box are made of: its own surface in its own colour. */
UMaterialInterface* AGrifinikHunter::ChunkLook(const UInstancedStaticMeshComponent& Of, int32 Index, bool bUnseen)
{
	UMaterialInterface* Own = Of.GetMaterial(0);
	const int32 Floats = Of.NumCustomDataFloats;
	if (bUnseen && BrokeLook)
	{
		return BrokeLook;
	}
	if (!Own || Floats < 3 || !Of.PerInstanceSMCustomData.IsValidIndex((Index + 1) * Floats - 1))
	{
		return Own;
	}
	const float* C = &Of.PerInstanceSMCustomData[Index * Floats];
	const FString Name = FString::Printf(TEXT("%s %.2f %.2f %.2f"), *Own->GetName(), C[0], C[1], C[2]);
	if (const TObjectPtr<UMaterialInterface>* Known = ChunkLooks.Find(Name))
	{
		return *Known;
	}
	UMaterialInstanceDynamic* New = UMaterialInstanceDynamic::Create(Own, this);
	New->SetVectorParameterValue(TEXT("Tint"), FLinearColor(C[0], C[1], C[2]));      // (a single piece has no numbers of its own)
	ChunkLooks.Add(Name, New);
	return New;
}

/** What was in the hole flies ahead of it. Never more than about 100 pieces at once: the oldest go first. */
void AGrifinikHunter::Throw(const UInstancedStaticMeshComponent& Of, int32 Index, bool bUnseen, const FBox& Hole, const FTransform& Frame, const FVector& Ahead)
{
	UMaterialInterface* Look = ChunkLook(Of, Index, bUnseen);
	const FVector Size = Hole.GetSize();
	int32 N[3];
	for (int32 Axis = 0; Axis < 3; ++Axis)
	{
		N[Axis] = FMath::Clamp(FMath::RoundToInt32(Size[Axis] / 95.0), 1, 6);
	}
	while (N[0] * N[1] * N[2] > 18)                                // (not too many at once, and no long beams)
	{
		--N[N[0] >= N[1] && N[0] >= N[2] ? 0 : N[1] >= N[2] ? 1 : 2];
	}
	Flying.RemoveAll([](const TWeakObjectPtr<AActor>& Piece) { return !Piece.IsValid(); });
	for (; Flying.Num() > 90; Flying.RemoveAt(0))
	{
		Flying[0]->Destroy();
	}
	const FVector Cell(Size.X / N[0], Size.Y / N[1], Size.Z / N[2]);
	for (int32 x = 0; x < N[0]; ++x)
	{
		for (int32 y = 0; y < N[1]; ++y)
		{
			for (int32 z = 0; z < N[2]; ++z)
			{
				const FVector Middle = Hole.Min + FVector((x + 0.5) * Cell.X, (y + 0.5) * Cell.Y, (z + 0.5) * Cell.Z);
				const FTransform T(Frame.GetRotation(), Frame.TransformPosition(Middle), Cell * 0.8 / 100.0);
				FActorSpawnParameters Params;
				Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				AStaticMeshActor* Chunk = GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), T, Params);
				if (!Chunk)
				{
					continue;
				}
				Chunk->SetLifeSpan(bUnderRoof ? FMath::FRandRange(2.0f, 3.5f) : FMath::FRandRange(5.0f, 8.0f));
				Flying.Add(Chunk);
				UStaticMeshComponent* C = Chunk->GetStaticMeshComponent();
				C->SetMobility(EComponentMobility::Movable);
				C->SetStaticMesh(Cube);
				C->SetWorldScale3D(T.GetScale3D());
				C->SetMaterial(0, Look);
				if (Broke)                                         // (you see a broken piece; the box in it is what falls and rolls)
				{
					UStaticMeshComponent* Seen = NewObject<UStaticMeshComponent>(Chunk);
					Seen->SetMobility(EComponentMobility::Movable);
					Seen->SetupAttachment(C);
					Seen->SetStaticMesh(Broke);
					Seen->SetMaterial(0, Look);
					Seen->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					Seen->SetCanEverAffectNavigation(false);
					const FBox Shape = Broke->GetBoundingBox();
					const FVector Fit = FVector(108.0) / Shape.GetSize();      // (in the box's own measure, where it is 100 wide)
					const FQuat Turn(FVector(FMath::RandRange(0, 1), FMath::RandRange(0, 1), 0.01).GetSafeNormal(), UE_DOUBLE_PI);
					Seen->SetRelativeTransform(FTransform(Turn, -Turn.RotateVector(Shape.GetCenter() * Fit), Fit));
					Seen->RegisterComponent();
					C->SetVisibility(false);
				}
				C->SetCollisionProfileName(TEXT("PhysicsActor"));
				C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);            // (it must not push you or hold you up)
				C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
				C->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
				C->SetCanEverAffectNavigation(false);
				C->SetSimulatePhysics(true);
				C->SetPhysicsLinearVelocity(Ahead * (Pace * 0.7 + FMath::FRandRange(150.0, 600.0)) + FMath::VRand() * 220.0
					+ FVector(0.0, 0.0, FMath::FRandRange(150.0, 480.0)));
				C->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * FMath::FRandRange(60.0, 320.0));
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------
// What the city looks like breaks with it
// ---------------------------------------------------------------------------------------------------------------

/** Notes once where every instance of the "Dress" actors is, in squares: a hole then only asks those near it. */
void AGrifinikHunter::FindDress()
{
	const double Began = FPlatformTime::Seconds();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(DressTag) || It->ActorHasTag(BreaksTag))
		{
			continue;
		}
		TArray<UInstancedStaticMeshComponent*> All;
		It->GetComponents(All);
		for (UInstancedStaticMeshComponent* Of : All)
		{
			if (!Of->GetStaticMesh())
			{
				continue;
			}
			const int32 Which = DressOf.Add({Of, Of->ComponentHasTag(ThrownTag)});
			const FBox Shape = Of->GetStaticMesh()->GetBoundingBox();
			Dress.Reserve(Dress.Num() + Of->GetInstanceCount());
			for (int32 i = 0; i < Of->GetInstanceCount(); ++i)
			{
				FTransform T;
				if (!Of->GetInstanceTransform(i, T, true) || T.GetScale3D().IsNearlyZero())
				{
					continue;
				}
				const FBox Bounds = Shape.TransformBy(T);
				const int32 Me = Dress.Add({Which, i, FBox3f(Bounds)});
				const FIntPoint A(FMath::FloorToInt32(Bounds.Min.X / DressSquare), FMath::FloorToInt32(Bounds.Min.Y / DressSquare));
				const FIntPoint B(FMath::FloorToInt32(Bounds.Max.X / DressSquare), FMath::FloorToInt32(Bounds.Max.Y / DressSquare));
				if ((B.X - A.X + 1) * (B.Y - A.Y + 1) > DressMostSquares)
				{
					DressBig.Add(Me);
					continue;
				}
				for (int32 x = A.X; x <= B.X; ++x)
				{
					for (int32 y = A.Y; y <= B.Y; ++y)
					{
						DressAt.FindOrAdd({x, y}).Add(Me);
					}
				}
			}
		}
	}
	if (Dress.Num() > 0)
	{
		UE_LOG(LogTemp, Display, TEXT("[Hunter] %d pieces of decoration in %d parts and %d squares (%d big ones), found in %.1f ms"), Dress.Num(), DressOf.Num(),
			DressAt.Num(), DressBig.Num(), (FPlatformTime::Seconds() - Began) * 1000.0);
	}
}

/** A box of the city has a hole now (in the box's own directions): the decoration there is gone too, or flies aside (then: true). */
bool AGrifinikHunter::Undress(const FTransform& Frame, const FVector& Half, const FBox& Hole, const FVector& Ahead, const FVector& Side)
{
	if (Dress.Num() == 0)
	{
		return false;
	}
	bool bAside = false;
	// what hangs in front of the wall counts too; what only touches the hole's edge, or lies on the ground, doesn't.
	// Wide: also what hangs on the box's ends or lies on top of it, but not what goes on over the next box (that one still stands)
	FBox Touch = Hole, Wide = Hole;
	const bool bWhole[2] = {Hole.GetSize().X > 2.0 * Half.X - 1.0, Hole.GetSize().Y > 2.0 * Half.Y - 1.0};
	const int32 Through = bWhole[0] && (!bWhole[1] || Half.X <= Half.Y) ? 0 : 1;
	for (int32 Axis = 0; Axis < 3; ++Axis)
	{
		const bool bThrough = Axis == Through && bWhole[Axis];
		const double Less = FMath::Min(DressEdge, 0.25 * Hole.GetSize()[Axis]);
		const bool bLow = Axis < 2 && Hole.Min[Axis] < -Half[Axis] + 1.0, bHigh = Hole.Max[Axis] > Half[Axis] - 1.0;
		Touch.Min[Axis] -= bThrough ? DressFace : Axis == 2 ? -FMath::Min(DressGround, 0.25 * Hole.GetSize().Z) : -Less;
		Touch.Max[Axis] += bThrough ? DressFace : -Less;
		Wide.Min[Axis] = bLow ? Hole.Min[Axis] - DressFace : Touch.Min[Axis];
		Wide.Max[Axis] = bHigh ? Hole.Max[Axis] + DressFace : Touch.Max[Axis];
	}

	const FBox World = Wide.TransformBy(Frame);
	const FBox3f Near(World);
	TArray<int32> Ask = DressBig;
	for (int32 x = FMath::FloorToInt32(World.Min.X / DressSquare); x <= FMath::FloorToInt32(World.Max.X / DressSquare); ++x)
	{
		for (int32 y = FMath::FloorToInt32(World.Min.Y / DressSquare); y <= FMath::FloorToInt32(World.Max.Y / DressSquare); ++y)
		{
			if (const TArray<int32>* Here = DressAt.Find({x, y}))
			{
				Ask.Append(*Here);
			}
		}
	}
	for (const int32 i : Ask)
	{
		FDress& D = Dress[i];
		UInstancedStaticMeshComponent* Of = D.bGone || !D.Bounds.Intersect(Near) ? nullptr : DressOf[D.Of].Key.Get();
		FTransform T;
		if (!Of || !Of->GetStaticMesh() || !Of->GetInstanceTransform(D.Index, T, true))
		{
			continue;
		}
		// really touched? (each one seen in the other one's directions)
		const FBox Shape = Of->GetStaticMesh()->GetBoundingBox();
		const FTransform Own(T.GetRotation(), T.GetLocation());
		const FBox Sized = Shape.TransformBy(FTransform(FQuat::Identity, FVector::ZeroVector, T.GetScale3D()));
		const FBox Seen = Sized.TransformBy(Own.GetRelativeTransform(Frame));
		const auto Touches = [&](const FBox& What)
		{
			return Seen.Intersect(What) && What.TransformBy(Frame.GetRelativeTransform(Own)).Intersect(Sized);
		};
		bool bGone = Touches(Touch);
		if (!bGone && Touches(Wide))
		{
			bGone = true;
			for (int32 Axis = 0; Axis < 3; ++Axis)
			{
				bGone = bGone && (Seen.Max[Axis] <= Wide.Max[Axis] || Wide.Max[Axis] <= Touch.Max[Axis] || Seen.Min[Axis] < Touch.Max[Axis])
					&& (Seen.Min[Axis] >= Wide.Min[Axis] || Wide.Min[Axis] >= Touch.Min[Axis] || Seen.Max[Axis] > Touch.Min[Axis]);
			}
		}
		if (!bGone)
		{
			continue;
		}
		D.bGone = true;
		if (DressOf[D.Of].Value)
		{
			ThrowAside(*Of, D.Index, T, Ahead, Side);
			bAside = true;
		}
		Of->UpdateInstanceTransform(D.Index, FTransform(T.GetRotation(), T.GetLocation(), FVector::ZeroVector), true, false, true);
		Of->MarkRenderInstancesDirty();
	}
	return bAside;
}

/** A car, a bus, a piece of fence: it flies out of the monster's way as a whole, turns over and stays where it comes down.
 *  It is only to look at: nobody can get stuck on it. */
void AGrifinikHunter::ThrowAside(const UInstancedStaticMeshComponent& Of, int32 Index, const FTransform& Place, const FVector& Ahead, const FVector& Side)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* Thing = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	if (!Thing)
	{
		return;
	}
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(Thing);      // (one instance: only so it keeps its numbers, its paint)
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Of.GetStaticMesh());
	for (int32 i = 0; i < Of.GetNumMaterials(); ++i)
	{
		C->SetMaterial(i, Of.GetMaterial(i));
	}
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(Of.CastShadow);
	C->bAffectDistanceFieldLighting = false;
	C->SetNumCustomDataFloats(Of.NumCustomDataFloats);
	Thing->SetRootComponent(C);
	C->RegisterComponent();
	Thing->SetActorTransform(Place);
	C->AddInstance(FTransform::Identity);
	if (const int32 Floats = Of.NumCustomDataFloats; Floats > 0 && Of.PerInstanceSMCustomData.IsValidIndex((Index + 1) * Floats - 1))
	{
		C->SetCustomData(0, MakeArrayView(&Of.PerInstanceSMCustomData[Index * Floats], Floats), true);
	}
	Thing->Tags.Add(ThrownTag);

	const FBox Shape = Of.GetStaticMesh()->GetBoundingBox();
	FThrown T;
	T.Thing = Thing;
	T.Half = Shape.GetExtent() * Place.GetScale3D().GetAbs();
	T.Middle = Shape.GetCenter() * Place.GetScale3D();
	T.Start = Place.GetRotation();
	T.From = Place.TransformPosition(Shape.GetCenter());

	// it comes down lengthwise beside the way: on its side, on its roof, sometimes on its wheels; thin things lie flat
	const bool bAlongX = T.Half.X >= T.Half.Y;
	const double Wide = bAlongX ? T.Half.Y : T.Half.X, Long = bAlongX ? T.Half.X : T.Half.Y;
	const bool bThin = Wide < 0.35 * T.Half.Z;
	const float Dice = FMath::FRand();
	const double Roll = bThin || Dice < 0.5f ? (FMath::RandBool() ? 90.0 : -90.0) : Dice < 0.75f ? 180.0 : 0.0;
	const FVector Lengthwise = T.Start.RotateVector(bAlongX ? FVector::XAxisVector : FVector::YAxisVector).GetSafeNormal2D();
	double Yaw = FMath::FindDeltaAngleDegrees(Lengthwise.Rotation().Yaw, Ahead.Rotation().Yaw);
	Yaw = (FMath::Abs(Yaw) > 90.0 ? Yaw - 180.0 * FMath::Sign(Yaw) : Yaw) + FMath::FRandRange(-22.0, 22.0);      // (the shorter way round)
	const double StartYaw = T.Start.Rotator().Yaw;
	T.End = FQuat(FVector::UpVector, FMath::DegreesToRadians(StartYaw + Yaw)) * FQuat(bAlongX ? FVector::XAxisVector : FVector::YAxisVector, FMath::DegreesToRadians(Roll));
	const double EndWide = FMath::Abs(Roll) == 90.0 ? T.Half.Z : Wide, EndHigh = FMath::Abs(Roll) == 90.0 ? Wide : T.Half.Z;

	// to the side it is on already, if there is room
	const FCollisionObjectQueryParams Walls(ECC_WorldStatic);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(HunterThrows), false, this);
	const double Off0 = (T.From - GetActorLocation()) | Side;
	const double Away = HuntHalfWide + EndWide + FMath::FRandRange(50.0, 170.0);
	double Best = 0.0, BestLack = 1.0e9;
	const double Own = FMath::Abs(Off0) > 20.0 ? FMath::Sign(Off0) : FMath::RandBool() ? 1.0 : -1.0;
	for (const double Sign : {Own, -Own})
	{
		const double Need = FMath::Max(Away - Sign * Off0, 0.0);      // from where it is now
		const FVector At = T.From + FVector(0.0, 0.0, FMath::Max(60.0, T.Half.Z * 0.5));
		FHitResult Hit;
		const bool bWall = GetWorld()->LineTraceSingleByObjectType(Hit, At, At + Side * Sign * (Need + EndWide + 10.0), Walls, Query);
		const double Space = bWall && !Hit.bStartPenetrating ? FMath::Max(Hit.Distance - EndWide - 10.0, 0.0) : Need;
		const double Lack = Need - FMath::Min(Space, Need);
		if (Lack < BestLack - 1.0)
		{
			BestLack = Lack;
			Best = Sign * FMath::Min(Space, Need);
		}
	}
	// ...and a bit further on, but never in a wall
	const double On = FMath::FRandRange(120.0, 330.0);
	const FQuat Lying(FVector::UpVector, FMath::DegreesToRadians(Lengthwise.Rotation().Yaw + Yaw));
	const FCollisionShape Lies = FCollisionShape::MakeBox(FVector(Long, EndWide, EndHigh) * 0.9);
	for (const double Part : {1.0, 0.4, 0.0, -0.6})
	{
		T.To = T.From + Side * Best + Ahead * On * Part;
		T.Ground = GetActorLocation().Z;
		FHitResult Floor;
		const FVector Over(T.To.X, T.To.Y, GetActorLocation().Z + 120.0);
		if (GetWorld()->LineTraceSingleByObjectType(Floor, Over, Over - FVector(0.0, 0.0, 900.0), Walls, Query) && !Floor.bStartPenetrating)
		{
			T.Ground = Floor.ImpactPoint.Z;
		}
		T.To.Z = T.Ground + EndHigh;
		if (!GetWorld()->OverlapAnyTestByObjectType(T.To + FVector(0.0, 0.0, 0.1 * EndHigh + 5.0), Lying, Walls, Lies, Query))
		{
			break;
		}
	}
	T.Slide = (T.To - T.From).GetSafeNormal2D() * FMath::Min(45.0, 0.15 * FVector::Dist2D(T.To, T.From));
	T.To -= T.Slide;
	const bool bHeavy = Long > 330.0;
	T.Axis = Ahead;
	T.Spin = bHeavy || (bThin && FMath::RandBool()) ? 0.0 : (Best >= 0.0 ? 1.0 : -1.0) * UE_DOUBLE_TWO_PI;
	T.High = bUnderRoof ? 20.0 : bHeavy ? FMath::FRandRange(70.0, 120.0) : FMath::FRandRange(130.0, 230.0);
	T.Long = bHeavy ? FMath::FRandRange(0.95, 1.15) : FMath::FRandRange(0.8, 1.05);

	while (Thrown.Num() >= ThrownMost)                             // (the oldest one is almost down)
	{
		Thrown[0].Time = 1000.0;
		FlyOn(0.0f);
	}
	Thrown.Add(MoveTemp(T));
}

void AGrifinikHunter::FlyOn(float Dt)
{
	for (int32 i = Thrown.Num() - 1; i >= 0; --i)
	{
		FThrown& T = Thrown[i];
		AActor* Thing = T.Thing.Get();
		if (!Thing)
		{
			Thrown.RemoveAt(i);
			continue;
		}
		T.Time += Dt;
		const double A = FMath::Min(T.Time / T.Long, 1.0);
		const double B = FMath::Clamp((T.Time - T.Long) / ThrownSlide, 0.0, 1.0);
		const FQuat Q = FQuat(T.Axis, T.Spin * (A - 1.0)) * FQuat::Slerp(T.Start, T.End, A);
		FVector P = FMath::Lerp(T.From, T.To, A) + T.Slide * (1.0 - FMath::Square(1.0 - B));
		P.Z += 4.0 * T.High * A * (1.0 - A) + 4.0 * 0.06 * T.High * B * (1.0 - B);      // (and it jumps once more, a little)
		const double Under = FMath::Abs(Q.GetAxisX().Z) * T.Half.X + FMath::Abs(Q.GetAxisY().Z) * T.Half.Y + FMath::Abs(Q.GetAxisZ().Z) * T.Half.Z;
		P.Z = FMath::Max(P.Z, T.Ground + Under);                       // (turning over, no corner goes into the ground)
		Thing->SetActorLocationAndRotation(P - Q.RotateVector(T.Middle), Q);
		if (A >= 1.0 && !T.bLanded)
		{
			T.bLanded = true;
			if (StepSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, StepSound, T.To, FRotator::ZeroRotator, 1.0f, FMath::FRandRange(0.5f, 0.65f), 0.0f, Around);
			}
		}
		if (B >= 1.0)
		{
			Thrown.RemoveAt(i);
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------
// Caught, and again
// ---------------------------------------------------------------------------------------------------------------

/** From here you start again, if it catches you further on. */
void AGrifinikHunter::Remember(const ACharacter& You, bool bEvenNow)
{
	const double Gap = FlatGap(GetActorLocation(), You.GetActorLocation());
	if (!bHunted || bOver || You.IsCrouched() || !You.GetCharacterMovement()->IsMovingOnGround() || (!bEvenNow && Gap < 600.0))
	{
		return;
	}
	// (not in a house: on the stairs you could never get past it again)
	const FVector Head = You.GetActorLocation() + FVector(0.0, 0.0, 60.0);
	if (SavedWay.Points.Num() > 0 && GetWorld()->LineTraceTestByObjectType(Head, Head + FVector(0.0, 0.0, 4000.0), FCollisionObjectQueryParams(ECC_WorldStatic),
		FCollisionQueryParams(SCENE_QUERY_STAT(HunterSky), false, this)))
	{
		return;
	}
	SavedWay = Trail;
	SavedWay.Add(Feet(You));
	SavedWay.KeepLast(12000.0);
	const FVector V = You.GetVelocity();
	SavedYaw = V.Size2D() > 100.0 ? V.Rotation().Yaw : You.GetControlRotation().Yaw;
	SavedAt = YourWay;
}

void AGrifinikHunter::Catch(ACharacter& You)
{
	++Catches;
	Go(EGrifinikHunt::Caught);
	Shake(TEXT("BP_ExplosionShake"), 1.0f);
	UGameplayStatics::PlaySound2D(this, StepSound, 1.0f, 0.5f);
	if (APlayerController* Controller = Cast<APlayerController>(You.GetController()))
	{
		Controller->SetIgnoreMoveInput(true);
		if (Controller->PlayerCameraManager)
		{
			Controller->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, 0.22f, FLinearColor::Black, true, true);
		}
	}
}

void AGrifinikHunter::CatchOn(ACharacter& You)
{
	if (Since < 1.6)
	{
		return;
	}
	You.UnCrouch();
	You.GetCharacterMovement()->StopMovementImmediately();
	Way = SavedWay;
	Trail = SavedWay;
	const FVector Start = Way.Points.Num() > 0 ? Way.Points.Last() : Feet(You);
	You.SetActorLocation(Start + FVector(0.0, 0.0, You.GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0), false, nullptr,
		ETeleportType::TeleportPhysics);
	LastFeet = Feet(You);
	YourSpeed = Lazy = 0.0;
	YourVelocity = FVector::ZeroVector;
	bFresh = true;
	Mercy = MercyFull;
	YourWay = SavedAt;
	S = FMath::Max(0.0, Way.Length() - AgainBehind);
	while (S > 0.0 && Way.Length() - S < HuntLoses - 1000.0 && FlatGap(Way.Smooth(S), Start) < AgainAway)      // (your way was winding: further back)
	{
		S = FMath::Max(0.0, S - 100.0);
	}
	bAgain = true;
	Off = FVector::ZeroVector;
	const FVector P = Way.Smooth(S);
	SetActorLocationAndRotation(P, FRotator(0.0, (Way.At(S + 300.0) - P).Rotation().Yaw, 0.0));
	Pace = 0.0;
	bToldRoom = bHeard = false;
	Room = INDEX_NONE;
	if (APlayerController* Controller = Cast<APlayerController>(You.GetController()))
	{
		Controller->SetIgnoreMoveInput(false);
		Controller->SetControlRotation(FRotator(0.0, SavedYaw, 0.0));
		if (Controller->PlayerCameraManager)
		{
			Controller->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, 0.8f, FLinearColor::Black, true, false);
		}
	}
	Say(TEXT("ShowSubtitle"), TEXT("It got you. Run, and follow the red flares."), 3.5);
	Hear(RoarSound, 1.0f, 0.75f);
	Go(EGrifinikHunt::Roars);
}
