#include "GrifinikRescue.h"

#include "Animation/AnimSequence.h"
#include "Blueprint/UserWidget.h"
#include "Camera/CameraShakeBase.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FXSystemComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GrifinikHunter.h"
#include "GrifinikSceneView.h"
#include "GrifinikSoul.h"
#include "GrifinikStoryAnim.h"
#include "GrifinikStreetFight.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/StructOnScope.h"
#include "UObject/UObjectIterator.h"
#include "UObject/UnrealType.h"

namespace
{
	// the clock (s)
	constexpr double ResWatch = 4.6;                           // so long you can watch the fight in the street (GrifinikStreetFight.cpp)
	constexpr double ResThud1 = 3.8 + ResWatch, ResThud2 = 5.2 + ResWatch, ResBreak = 6.5 + ResWatch;
	constexpr double ResLanded = ResBreak + 24.0 / 30.0;       // (frame 24 of Land: its feet on the floor)
	constexpr double ResDrop = ResBreak + 2.3;                 // it has seen you: down onto all fours...
	constexpr double ResRun = ResDrop + 0.5;                   // ...and it comes
	constexpr double ResShove = ResRun + 0.28;                 // Bronn throws you into the room: his hand is on your chest 0.17 s later...
	constexpr double ResFall = ResShove + 0.42;                // ...and stays there until his arm is straight (you have to see it)
	constexpr double ResSlain = ResRun + 1.45;                 // it stands at the door (frame 0 of Slain)
	// the three cuts (frames 100, 124 and 148 of Slain), and the frame where the pieces take over
	constexpr double ResCut1 = ResSlain + 100.0 / 30.0, ResCut2 = ResSlain + 124.0 / 30.0, ResCut3 = ResSlain + 148.0 / 30.0;
	constexpr double ResPieces = ResSlain + 99.0 / 30.0, ResApart = ResSlain + 150.0 / 30.0;
	constexpr double ResSword = ResSlain + 84.0 / 30.0;        // the soldier's own animation begins
	constexpr double ResGone = ResSword + 6.9, ResGoneTime = 2.6;    // he dissolves
	constexpr double ResBack = ResGone + 2.6;                  // Bronn comes over to you
	constexpr double ResUp = ResBack + 6.6;                    // you get up

	// the places (cm, in the scene: x into the room, y south, z up)
	const FVector ResHole(-150.0, -600.0, 0.0);                // where it comes down
	constexpr double ResAttic = 380.0, ResCeiling = 350.0;
	constexpr double ResDoorY = 40.0;                          // it stops here, beside the middle of the door (x like the hole)
	const FVector ResWindowYou(-165.0, -190.0, 0.0), ResWindowBronn(-245.0, -272.0, 0.0);     // (he must not stand before the hole)
	const FVector ResStepBack(-118.0, -35.0, 0.0);             // you back away from it
	const FVector ResInDoor(-64.0, 4.0, 0.0);
	const FVector ResThrown(264.0, 6.0, 0.0);                  // how far you fly into the room
	constexpr double ResSoldierX = -120.0, ResSoldierY = 235.0, ResSoldierWalks = 115.0;
	const FVector ResBronnDoor(45.0, -215.0, 0.0);               // in the room, north of the door: nothing of the monster reaches him there
	const FVector ResBronnAfter(75.0, -130.0, 0.0);              // beside you, and the way out stays free

	constexpr double ResPace = 680.0, ResPaceUp = 1400.0, ResBrakes = 2600.0, ResRunMade = 700.0;
	constexpr double ResHeat = 8.0, ResCools = 0.9;            // how brightly a cut glows, and how fast it gets dark (s)
	constexpr int32 ResClouds = 80;
	constexpr double ResKnightLight = 3000.0, ResHoleLight = 12500.0, ResFaceLight = 300.0, ResPushLight = 900.0;     // lumens
	const FVector ResFaceLightAt(205.0, -75.0, 190.0);         // between you on the floor and him, a little above his eyes

	FVector2D WayOf(const FVector& A, const FVector& B)
	{
		return FVector2D(B.X - A.X, B.Y - A.Y);
	}
}

AGrifinikRescue::AGrifinikRescue()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> PlaneMesh(TEXT("/Engine/BasicShapes/Plane.Plane"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> BallMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	Monster = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Monster"));
	Pieces = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Pieces"));
	Bronn = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Bronn"));
	for (USkeletalMeshComponent* Body : {Monster.Get(), Pieces.Get(), Bronn.Get()})
	{
		Body->SetupAttachment(RootComponent);
		Body->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));      // (the meshes look along their +Y)
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Body->SetBoundsScale(Body == Bronn ? 1.3f : 2.5f);
		Body->SetCanEverAffectNavigation(false);
	}
	Monster->SetVisibility(false);
	Pieces->SetVisibility(false);
	Bronn->SetRelativeLocationAndRotation(ResWindowBronn, FRotator(0.0, 90.0, 0.0));

	Rifle = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rifle"));
	Rifle->SetupAttachment(Bronn, TEXT("hand_r"));

	BronnSolid = CreateDefaultSubobject<UCapsuleComponent>(TEXT("BronnSolid"));
	BronnSolid->SetupAttachment(RootComponent);
	BronnSolid->InitCapsuleSize(30.0f, 92.0f);
	BronnSolid->SetRelativeLocation(ResWindowBronn + FVector(0.0, 0.0, 93.0));
	BronnSolid->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BronnSolid->SetCollisionObjectType(ECC_WorldDynamic);
	BronnSolid->SetCollisionResponseToAllChannels(ECR_Ignore);
	BronnSolid->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);

	Ceiling = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ceiling"));
	Ceiling->SetupAttachment(RootComponent);
	Ceiling->SetStaticMesh(CubeMesh.Object);
	Ceiling->SetCollisionProfileName(TEXT("BlockAll"));

	Dust = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Dust"));
	Dust->SetupAttachment(RootComponent);
	Dust->SetStaticMesh(BallMesh.Object);
	Dust->NumCustomDataFloats = 1;                                 // how thick this cloud is (0 to 1)
	Dust->SetCastShadow(false);
	Dust->SetBoundsScale(3.0f);
	for (UStaticMeshComponent* Part : {Rifle.Get(), static_cast<UStaticMeshComponent*>(Dust.Get())})
	{
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
	}

	Muzzle = CreateDefaultSubobject<UPointLightComponent>(TEXT("Muzzle"));
	Muzzle->SetupAttachment(Bronn);
	Muzzle->SetRelativeLocation(FVector(-15.0, 105.0, 148.0));     // (in front of the barrel)
	Muzzle->SetIntensityUnits(ELightUnits::Lumens);
	Muzzle->SetIntensity(6000.0f);
	Muzzle->SetAttenuationRadius(900.0f);
	Muzzle->SetLightColor(FLinearColor(1.0f, 0.72f, 0.38f));
	Muzzle->SetCastShadows(false);
	Muzzle->SetVisibility(false);

	Flash = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Rifle);
	Flash->SetRelativeLocation(FVector(60.0, 0.0, -1.3));          // (the end of the barrel)
	Flash->SetStaticMesh(PlaneMesh.Object);
	Flash->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flash->SetCanEverAffectNavigation(false);
	Flash->SetCastShadow(false);
	Flash->SetVisibility(false);

	HoleLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("HoleLight"));
	HoleLight->SetupAttachment(RootComponent);
	HoleLight->SetRelativeLocation(FVector(ResHole.X, ResHole.Y + 60.0, 540.0));      // (above the ceiling)
	HoleLight->SetIntensityUnits(ELightUnits::Lumens);
	HoleLight->SetIntensity(ResHoleLight);
	HoleLight->SetAttenuationRadius(1100.0f);
	HoleLight->SetSpecularScale(0.3f);
	HoleLight->SetLightColor(FLinearColor(0.72f, 0.85f, 1.0f));
	HoleLight->SetCastShadows(true);
	HoleLight->SetVisibility(false);

	FaceLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FaceLight"));
	FaceLight->SetupAttachment(RootComponent);
	FaceLight->SetRelativeLocation(ResFaceLightAt);
	FaceLight->SetIntensityUnits(ELightUnits::Lumens);
	FaceLight->SetIntensity(0.0f);
	FaceLight->SetAttenuationRadius(420.0f);
	FaceLight->SetSourceRadius(40.0f);                              // (soft: nobody should see that there is a lamp)
	FaceLight->SetSpecularScale(0.1f);
	FaceLight->SetLightColor(FLinearColor(1.0f, 0.93f, 0.84f));
	FaceLight->SetCastShadows(false);

	for (USceneComponent* Part : TArray<USceneComponent*>{Monster, Pieces, Bronn, Rifle, BronnSolid, Ceiling, Dust, Muzzle, Flash, HoleLight, FaceLight})
	{
		Part->SetMobility(EComponentMobility::Movable);
	}
}

void AGrifinikRescue::BeginPlay()
{
	Super::BeginPlay();
	Around = NewObject<USoundAttenuation>(this);
	Around->Attenuation.bAttenuate = true;
	Around->Attenuation.bSpatialize = true;
	Around->Attenuation.AttenuationShapeExtents = FVector(600.0, 0.0, 0.0);
	Around->Attenuation.FalloffDistance = 4000.0f;

	// (first the clock, then the bodies: so all of them show the same moment)
	for (USkeletalMeshComponent* Body : {Monster.Get(), Pieces.Get(), Bronn.Get()})
	{
		Body->AddTickPrerequisiteActor(this);
	}
	BronnAt = BronnGoal = ResWindowBronn;
	UGrifinikStoryLibrary::PlaySmooth(Bronn, BronnIdle, true, 0.0f);
	for (const TCHAR* Slot : {TEXT("Cut_Tips"), TEXT("Cut_Hand")})
	{
		Show(Monster, Slot, false);
	}
	for (const TCHAR* Slot : {TEXT("Tips"), TEXT("Hand"), TEXT("M_TentacleMonster"), TEXT("Cut"), TEXT("Line")})
	{
		Show(Pieces, Slot, false);
	}
	Clouds.Init({FVector::ZeroVector, FVector::ZeroVector, 0.0, 0.0, 0.0}, ResClouds);
	TArray<FTransform> None;
	None.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector(0.001)), ResClouds);
	Dust->ClearInstances();
	Dust->AddInstances(None, false, false);
	MakeKnight();
	UE_LOG(LogTemp, Display, TEXT("[Rescue] Bronn waits at the window; the soldier is %s"), Knight && KnightBody->GetSkeletalMeshAsset() ? TEXT("ready") : TEXT("MISSING"));
}

/** Grifinik's soldier, out of sight until he comes. */
void AGrifinikRescue::MakeKnight()
{
	FActorSpawnParameters How;
	How.Owner = this;
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Knight = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform(Here(ResSoldierX, ResSoldierY)), How);
	Away = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, How);
	if (!Knight || !Away)
	{
		return;
	}
	USceneComponent* Far = NewObject<USceneComponent>(Away, TEXT("Base"));
	Away->SetRootComponent(Far);
	Far->RegisterComponent();
	Away->SetActorLocation(Here(-1900.0, -300.0, 700.0));          // (out of the window, towards the square)

	USceneComponent* Base = NewObject<USceneComponent>(Knight, TEXT("Base"));
	Base->SetMobility(EComponentMobility::Movable);
	Knight->SetRootComponent(Base);
	Base->RegisterComponent();
	Knight->SetActorLocationAndRotation(Here(ResSoldierX, ResSoldierY), FRotator(0.0, -90.0, 0.0));

	KnightBody = NewObject<USkeletalMeshComponent>(Knight, TEXT("Body"));
	KnightBody->SetupAttachment(Base);
	KnightBody->SetRelativeTransform(FTransform(FRotator(0.0, -90.0, 0.0), FVector::ZeroVector, FVector(SoldierScale)));
	KnightBody->SetSkeletalMeshAsset(SoldierMesh);
	KnightBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	KnightBody->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	KnightBody->SetBoundsScale(1.6f);
	KnightBody->RegisterComponent();
	KnightBody->AddTickPrerequisiteActor(this);

	UStaticMeshComponent* Sword = NewObject<UStaticMeshComponent>(Knight, TEXT("Sword"));
	Sword->SetupAttachment(KnightBody, TEXT("hand_r"));
	Sword->SetStaticMesh(SwordMesh);
	Sword->SetRelativeTransform(SwordPlace);
	Sword->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sword->RegisterComponent();

	KnightLight = NewObject<UPointLightComponent>(Knight, TEXT("Glow"));
	KnightLight->SetupAttachment(Base);
	KnightLight->SetRelativeLocation(FVector(70.0, 0.0, 130.0));
	KnightLight->SetIntensityUnits(ELightUnits::Lumens);
	KnightLight->SetIntensity(0.0f);
	KnightLight->SetAttenuationRadius(1000.0f);
	KnightLight->SetLightColor(FLinearColor(1.0f, 0.34f, 0.07f));
	KnightLight->SetCastShadows(true);
	KnightLight->SetSpecularScale(0.06f);                         // (on his black plates it would shine like copper)
	KnightLight->RegisterComponent();
	UGrifinikStoryLibrary::PlaySmooth(KnightBody, SoldierWalk, true, 0.0f);
	Knight->SetActorHiddenInGame(true);
	if (Aura)
	{
		Aura->SetActorHiddenInGame(true);
	}
}

// ---------------------------------------------------------------------------------------------------------------
// Before the scene, its beginning and its end
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikRescue::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!You)
	{
		return;
	}
	if (bOver)
	{
		MoveDust(DeltaSeconds);
		return;
	}
	if (Clock < 0.0)
	{
		if (!bKnown && FParse::Param(FCommandLine::Get(), TEXT("NearSchool")))      // (play_city.ps1 -School: start in front of it)
		{
			You->SetActorLocation(Here(-3318.0, -600.0, 5.0 - GetActorLocation().Z + You->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),
				false, nullptr, ETeleportType::TeleportPhysics);
			if (You->GetController())
			{
				You->GetController()->SetControlRotation(FRotator::ZeroRotator);
			}
			UE_LOG(LogTemp, Display, TEXT("[Rescue] you start in front of the school, at %s"), *You->GetActorLocation().ToCompactString());
		}
		bKnown = true;
		Call(*You);
		const FVector P = You->GetActorLocation() - FVector(0.0, 0.0, You->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) - GetActorLocation();
		// in the corridor beside Bronn, and not under the place where it comes down
		if (P.X > -300.0 && P.X < 10.0 && FMath::Abs(P.Z) < 90.0 && P.Y > ResHole.Y + 165.0 && P.Y < ResWindowBronn.Y + 210.0)
		{
			Begin(*You);
		}
		return;
	}
	// after a stutter the scene catches up in small steps. Time thrown away here would push it apart from your view and your
	// body, which go by the real time (you would look at the ceiling while the monster stands in the door)
	for (float Left = DeltaSeconds; Left > 0.0f && !bOver; Left -= 0.1f)
	{
		const float Dt = FMath::Min(Left, 0.1f);
		Before = Clock;
		Clock += Dt;
		MoveMonster(Dt);
		MoveSoldier();
		MoveBronn(Dt);
		MoveHeat();
		MoveDust(Dt);
		MoveYou(*You);
	}
}

/** You come into the school: he calls you up. */
void AGrifinikRescue::Call(const ACharacter& You)
{
	const FVector In = (You.GetActorLocation() - SchoolMiddle).GetAbs();
	if (SchoolHalf.X <= 0.0 || In.X > SchoolHalf.X || In.Y > SchoolHalf.Y || In.Z > SchoolHalf.Z)
	{
		return;
	}
	const double Was = Called;
	Called = FMath::Max(Called, 0.0) + GetWorld()->GetDeltaSeconds();
	if (Was < 0.0)
	{
		// (their pictures must be there when they come: without them the soldier looks like copper for a moment)
		for (USkeletalMeshComponent* Body : {Monster.Get(), Pieces.Get(), KnightBody.Get()})
		{
			if (Body)
			{
				Body->PrestreamTextures(600.0f, true);
			}
		}
	}
	if (Was < 2.6 && Called >= 2.6)
	{
		Hud(TEXT("SetObjective"), TEXT("Go up to Bronn. He is on the second floor, at the window"));
		if (You.GetActorLocation().Z < GetActorLocation().Z - 60.0)
		{
			Hud(TEXT("ShowSubtitle"), TEXT("Bronn: In here! Up the stairs, second floor!"), 5.0);
		}
		UE_LOG(LogTemp, Display, TEXT("[Rescue] he calls you"));
	}
}

void AGrifinikRescue::Begin(ACharacter& You)
{
	Clock = 0.0;
	for (TActorIterator<AGrifinikHunter> It(GetWorld()); It; ++It)
	{
		It->Destroy();                                             // (it is on the roof now)
	}
	You.GetCharacterMovement()->StopMovementImmediately();
	Ask(&You, TEXT("Freeze"), FString(), 0.0, true);
	Hud(TEXT("SetObjective"), FString());
	Hud(TEXT("SetLetterbox"), FString(), 0.0, true);
	ShowBreath(false);
	if (UGrifinikSceneView* View = UGrifinikSceneView::Of(&You))
	{
		View->StandAt(GetActorLocation() + ResWindowYou, 180.0f, 0.9f);
	}
	UGrifinikStoryLibrary::LookAtActor(Bronn, &You);
	for (TActorIterator<AGrifinikStreetFight> It(GetWorld()); It; ++It)
	{
		It->Watch();
	}
	Hear(TEXT("Fight"), FVector(-2500.0, 200.0, 0.0), 1.0f);
	Hud(TEXT("ShowSubtitle"), TEXT("Bronn: You made it. Listen... Kade and the others are out there. They're surrounded."), 3.6);
	UE_LOG(LogTemp, Display, TEXT("[Rescue] begins"));
}

void AGrifinikRescue::End(ACharacter& You)
{
	bOver = true;
	for (TActorIterator<AGrifinikStreetFight> It(GetWorld()); It; ++It)
	{
		It->Over();
	}
	Ask(&You, TEXT("Freeze"), FString(), 0.0, false);
	Hud(TEXT("SetLetterbox"), FString(), 0.0, false);
	ShowBreath(true);
	Hud(TEXT("SetObjective"), TEXT("The avenue is closed: go down and through the hospital"));
	UE_LOG(LogTemp, Display, TEXT("[Rescue] over after %.1f s"), Clock);
}

// ---------------------------------------------------------------------------------------------------------------
// You
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikRescue::MoveYou(ACharacter& You)
{
	UGrifinikSceneView* View = UGrifinikSceneView::Of(&You);
	if (!View)
	{
		return;
	}
	const FVector O = GetActorLocation();
	if (At(1.6))
	{
		Hear(TEXT("Fight"), FVector(-2500.0, 600.0, 0.0), 0.9f, 0.94f);
	}
	// the view: to the ceiling, to the monster, through the door, after the fight, to the soldier, to Bronn
	if (At(0.95)) { View->Steer(7.0f, -6.5f, 0.9f); }                  // (down into the street)
	if (At(1.1)) { View->LookCloser(0.6f, 1.3f); }
	if (At(ResWatch + 1.5)) { View->LookCloser(1.0f, 0.7f); }
	if (At(4.1)) { Hud(TEXT("ShowSubtitle"), TEXT("Bronn: Ash is on a roof somewhere. That's five she got already. It's not enough."), 3.6); }
	if (At(6.0)) { Hear(TEXT("Fight"), FVector(-2500.0, 200.0, 0.0), 0.9f, 1.03f); }
	if (At(ResWatch + 1.9)) { View->Steer(34.0f, -1.0f, 0.9f); }       // (Bronn and the window)
	if (At(ResThud1 + 0.25)) { View->Steer(84.0f, 16.0f, 0.8f); }
	if (At(ResBreak - 0.2)) { View->Steer(96.0f, 24.0f, 0.3f); }
	if (At(ResBreak + 0.12)) { View->StandAt(O + ResStepBack, -90.0f, 0.95f); }
	if (At(ResLanded + 0.45)) { View->Steer(0.0f, 11.0f, 0.7f); }
	if (At(ResDrop + 0.1)) { View->Steer(0.0f, 3.0f, 0.5f); }
	if (At(ResShove - 0.1)) { View->StandAt(O + ResInDoor, 180.0f, 0.24f); View->Steer(0.0f, -28.0f, 0.24f); }      // (to him, and a bit down: his arm)
	if (FallStart < 0.0 && Clock >= ResFall && View->GetStage() == EGrifinikScene::Stand)
	{
		FallStart = Clock;
		FallFrom = You.GetActorLocation();
		View->Fall();
		Shake(TEXT("BP_FlinchShake"), 1.0f);
		Hear(TEXT("Thud"), ResInDoor + FVector(150.0, 0.0, 40.0), 0.8f, 1.2f);
		Hud(TEXT("ShowSubtitle"), TEXT("Bronn: Get in there! Stay down!"), 2.6);
	}
	if (FallStart >= 0.0 && Before < FallStart + 0.6)
	{
		const double T = FMath::Clamp((Clock - FallStart) / 0.55, 0.0, 1.0);
		You.SetActorLocation(FallFrom + ResThrown * (1.0 - FMath::Square(1.0 - T)));
	}
	if (At(ResFall + 0.08)) { View->Steer(0.0f, 3.0f, 0.3f); }
	if (At(ResFall + 0.95)) { View->Steer(0.0f, 50.0f, 0.75f); }   // (up from your own legs: it is there)
	if (At(ResFall + 2.7)) { View->Steer(2.0f, 18.0f, 1.2f); }
	if (At(ResSlain + 2.65)) { View->Steer(4.0f, 28.0f, 0.5f); }   // (it rears up)
	if (At(ResCut1 + 0.3)) { View->Steer(7.0f, 21.0f, 0.6f); }
	if (At(ResCut3 - 0.1)) { View->Steer(9.0f, 22.0f, 0.6f); }
	if (At(ResApart + 0.8)) { View->Steer(8.0f, 5.0f, 1.1f); }
	if (At(ResSword + 4.0)) { View->Steer(-5.0f, 15.0f, 1.1f); }
	if (At(ResBack + 0.3)) { View->Steer(39.0f, 26.0f, 1.1f); }

	if (At(ResSlain + 0.3)) { Hear(TEXT("Breath"), FVector(215.0, 0.0, 80.0), 0.7f); }
	for (int32 i = 0; i < 5; ++i)
	{
		if (At(ResSlain + 0.2 + i * 0.75)) { Hear(TEXT("Heart"), FVector(215.0, 0.0, 80.0), 0.8f); }
	}
	if (At(ResUp)) { View->GetUp(); }
	if (Clock > ResUp + 0.5 && View->GetStage() == EGrifinikScene::None)
	{
		End(You);
	}
}

// ---------------------------------------------------------------------------------------------------------------
// The monster
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikRescue::MoveMonster(float Dt)
{
	for (const double Time : {ResThud1, ResThud2})
	{
		if (At(Time))
		{
			const bool bSecond = Time > ResThud1;
			Hear(TEXT("Thud"), ResHole + FVector(0.0, 0.0, 400.0), bSecond ? 1.3f : 0.9f, bSecond ? 0.62f : 0.72f);
			Shake(TEXT("BP_FlinchShake"), bSecond ? 0.9f : 0.5f);
			Puffs(ResHole + FVector(0.0, 0.0, ResCeiling - 12.0), FVector(110.0, 120.0, 0.0), bSecond ? 7 : 4, 55.0, -60.0);
			Chunks(ResHole + FVector(0.0, 0.0, ResCeiling - 8.0), FVector(200.0, 220.0, 10.0), FIntVector(2, bSecond ? 3 : 2, 1), 30.0);
		}
	}
	if (At(ResBreak))
	{
		Break();
		MonsterAt = ResHole;
		MonsterYaw = 90.0;                                         // (south, towards you)
		UGrifinikStoryLibrary::PlaySmooth(Monster, Land, false, 0.0f);
		Monster->SetVisibility(true);
	}
	if (Clock < ResBreak)
	{
		return;
	}
	if (Clock < ResSlain)
	{
		const double Falls = FMath::Clamp((Clock - ResBreak) / (ResLanded - ResBreak), 0.0, 1.0);
		MonsterAt.Z = ResAttic * (1.0 - Falls * Falls);
	}
	if (At(ResLanded))
	{
		Hear(TEXT("Thud"), ResHole, 1.6f, 0.55f);
		Shake(TEXT("BP_ExplosionShake"), 0.8f);
		Puffs(ResHole + FVector(0.0, 0.0, 15.0), FVector(130.0, 150.0, 5.0), 22, 80.0, 40.0);
	}
	if (At(ResLanded + 0.5))
	{
		Hear(TEXT("Roar"), ResHole + FVector(0.0, 0.0, 200.0), 1.3f, 0.85f);
		Shake(TEXT("BP_FearShake"), 1.2f);
		Hud(TEXT("ShowSubtitle"), TEXT("Bronn: It's inside! Get back! GET BACK!"), 2.4);
	}
	if (At(ResDrop)) { UGrifinikStoryLibrary::PlaySmooth(Monster, Drop, false, 0.22f); }
	if (At(ResRun)) { UGrifinikStoryLibrary::PlaySmooth(Monster, RunInside, true, 0.12f); }
	if (Clock >= ResRun && Clock < ResSlain)
	{
		const double Left = FMath::Max(ResDoorY - MonsterAt.Y, 0.0);
		MonsterPace = FMath::Min3(ResPace, MonsterPace + ResPaceUp * Dt, FMath::Sqrt(2.0 * ResBrakes * Left));
		MonsterAt.Y = FMath::Min(MonsterAt.Y + MonsterPace * Dt, ResDoorY);
		MonsterYaw = 90.0 * FMath::SmoothStep(0.0, 1.0, (Left - 10.0) / 260.0);      // (at the door it turns to you)
		UGrifinikStoryLibrary::SetSmoothRate(Monster, FMath::Clamp(MonsterPace / ResRunMade, 0.35, 1.0));
		if (FMath::FloorToInt(Clock / 0.3) != FMath::FloorToInt(Before / 0.3) && Left > 30.0)
		{
			Hear(TEXT("Thud"), MonsterAt, 0.8f, 0.8f);
			Shake(TEXT("BP_FlinchShake"), 0.4f);
		}
	}
	if (At(ResSlain))
	{
		MonsterAt = FVector(ResHole.X, ResDoorY, 0.0);
		MonsterYaw = 0.0;
		UGrifinikStoryLibrary::PlaySmooth(Monster, Slain, false, 0.28f);
		UE_LOG(LogTemp, Display, TEXT("[Rescue] it is at the door"));
	}
	if (At(ResSlain + 0.5)) { Hear(TEXT("Sniff"), FVector(-60.0, 20.0, 200.0), 1.0f, 0.7f); }
	if (At(ResSlain + 2.85)) { Hear(TEXT("Roar"), FVector(-90.0, 20.0, 220.0), 1.2f, 1.05f); }
	Monster->SetRelativeLocationAndRotation(MonsterAt, FRotator(0.0, MonsterYaw - 90.0, 0.0));
	Pieces->SetRelativeLocationAndRotation(MonsterAt, FRotator(0.0, MonsterYaw - 90.0, 0.0));

	// ---- the cuts
	if (At(ResPieces))
	{
		UGrifinikStoryLibrary::PlaySmooth(Pieces, Apart, false, 0.0f);
		Pieces->SetVisibility(true);                               // (so far all its parts are hidden)
	}
	// (the pieces must lie on it exactly: with a clock of their own the cut faces stick out of it when it moves fast)
	if (Clock < ResDrop) { Keep(Monster, ResBreak); }
	else if (Clock >= ResSlain) { Keep(Monster, ResSlain); }
	if (Clock >= ResPieces) { Keep(Pieces, ResPieces); }
	for (const double Cut : {ResCut1, ResCut2, ResCut3})
	{
		if (!At(Cut))
		{
			continue;
		}
		Hear(TEXT("Slash"), FVector(-110.0, 20.0, 150.0), 1.2f, Cut == ResCut3 ? 0.82f : Cut == ResCut2 ? 1.08f : 1.0f);
		Shake(TEXT("BP_FlinchShake"), Cut == ResCut3 ? 0.9f : 0.6f);
		UE_LOG(LogTemp, Display, TEXT("[Rescue] cut at %.2f s"), Clock);
	}
	if (At(ResCut1))
	{
		Show(Monster, TEXT("Tips"), false);
		Show(Monster, TEXT("Cut_Tips"), true);
		Show(Pieces, TEXT("Tips"), true);
		Show(Pieces, TEXT("Cut"), true);
		Glow(Monster, TEXT("Cut_Tips"), Clock);
		Glow(Pieces, TEXT("Cut"), Clock);
		Hear(TEXT("Roar"), FVector(-110.0, 0.0, 220.0), 0.9f, 1.35f);
	}
	if (At(ResCut2))
	{
		Show(Monster, TEXT("Hand"), false);
		Show(Monster, TEXT("Cut_Hand"), true);
		Show(Pieces, TEXT("Hand"), true);
		Glow(Monster, TEXT("Cut_Hand"), Clock);
		Glow(Pieces, TEXT("Cut"), Clock);
	}
	if (At(ResApart))
	{
		// from now on the whole monster is pieces: they still stand as it stood, and the last cut's lines glow on them
		Show(Pieces, TEXT("M_TentacleMonster"), true);
		Show(Pieces, TEXT("Line"), true);
		Glow(Pieces, TEXT("Line"), Clock + 0.5);
		Glow(Pieces, TEXT("Cut"), Clock + 0.9);
		Monster->SetVisibility(false);
	}
	if (At(ResApart + 1.35)) { Hear(TEXT("Thud"), FVector(-150.0, -200.0, 30.0), 1.3f, 0.6f); Shake(TEXT("BP_FlinchShake"), 0.7f); }
	if (At(ResApart + 1.75)) { Hear(TEXT("Thud"), FVector(-100.0, -260.0, 30.0), 0.9f, 0.75f); }
	if (At(ResApart + 2.2)) { Hear(TEXT("Thud"), FVector(-200.0, -150.0, 30.0), 0.5f, 0.9f); }
	if (At(ResApart + 2.4)) { MakeHeap(); }
}

/** The weak place in the ceiling gives way. */
void AGrifinikRescue::Break()
{
	Ceiling->SetVisibility(false);
	HoleLight->SetVisibility(true);                                // (the gray morning comes in)
	Ceiling->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Hear(TEXT("Crash"), ResHole + FVector(0.0, 0.0, ResCeiling), 0.9f, 1.35f);
	Shake(TEXT("BP_ExplosionShake"), 0.6f);
	Chunks(ResHole + FVector(0.0, 0.0, ResCeiling + 15.0), FVector(280.0, 300.0, 30.0), FIntVector(4, 5, 1), 260.0);
	Puffs(ResHole + FVector(0.0, 0.0, ResCeiling - 30.0), FVector(135.0, 145.0, 30.0), 26, 70.0, -140.0);
	UE_LOG(LogTemp, Display, TEXT("[Rescue] the ceiling breaks"));
}

/** Pieces of the ceiling that fall and stay where they come to rest. */
void AGrifinikRescue::Chunks(const FVector& Middle, const FVector& Size, const FIntVector& Parts, double Down)
{
	const FVector Cell(Size.X / Parts.X, Size.Y / Parts.Y, Size.Z / Parts.Z);
	for (int32 x = 0; x < Parts.X; ++x)
	{
		for (int32 y = 0; y < Parts.Y; ++y)
		{
			const bool bSmall = Size.Z < 20.0;
			const FVector Own = Cell * (bSmall ? FMath::FRandRange(0.06, 0.16) : FMath::FRandRange(0.55, 0.92));
			const FVector P = Middle + FVector((x + 0.5) * Cell.X - Size.X / 2.0, (y + 0.5) * Cell.Y - Size.Y / 2.0, 0.0);
			FActorSpawnParameters How;
			How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* Chunk = GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),
				FTransform(FRotator(FMath::FRandRange(-8.0, 8.0), FMath::FRandRange(-20.0, 20.0), 0.0), GetActorLocation() + P), How);
			if (!Chunk)
			{
				continue;
			}
			UStaticMeshComponent* C = Chunk->GetStaticMeshComponent();
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Ceiling->GetStaticMesh());
			C->SetWorldScale3D(FVector(Own.X, Own.Y, bSmall ? 6.0 : 26.0) / 100.0);
			C->SetMaterial(0, Ceiling->GetMaterial(0));
			C->SetCollisionProfileName(TEXT("PhysicsActor"));
			C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);            // (they never hold you up)
			C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
			C->SetCanEverAffectNavigation(false);
			C->SetSimulatePhysics(true);
			C->SetPhysicsLinearVelocity(FVector(FMath::FRandRange(-90.0, 90.0), FMath::FRandRange(-160.0, 160.0), -Down * FMath::FRandRange(0.6, 1.4)));
			C->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * FMath::FRandRange(40.0, 200.0));
		}
	}
}

/** You can't walk through what is left of it. (Where the pieces lie: the last frame of A_TentacleMonster_Pieces.) */
void AGrifinikRescue::MakeHeap()
{
	for (const FBox& Part : {FBox(FVector(-286.0, -290.0, 0.0), FVector(-20.0, -115.0, 78.0)), FBox(FVector(-240.0, -115.0, 0.0), FVector(-100.0, -45.0, 62.0)),
		FBox(FVector(-100.0, -115.0, 0.0), FVector(30.0, -50.0, 42.0))})
	{
		UBoxComponent* Solid = NewObject<UBoxComponent>(this);
		Solid->SetupAttachment(RootComponent);
		Solid->SetRelativeLocation(Part.GetCenter());
		Solid->SetBoxExtent(Part.GetExtent());
		Solid->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Solid->SetCollisionObjectType(ECC_WorldDynamic);
		Solid->SetCollisionResponseToAllChannels(ECR_Ignore);
		Solid->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		Solid->RegisterComponent();
	}
}

// ---------------------------------------------------------------------------------------------------------------
// Grifinik's soldier
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikRescue::MoveSoldier()
{
	if (!Knight || !KnightBody || Clock < ResSlain)
	{
		return;
	}
	UFXSystemComponent* Particles = Aura ? Aura->FindComponentByClass<UFXSystemComponent>() : nullptr;
	if (At(ResSlain))
	{
		Knight->SetActorHiddenInGame(false);
		if (Aura)
		{
			Aura->SetActorHiddenInGame(false);
			Aura->AttachToActor(Knight, FAttachmentTransformRules::KeepWorldTransform);
			Aura->SetActorRelativeLocation(FVector(0.0, 0.0, 100.0));
		}
		if (Particles)
		{
			Particles->Activate(true);
		}
		Hear(TEXT("Glow"), FVector(ResSoldierX, 500.0, 100.0), 0.9f, 0.8f);
	}
	double Y = ResSoldierY + ResSoldierWalks * (ResSword - Clock);
	if (At(ResSword))
	{
		UGrifinikStoryLibrary::PlaySmooth(KnightBody, SoldierRescue, false, 0.14f);
	}
	if (Clock >= ResSword)
	{
		Keep(KnightBody, ResSword);
		const double Frame = (Clock - ResSword) * 30.0;
		const int32 i = FMath::FloorToInt(Frame), Last = SoldierForward.Num() - 1;
		const double Far = Last < 0 ? 0.0 : i >= Last ? SoldierForward[Last] : FMath::Lerp(double(SoldierForward[i]), double(SoldierForward[i + 1]), Frame - i);
		Y = ResSoldierY - Far * SoldierScale;
	}
	Knight->SetActorLocation(Here(ResSoldierX, Y));

	// his light comes first; it flares up with every cut and goes out with him
	double Light = FMath::SmoothStep(ResSlain, ResSword, Clock) * (1.0 - FMath::SmoothStep(ResGone + 0.3, ResGone + ResGoneTime, Clock));
	for (const double Cut : {ResCut1, ResCut2, ResCut3})
	{
		Light *= Clock > Cut ? 1.0 + 1.5 * FMath::Exp(-(Clock - Cut) / 0.14) : 1.0;
	}
	KnightLight->SetIntensity(ResKnightLight * Light * (0.94 + 0.06 * FMath::Sin(Clock * 21.0)));

	if (At(ResGone))
	{
		AGrifinikSoul* Soul = AGrifinikSoul::Dissolve(Knight, KnightBody, Away, static_cast<float>(ResGoneTime), 2.6f);
		if (Particles)
		{
			Particles->Deactivate();
		}
		Hear(TEXT("Glow"), FVector(ResSoldierX, 50.0, 120.0), 1.0f, 1.1f);
		UE_LOG(LogTemp, Display, TEXT("[Rescue] the soldier goes (%d materials dissolve, %d can't)"), Soul ? Soul->Dissolving : 0, Soul ? Soul->Missing : -1);
	}
	if (At(ResGone + ResGoneTime + 0.05))
	{
		Knight->SetActorHiddenInGame(true);
	}
}

// ---------------------------------------------------------------------------------------------------------------
// Bronn
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikRescue::MoveBronn(float Dt)
{
	auto Play = [this](UAnimSequence* Anim, float Fade, float Rate = 1.0f)
	{
		UGrifinikStoryLibrary::PlaySmooth(Bronn, Anim, true, Fade);
		UGrifinikStoryLibrary::SetSmoothRate(Bronn, Rate);
	};
	if (At(2.0))
	{
		UGrifinikStoryLibrary::LookAtActor(Bronn, nullptr);
		BronnLooks = 180.0;                                        // ("out there": to the window)
	}
	if (At(ResThud1 + 0.3))
	{
		Play(BronnAim, 0.35f);
		BronnLooks = -80.0;
		Hud(TEXT("ShowSubtitle"), TEXT("Bronn: ...Did you hear that?"), 2.0);
	}
	if (At(ResBreak + 0.25))
	{
		Play(BronnBack, 0.15f, 0.8f);
		BronnGoal = FVector(-208.0, -96.0, 0.0);
		BronnSpeed = 250.0;
		BronnLooks = -84.0;
	}
	if (At(ResLanded + 0.3)) { FiresUntil = ResShove - 0.4; NextShot = Clock; }
	if (At(ResShove - 0.28))
	{
		// in front of you, and his left hand on your chest (at 0.45 s of the animation; 0.61 s: his arm is straight, and you fly)
		if (BronnShove)
		{
			UGrifinikStoryLibrary::PlaySmooth(Bronn, BronnShove, false, 0.1f);
			UGrifinikStoryLibrary::SetSmoothRate(Bronn, 1.0f);
		}
		else
		{
			Play(BronnRun, 0.1f, 1.3f);
		}
		BronnGoal = FVector(-158.0, 6.0, 0.0);
		BronnSpeed = 620.0;
		BronnLooks = 0.0;
		FaceLight->SetRelativeLocation(FVector(-38.0, -32.0, 192.0));          // (from over your shoulder onto his arm)
	}
	if (BronnShove && At(ResShove + 0.16)) { UGrifinikStoryLibrary::SetSmoothRate(Bronn, 0.5f); }      // he leans into it
	if (BronnShove && At(ResShove + 0.4)) { UGrifinikStoryLibrary::SetSmoothRate(Bronn, 1.0f); }
	if (At(ResFall + 0.05))
	{
		// in after you, away from the door and with his back to the wall
		Play(BronnRun, 0.2f, 1.4f);
		BronnGoal = FVector(45.0, -70.0, 0.0);
		BronnSpeed = 840.0;
		BronnLooks = -24.0;
	}
	if (At(ResFall + 0.31))
	{
		BronnGoal = ResBronnDoor;
		BronnSpeed = 620.0;
		BronnLooks = -90.0;
	}
	if (At(ResFall + 0.5)) { BronnLooks = 106.0; }                 // he turns round: across the door
	if (At(ResFall + 0.8)) { FiresUntil = ResSlain + 1.4; NextShot = Clock; }
	if (At(ResSlain + 1.5)) { Hear(TEXT("Reload"), BronnAt + FVector(0.0, 0.0, 120.0), 0.9f); }
	if (At(ResSlain + 1.95)) { Hud(TEXT("ShowSubtitle"), TEXT("Bronn: Nothing stops it!"), 1.5); }
	if (At(ResCut2 + 0.1))
	{
		// pieces come flying: a step back
		Play(BronnBack, 0.15f, 0.9f);
		BronnGoal = FVector(60.0, -250.0, 0.0);
		BronnSpeed = 190.0;
	}
	if (At(ResApart + 1.0))
	{
		Play(BronnIdle, 0.6f);                                     // he lowers his rifle
		BronnLooks = 118.0;
	}
	if (At(ResBack))
	{
		Play(BronnRun, 0.25f, 0.6f);
		BronnGoal = ResBronnAfter;
		BronnSpeed = 230.0;
		BronnLooks = 83.0;
		FaceLight->SetRelativeLocation(ResFaceLightAt);
	}
	if (At(ResBack + 1.5))
	{
		BronnLooks = 112.0;                                        // (to what is left of it, but you see his face)
		Hud(TEXT("ShowSubtitle"), TEXT("Bronn: ...What the hell was that?"), 2.4);
	}
	if (At(ResBack + 4.0))
	{
		BronnLooks = 48.0;
		if (ACharacter* You = UGameplayStatics::GetPlayerCharacter(this, 0))
		{
			UGrifinikStoryLibrary::LookAtActor(Bronn, You);
		}
		Hud(TEXT("ShowSubtitle"), TEXT("Bronn: One of Grifinik's. And it looked right at you."), 3.2);
	}
	if (At(ResUp + 0.9)) { Hud(TEXT("ShowSubtitle"), TEXT("Bronn: Get up. Trucks are closing the avenue. We go through the hospital."), 4.5); }

	// ---- his way
	const FVector2D Way = WayOf(BronnAt, BronnGoal);
	const double Left = Way.Size(), Step = BronnSpeed * Dt;
	if (Left > 0.5)
	{
		BronnAt = Step >= Left ? BronnGoal : BronnAt + FVector(Way / Left * Step, 0.0);
		if (Step >= Left && Clock > ResThud1 && (Clock < ResShove - 0.28 || Clock > ResFall + 0.05))      // (not while he pushes you)
		{
			Play(Clock > ResBack ? BronnIdle : BronnAim, 0.25f);
		}
	}
	const double Turn = FMath::FindDeltaAngleDegrees(BronnYaw, BronnLooks);
	BronnYaw += FMath::Clamp(Turn * FMath::Min(1.0, Dt * 11.0), -520.0 * Dt, 520.0 * Dt);
	Bronn->SetRelativeLocationAndRotation(BronnAt, FRotator(0.0, BronnYaw - 90.0, 0.0));
	BronnSolid->SetRelativeLocation(BronnAt + FVector(0.0, 0.0, 93.0));

	FaceLight->SetIntensity(static_cast<float>(Clock < ResBack
		? ResPushLight * FMath::SmoothStep(ResShove - 0.15, ResShove + 0.1, Clock) * (1.0 - FMath::SmoothStep(ResFall + 0.1, ResFall + 0.4, Clock))
		: ResFaceLight * FMath::SmoothStep(ResBack + 0.2, ResBack + 1.4, Clock)));

	// ---- his rifle
	if (Clock < FiresUntil && Clock >= NextShot)
	{
		NextShot = Clock + (++Shots % 5 == 0 ? 0.38 : 0.1);        // (bursts of five)
		LastShot = Clock;
		Hear(TEXT("Shot"), BronnAt + FVector(0.0, 0.0, 140.0), 0.75f, FMath::FRandRange(0.94f, 1.05f));
	}
	const bool bFlash = LastShot >= 0.0 && Clock - LastShot < 0.05;
	Muzzle->SetVisibility(bFlash);
	if (bFlash && LastShot != FlashOf)
	{
		// every shot has a flame of its own, and it looks at you
		FlashOf = LastShot;
		Flash->SetCustomPrimitiveDataFloat(0, FMath::FRandRange(0.0f, 10.0f));
		Flash->SetWorldScale3D(FVector(FMath::FRandRange(0.42, 0.66)));
	}
	if (const APlayerController* Eyes = bFlash ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		FVector Eye;
		FRotator Look;
		Eyes->GetPlayerViewPoint(Eye, Look);
		Flash->SetWorldRotation(FRotationMatrix::MakeFromZ(Eye - Flash->GetComponentLocation()).Rotator());
	}
	Flash->SetVisibility(bFlash);
}

// ---------------------------------------------------------------------------------------------------------------
// Dust, hot edges, sounds, texts
// ---------------------------------------------------------------------------------------------------------------

void AGrifinikRescue::Puffs(const FVector& Middle, const FVector& Spread, int32 Count, double Size, double Up)
{
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector Off(FMath::FRandRange(-1.0, 1.0), FMath::FRandRange(-1.0, 1.0), FMath::FRandRange(-1.0, 1.0));
		FPuff& P = Clouds[NextCloud++ % ResClouds];
		P.At = Middle + Off * Spread;
		P.Drift = FVector(Off.X * 120.0, Off.Y * 190.0, Up * FMath::FRandRange(0.7, 1.3));
		P.Born = 0.0;
		P.Life = FMath::FRandRange(2.4, 4.6);
		P.Size = Size * FMath::FRandRange(0.7, 1.3);
	}
}

void AGrifinikRescue::MoveDust(float Dt)
{
	bool bAny = false;
	TArray<FTransform> Places;
	Places.Reserve(Clouds.Num());
	for (int32 i = 0; i < Clouds.Num(); ++i)
	{
		FPuff& P = Clouds[i];
		P.Born += Dt;
		const double T = P.Life > 0.0 ? FMath::Min(P.Born / P.Life, 1.0) : 1.0;
		const bool bThere = T < 1.0;
		bAny |= bThere;
		FVector Place = P.At + P.Drift * (P.Life * 0.45 * (1.0 - FMath::Exp(-T * 3.0)));
		const double Wide = P.Size * (0.5 + 1.5 * FMath::Pow(T, 0.55));
		Place.Z = FMath::Max(Place.Z, Wide * 0.3);
		Places.Add(FTransform(FRotator(i * 47.0, i * 91.0, 0.0), Place, FVector(bThere ? Wide / 50.0 * 0.5 : 0.001)));
		Dust->SetCustomDataValue(i, 0, bThere ? static_cast<float>(FMath::SmoothStep(0.0, 0.07, T) * FMath::Pow(1.0 - T, 1.3)) : 0.0f, false);
	}
	Dust->BatchUpdateInstancesTransforms(0, Places, false, true, true);
	if (bOver && !bAny)
	{
		SetActorTickEnabled(false);
	}
}

void AGrifinikRescue::Show(USkeletalMeshComponent* Body, const TCHAR* Slot, bool bShow) const
{
	const int32 Index = Body->GetMaterialIndex(FName(Slot));
	if (Index == INDEX_NONE)
	{
		UE_LOG(LogTemp, Warning, TEXT("[Rescue] %s has no slot %s"), *Body->GetName(), Slot);
		return;
	}
	for (int32 Lod = 0; Lod < FMath::Max(1, Body->GetNumLODs()); ++Lod)
	{
		Body->ShowMaterialSection(Index, Index, bShow, Lod);
	}
}

void AGrifinikRescue::Keep(USkeletalMeshComponent* Body, double Start) const
{
	if (UGrifinikStoryAnim* Story = Cast<UGrifinikStoryAnim>(Body->GetAnimInstance()))
	{
		Story->HoldAt(FMath::Max(Clock - Start, 0.0));
	}
}

/** These faces were just cut: they glow and cool down. */
void AGrifinikRescue::Glow(USkeletalMeshComponent* Body, const TCHAR* Slot, double Cut)
{
	const int32 Index = Body->GetMaterialIndex(FName(Slot));
	for (FHeat& H : Hot)
	{
		if (H.Body == Body && H.Slot == Index)
		{
			H.Cut = Cut;
			return;
		}
	}
	if (UMaterialInstanceDynamic* Skin = Index == INDEX_NONE ? nullptr : Body->CreateAndSetMaterialInstanceDynamic(Index))
	{
		Skins.Add(Skin);
		Hot.Add({Body, Index, Skin, Cut});
	}
}

void AGrifinikRescue::MoveHeat()
{
	for (const FHeat& H : Hot)
	{
		if (UMaterialInstanceDynamic* Skin = H.Skin.Get())
		{
			Skin->SetScalarParameterValue(TEXT("Heat"), static_cast<float>(ResHeat * FMath::Exp(-FMath::Max(Clock - H.Cut, 0.0) / ResCools)));
		}
	}
}

/** Calls a function of a Blueprint by its name: the text, the number and the yes or no go where they fit. */
void AGrifinikRescue::Ask(UObject* Who, const TCHAR* Function, const FString& Text, double Number, bool bOn)
{
	UFunction* Found = Who ? Who->FindFunction(Function) : nullptr;
	if (!Found)
	{
		return;
	}
	FStructOnScope Values(Found);
	for (TFieldIterator<FProperty> It(Found); It && It->HasAnyPropertyFlags(CPF_Parm); ++It)
	{
		void* Place = It->ContainerPtrToValuePtr<void>(Values.GetStructMemory());
		if (const FStrProperty* String = CastField<FStrProperty>(*It))
		{
			String->SetPropertyValue(Place, Text);
		}
		else if (const FBoolProperty* Yes = CastField<FBoolProperty>(*It))
		{
			Yes->SetPropertyValue(Place, bOn);
		}
		else if (const FNumericProperty* Value = CastField<FNumericProperty>(*It); Value && Value->IsFloatingPoint())
		{
			Value->SetFloatingPointPropertyValue(Place, Number);
		}
		else if (const FStructProperty* Struct = CastField<FStructProperty>(*It); Struct && Struct->Struct == TBaseStructure<FLinearColor>::Get())
		{
			*static_cast<FLinearColor*>(Place) = FLinearColor(1.0f, 0.95f, 0.85f, 1.0f);
		}
	}
	Who->ProcessEvent(Found, Values.GetStructMemory());
}

void AGrifinikRescue::Hud(const TCHAR* Function, const FString& Text, double Seconds, bool bOn) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	Ask(Controller ? Controller->GetHUD() : nullptr, Function, Text, Seconds, bOn);
	if (Text.StartsWith(TEXT("Bronn: ")))
	{
		UGrifinikStoryLibrary::Speak(Bronn, float(Seconds));
	}
}

/** The bar of your breath (UI_Horror): it has no place in the black stripe below the picture. */
void AGrifinikRescue::ShowBreath(bool bShow)
{
	for (TObjectIterator<UUserWidget> It; It && !bShow; ++It)
	{
		if (It->GetWorld() == GetWorld() && It->GetClass()->GetName().StartsWith(TEXT("UI_Horror")))
		{
			Bars.Add(*It, It->GetVisibility());
			It->SetVisibility(ESlateVisibility::Hidden);           // (its rim stays when it is only made transparent)
		}
	}
	for (const auto& [Bar, Was] : Bars)
	{
		if (bShow && Bar.IsValid())
		{
			Bar->SetVisibility(Was);
		}
	}
}

void AGrifinikRescue::Hear(const TCHAR* Sound, const FVector& Place, float Volume, float Pitch) const
{
	const TObjectPtr<USoundBase>* Found = Sounds.Find(FName(Sound));
	if (Found && *Found)
	{
		UGameplayStatics::PlaySoundAtLocation(this, *Found, GetActorLocation() + Place, FRotator::ZeroRotator, Volume, Pitch, 0.0f, Around);
	}
}

void AGrifinikRescue::Shake(const TCHAR* Name, float Scale) const
{
	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const TSubclassOf<UCameraShakeBase> Class = Controller
		? LoadClass<UCameraShakeBase>(nullptr, *FString::Printf(TEXT("/Game/Breakout/Blueprints/%s.%s_C"), Name, Name)) : nullptr;
	if (Class)
	{
		Controller->ClientStartCameraShake(Class, Scale);
	}
}

void AGrifinikRescue::GetScene(double& OutClock, int32& Cuts, FVector& Head, FVector& Soldier, bool& bSoldierSeen, bool& bOutOver) const
{
	OutClock = Clock;
	Cuts = (Clock >= ResCut1) + (Clock >= ResCut2) + (Clock >= ResCut3);
	Head = Monster->GetSocketLocation(TEXT("head"));
	Soldier = KnightBody ? KnightBody->GetSocketLocation(TEXT("head")) : FVector::ZeroVector;
	bSoldierSeen = Knight && !Knight->IsHidden() && Clock < ResGone + ResGoneTime;
	bOutOver = bOver;
}
