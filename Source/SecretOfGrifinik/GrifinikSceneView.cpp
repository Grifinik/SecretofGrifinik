#include "GrifinikSceneView.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GrifinikStoryAnim.h"

namespace
{
	const FName HeadBone(TEXT("head"));

	/** Where the view goes by itself: seconds, degrees up (ArtSource/Anims/story_anims.json, view_time_yaw_pitch). */
	struct FViewKey { float Time, Yaw, Pitch; };
	const TArray<FViewKey> FallView = {{0, 0, 0}, {0.13f, 0, -14}, {0.36f, 0, 8}, {0.56f, 0, -10}, {0.85f, 0, -44}, {1.7f, 0, -44}};
	const TArray<FViewKey> SitView = {{0, 0, -44}, {1, 0, -40}, {2.2f, 0, -10}, {4, 0, -10}};
	const TArray<FViewKey> GetUpView = {{0, 0, -10}, {0.6f, 2, -46}, {1.35f, -12, -64}, {2, -2, -66}, {2.8f, 0, -60},
		{3.45f, -4, -76}, {4, 0, -76}, {4.6f, 0, -66}, {5.2f, 0, -22}, {5.8f, 0, 0}, {6, 0, 0}};
	// (steeper than in the JSON: between the black bars the picture is so low that the hands would be under its edge. The
	// pistol is 65 to 80 degrees down from your eyes while you hold it, and stays a little below the middle)
	const TArray<FViewKey> TakeView = {{0, 0, -8}, {0.7f, -4, -40}, {1.5f, -6, -58}, {2.4f, -2, -71}, {4.4f, -2, -72},
		{5.1f, -8, -72}, {5.7f, -8, -60}, {6.9f, -8, -61}, {7.35f, 27, -32}, {8.1f, 27, -32}, {8.8f, 8, -24}, {9.7f, 0, -6}, {10.2f, 0, 0}};
	const TArray<FViewKey> HandView = {{0, 0, -2}, {0.55f, -3, -22}, {0.95f, 2, -34}, {1.4f, 1, -38}, {1.8f, 0, -42}, {2.45f, 0, -41},
		{2.85f, 0, -26}, {3.3f, -3, -9}, {4.2f, -1, -5}, {4.8f, 0, -2}};
	// (degrees from the way the SEAT looks, out of the door: you begin looking the other way, at the helicopter)
	const TArray<FViewKey> ClimbView = {{0, 180, 0}, {0.42f, 205, -14}, {0.8f, 196, -34}, {1.12f, 184, -44}, {1.55f, 180, -30}, {1.95f, 177, -18},
		{2.28f, 172, -10}, {2.6f, 152, -8}, {3, 112, -10}, {3.32f, 70, -14}, {3.62f, 34, -20}, {3.95f, 10, -30}, {4.4f, 0, -44}, {4.85f, 0, -34},
		{5.2f, 0, -8}, {5.8f, 0, -4}};

	// taking the pistol (ArtSource/Anims/story_anims.json, take_pistol): where your mesh stands, seen from the guard's
	// (cm ahead of him, cm to his left), how far you are turned to the right of him, how the pistol lies in his left hand
	constexpr double TakeAhead = 43.0, TakeLeft = 80.0, TakeTurn = 97.0;
	const FVector PistolPlace(10.825, -2.483, -7.365);
	const FQuat PistolTurn(-0.97806, -0.0266, 0.20108, 0.04744);
	const FName HisHand(TEXT("hand_l")), MyHand(TEXT("ik_hand_gun")), PistolName(TEXT("HisPistol"));
	constexpr float ApproachTime = 0.5f, PistolIsMineAt = 4.4f;    // (seconds)
	constexpr double TakeMouse = 12.0, ClimbMouse = 15.0;          // so far the mouse may turn your view (degrees)

	// handing over your pistol (hand_over in the same file): your mesh in front of the soldier's, face to face; the pistol
	// is on ik_hand_gun of your body the whole time, also when he has it, and is seen from your coat to his hip
	constexpr double HandAhead = 92.0, HandLeft = 4.0, HandTurn = 180.0;
	constexpr float HandTime = 0.6f, HandedFrom = 0.95f, HandedUntil = 3.62f;

	// climbing in (climb_in in the same file), in the helicopter's space: x to its nose, y right, z up from the ground
	const FVector ClimbFrom(2.0, 160.0, 0.0), ClimbSeat(-40.0, 36.0, 55.0);
	constexpr double ClimbFromYaw = -90.0, ClimbSeatYaw = 90.0;

	/** How far down you can look before you would see into your own collar (your body has no head), measured in pictures:
	 *  straight ahead it is clean to -65 degrees; over your shoulder the opening comes into view much earlier. */
	constexpr double LowestAhead = -56.0, LowestAside = -8.0;      // (degrees)
	constexpr double AheadUntil = 45.0, AsideFrom = 95.0;         // ...this far turned from your chest (degrees)
	constexpr double SoftStop = 5.0;                               // the stop gives way this much (degrees)

	double LowestLook(double Turn)
	{
		return FMath::Lerp(LowestAhead, LowestAside, FMath::SmoothStep(AheadUntil, AsideFrom, FMath::Abs(Turn)));
	}

	/** The pitch after the soft stop: below Lowest it is pushed back, more than SoftStop below it never gets. */
	double StopSoftly(double Pitch, double Lowest, float DeltaTime)
	{
		return Pitch >= Lowest ? Pitch
			: FMath::Max(Pitch + (Lowest - Pitch) * FMath::Min(1.0, DeltaTime * 12.0), Lowest - SoftStop);
	}

	FVector2D ViewAt(const TArray<FViewKey>& Keys, float Time)
	{
		if (Time <= Keys[0].Time)
		{
			return FVector2D(Keys[0].Yaw, Keys[0].Pitch);
		}
		for (int32 i = 1; i < Keys.Num(); ++i)
		{
			if (Time < Keys[i].Time)
			{
				const float A = FMath::SmoothStep(0.0f, 1.0f, (Time - Keys[i - 1].Time) / (Keys[i].Time - Keys[i - 1].Time));
				return FVector2D(FMath::Lerp(Keys[i - 1].Yaw, Keys[i].Yaw, A), FMath::Lerp(Keys[i - 1].Pitch, Keys[i].Pitch, A));
			}
		}
		return FVector2D(Keys.Last().Yaw, Keys.Last().Pitch);
	}
}

UGrifinikSceneView::UGrifinikSceneView()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;     // after the bodies have moved, before the camera is read
}

UGrifinikSceneView* UGrifinikSceneView::Of(AActor* Player)
{
	if (!Player)
	{
		return nullptr;
	}
	UGrifinikSceneView* View = Player->FindComponentByClass<UGrifinikSceneView>();
	if (!View)
	{
		View = NewObject<UGrifinikSceneView>(Player, TEXT("SceneView"));
		View->RegisterComponent();
	}
	return View;
}

void UGrifinikSceneView::HoldStill()
{
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (Stage != EGrifinikScene::None || !Me || !Me->GetController())
	{
		return;
	}
	Camera = Me->FindComponentByClass<UCameraComponent>();
	OwnBody = Camera ? Cast<USkeletalMeshComponent>(Camera->GetAttachParent()) : nullptr;
	if (!Camera || !OwnBody || !Me->GetMesh())
	{
		return;
	}
	Stage = EGrifinikScene::Stand;
	StageTime = 0.0f;
	StageLength = 0.0f;
	DownWeight = 0.0f;
	CameraPlace = Camera->GetRelativeLocation();
	MeshAnimClass = Me->GetMesh()->GetAnimClass();
	bOwnBodyShown = OwnBody->IsVisible();
	bYawBefore = Me->bUseControllerRotationYaw;
	Me->bUseControllerRotationYaw = false;
	// (whoever put you here may have turned only your view: the body stands where you look)
	BodyYaw = Me->GetControlRotation().Yaw;
	Me->SetActorRotation(FRotator(0.0, BodyYaw, 0.0));
	// drawn like everything else, not in the first-person size: over your own shoulder it would cover the girl
	KindBefore = OwnBody->FirstPersonPrimitiveType;
	OwnBody->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::None);
	LastScript = Rest = FVector2D::ZeroVector;
	YawLimit = FVector2D(-110.0, 110.0);
	bLooking = false;
	SteerFrom = SteerTo = FVector2D::ZeroVector;
	SetComponentTickEnabled(true);
}

void UGrifinikSceneView::StandAt(FVector Feet, float Yaw, float Seconds)
{
	HoldStill();
	if (Stage == EGrifinikScene::Stand || (Stage == EGrifinikScene::Approach && Next == EGrifinikScene::Stand))
	{
		StepTo(Feet, Yaw, EGrifinikScene::Stand, FMath::Max(Seconds, 0.05f));
	}
}

void UGrifinikSceneView::Steer(float Yaw, float Pitch, float Seconds)
{
	SteerFrom = Steered();
	SteerTo = FVector2D(Yaw, Pitch);
	SteerTime = 0.0f;
	SteerLength = FMath::Max(Seconds, 0.05f);
}

void UGrifinikSceneView::LookCloser(float Share, float Seconds)
{
	if (Stage == EGrifinikScene::None || !Camera)
	{
		return;
	}
	if (UsualFov <= 0.0f)
	{
		UsualFov = Camera->FieldOfView;
		CloserTo = 1.0f;
		CloserTime = CloserLength = 1.0f;
	}
	CloserFrom = Closer();
	CloserTo = FMath::Clamp(Share, 0.3f, 1.0f);
	CloserTime = 0.0f;
	CloserLength = FMath::Max(Seconds, 0.05f);
}

float UGrifinikSceneView::Closer() const
{
	return FMath::Lerp(CloserFrom, CloserTo, FMath::SmoothStep(0.0f, 1.0f, CloserTime / CloserLength));
}

FVector2D UGrifinikSceneView::Steered() const
{
	return FMath::Lerp(SteerFrom, SteerTo, double(FMath::SmoothStep(0.0f, 1.0f, SteerTime / SteerLength)));
}

void UGrifinikSceneView::LookBack(float Yaw, float Pitch, float In, float Hold, float Out, float Lean, float Rise)
{
	HoldStill();
	if (Stage != EGrifinikScene::Stand)
	{
		return;
	}
	const FRotator Now = Cast<ACharacter>(GetOwner())->GetControlRotation();
	LookTurn = FVector2D(Yaw - FMath::FindDeltaAngleDegrees(BodyYaw, Now.Yaw), Pitch - FRotator::NormalizeAxis(Now.Pitch));
	LookFloor = FMath::Min(double(Pitch), LowestAhead);
	LookIn = FMath::Max(In, 0.05f);
	LookHold = Hold;
	LookOut = FMath::Max(Out, 0.05f);
	LookLean = Lean;
	LookRise = Rise;
	LookTime = 0.0f;
	bLooking = true;
}

void UGrifinikSceneView::KeepLookUp(AActor* Player, float DeltaSeconds)
{
	const ACharacter* Me = Cast<ACharacter>(Player);
	AController* Mind = Me ? Me->GetController() : nullptr;
	const UGrifinikSceneView* View = Me ? Me->FindComponentByClass<UGrifinikSceneView>() : nullptr;
	if (!Mind || (View && View->Stage != EGrifinikScene::None))
	{
		return;     // (a scene looks after the view itself)
	}
	const FRotator Now = Mind->GetControlRotation();
	const double Pitch = FRotator::NormalizeAxis(Now.Pitch);
	const double Stop = StopSoftly(Pitch, LowestAhead, DeltaSeconds);
	if (Stop != Pitch)
	{
		Mind->SetControlRotation(FRotator(Stop, Now.Yaw, Now.Roll));
	}
}

float UGrifinikSceneView::LookWeight() const
{
	if (!bLooking)
	{
		return 0.0f;
	}
	return LookTime < LookIn + LookHold ? FMath::SmoothStep(0.0f, 1.0f, LookTime / LookIn)
		: 1.0f - FMath::SmoothStep(0.0f, 1.0f, (LookTime - LookIn - LookHold) / LookOut);
}

void UGrifinikSceneView::SetStage(EGrifinikScene NewStage, const TCHAR* AnimName, bool bLoop, float Fade)
{
	UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Characters/Anims/%s.%s"), AnimName, AnimName));
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	Stage = NewStage;
	StageTime = 0.0f;
	StageLength = Anim ? Anim->GetPlayLength() : 0.5f;
	UGrifinikStoryLibrary::PlaySmooth(FallBody, Anim, bLoop, Fade);
	UGrifinikStoryLibrary::PlaySmooth(Me->GetMesh(), Anim, bLoop, Fade);     // (its shadow)
}

void UGrifinikSceneView::Fall()
{
	HoldStill();
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (Stage != EGrifinikScene::Stand || !Me)
	{
		return;
	}
	// the look back ends here, and what is left of the player's own look goes to straight ahead with the blow
	const FRotator Now = Me->GetControlRotation();
	Rest = FVector2D(FMath::FindDeltaAngleDegrees(BodyYaw, Now.Yaw), FRotator::NormalizeAxis(Now.Pitch));
	LastScript = Rest;
	bLooking = false;
	SteerFrom = SteerTo = FVector2D::ZeroVector;

	ShowFallBody();
	SetStage(EGrifinikScene::Fall, TEXT("A_FP_Fall"), false, 0.08f);
}

/** Your body in the scene: it can leave the place where you stand, and it wears what your normal body wears. */
void UGrifinikSceneView::ShowFallBody()
{
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (!FallBody)
	{
		FallBody = NewObject<USkeletalMeshComponent>(Me, TEXT("FallBody"));
		FallBody->SetupAttachment(Me->GetMesh()->GetAttachParent());
		FallBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		FallBody->SetOnlyOwnerSee(true);
		FallBody->SetCastShadow(false);
		FallBody->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		FallBody->RegisterComponent();
	}
	FallBody->SetRelativeTransform(Me->GetMesh()->GetRelativeTransform());
	FallBody->SetSkeletalMeshAsset(OwnBody->GetSkeletalMeshAsset());
	FallBody->SetVisibility(true);
	OwnBody->SetVisibility(false, false);
}

void UGrifinikSceneView::PutPistolInHand(USkeletalMeshComponent* Guard)
{
	AActor* Him = Guard ? Guard->GetOwner() : nullptr;
	if (!Him || FindObjectFast<UStaticMeshComponent>(Him, PistolName))
	{
		return;
	}
	UStaticMeshComponent* Gun = NewObject<UStaticMeshComponent>(Him, PistolName);
	Gun->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Env/Items/SM_Pistol_Guard.SM_Pistol_Guard")));
	Gun->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Gun->SetupAttachment(Guard, HisHand);
	Gun->SetRelativeLocationAndRotation(PistolPlace, PistolTurn);
	Gun->RegisterComponent();
}

void UGrifinikSceneView::TakePistol(USkeletalMeshComponent* InGuard)
{
	HoldStill();
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (Stage != EGrifinikScene::Stand || !InGuard || !Me)
	{
		return;
	}
	PutPistolInHand(InGuard);
	Guard = InGuard;
	Pistol = FindObjectFast<UStaticMeshComponent>(Guard->GetOwner(), PistolName);
	bPistolIsMine = false;
	const FRotator His(0.0, Guard->GetOwner()->GetActorRotation().Yaw, 0.0);
	StepTo(Guard->GetComponentLocation() + His.RotateVector(FVector(TakeAhead, -TakeLeft, 0.0)), His.Yaw + TakeTurn,
		EGrifinikScene::Take, ApproachTime);
}

void UGrifinikSceneView::HandOver(USkeletalMeshComponent* Soldier)
{
	HoldStill();
	if (Stage != EGrifinikScene::Stand || !Soldier)
	{
		return;
	}
	Guard = Soldier;
	const FRotator His(0.0, Guard->GetOwner()->GetActorRotation().Yaw, 0.0);
	StepTo(Guard->GetComponentLocation() + His.RotateVector(FVector(HandAhead, -HandLeft, 0.0)), His.Yaw + HandTurn,
		EGrifinikScene::HandOver, HandTime);
}

void UGrifinikSceneView::ClimbIn(AActor* Helicopter)
{
	HoldStill();
	if (Stage != EGrifinikScene::Stand || !Helicopter)
	{
		return;
	}
	Vehicle = Helicopter;
	const FVector Feet = Vehicle->GetActorTransform().TransformPosition(ClimbFrom);
	const ACharacter* Me = Cast<ACharacter>(GetOwner());
	StepTo(Feet, Vehicle->GetActorRotation().Yaw + ClimbFromYaw, EGrifinikScene::Climb,
		FMath::Clamp(FVector::Dist2D(Feet, Me->GetMesh()->GetComponentLocation()) / 200.0, 0.4, 0.8));
}

bool UGrifinikSceneView::StepTo(const FVector& Feet, double Yaw, EGrifinikScene Then, float Seconds)
{
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (Me->IsCrouched())
	{
		Me->UnCrouch();
		Me->GetCharacterMovement()->UnCrouch(false);     // (at once: while you are locked it would wait)
	}
	// your mesh stands there (it is a bit behind the middle of your capsule)
	const FRotator Mine(0.0, FRotator::NormalizeAxis(Yaw), 0.0);
	FromPlace = Me->GetActorLocation();
	ToPlace = Feet - Mine.RotateVector(Me->GetMesh()->GetRelativeLocation());
	FromYaw = Me->GetActorRotation().Yaw;
	BodyYaw = Mine.Yaw;
	Next = Then;
	// your own look goes over to him (or to the door) on the way
	const FRotator Now = Me->GetControlRotation();
	Rest = FVector2D(FMath::FindDeltaAngleDegrees(BodyYaw, Now.Yaw), FRotator::NormalizeAxis(Now.Pitch));
	LastScript = Rest;
	bLooking = false;
	SteerFrom = SteerTo = FVector2D::ZeroVector;
	Stage = EGrifinikScene::Approach;
	StageTime = 0.0f;
	StageLength = Seconds;
	return true;
}

/** You stand at your place: the body of the scene takes over, and what belongs to the scene starts at the same moment. */
void UGrifinikSceneView::BeginScene()
{
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	auto Play = [this](const TCHAR* Path, float Fade)
	{
		UGrifinikStoryLibrary::PlaySmooth(Guard, LoadObject<UAnimSequence>(nullptr, Path), false, Fade);
	};
	if (Next == EGrifinikScene::Climb && Vehicle)
	{
		// your capsule goes to the seat at once: the body of the scene stands on the cabin's floor there, and the animation
		// begins outside, on the ground. Your eyes go with its head
		HeldEyes = Camera->GetComponentLocation();
		const FRotator Mine(0.0, FRotator::NormalizeAxis(Vehicle->GetActorRotation().Yaw + ClimbSeatYaw), 0.0);
		Me->SetActorLocationAndRotation(Vehicle->GetActorTransform().TransformPosition(ClimbSeat)
			- Mine.RotateVector(Me->GetMesh()->GetRelativeLocation()), Mine, false, nullptr, ETeleportType::TeleportPhysics);
		BodyYaw = Mine.Yaw;
		LastScript.X += ClimbView[0].Yaw;     // (the same direction, seen from the seat)
		Camera->SetWorldLocation(HeldEyes);    // (it is a part of you: in this picture it would already be at the seat)
	}
	ShowFallBody();
	DownWeight = 0.0f;
	if (Next == EGrifinikScene::Take)
	{
		SetStage(EGrifinikScene::Take, TEXT("A_FP_TakePistol"), false, 0.0f);
		Play(TEXT("/Game/Characters/Anims/A_Guard_GunTaken.A_Guard_GunTaken"), 0.1f);
	}
	else if (Next == EGrifinikScene::HandOver)
	{
		if (!Handed)
		{
			Handed = NewObject<UStaticMeshComponent>(Me, TEXT("HandedPistol"));
			Handed->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Env/Items/SM_Pistol_Guard.SM_Pistol_Guard")));
			Handed->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Handed->SetupAttachment(FallBody, MyHand);
			Handed->SetVisibility(false);
			Handed->RegisterComponent();
		}
		SetStage(EGrifinikScene::HandOver, TEXT("A_FP_HandOver"), false, 0.0f);
		Play(TEXT("/Game/Characters/Anims/A_Guard_TakeGun.A_Guard_TakeGun"), 0.25f);
	}
	else
	{
		SetStage(EGrifinikScene::Climb, TEXT("A_FP_ClimbIn"), false, 0.0f);
	}
	// (its bones were already worked out for this picture, in the old pose: once more)
	FallBody->TickAnimation(0.0f, false);
	FallBody->RefreshBoneTransforms();
}

void UGrifinikSceneView::GetUp()
{
	if (Stage == EGrifinikScene::Fall || Stage == EGrifinikScene::Sit)
	{
		SetStage(EGrifinikScene::GetUp, TEXT("A_FP_GetUp"), false, 0.35f);
		Steer(0.0f, 0.0f, 0.6f);
	}
}

void UGrifinikSceneView::Finish()
{
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (Stage == EGrifinikScene::None || !Me)
	{
		return;
	}
	Stage = EGrifinikScene::None;
	bLooking = false;
	Me->bUseControllerRotationYaw = bYawBefore;
	Camera->SetRelativeLocation(CameraPlace);
	Camera->PostProcessSettings.bOverride_AutoExposureBias = false;
	if (UsualFov > 0.0f)
	{
		Camera->SetFieldOfView(UsualFov);
		UsualFov = 0.0f;
	}
	OwnBody->SetVisibility(bOwnBodyShown, false);
	OwnBody->SetFirstPersonPrimitiveType(KindBefore);
	if (FallBody)
	{
		FallBody->SetVisibility(false);
	}
	if (Pistol && bPistolIsMine)
	{
		Pistol->SetVisibility(false);     // (from now on it is the one in your normal hands)
	}
	if (Handed)
	{
		Handed->SetVisibility(false);
	}
	if (Me->GetMesh()->GetAnimClass() != MeshAnimClass)
	{
		Me->GetMesh()->SetAnimInstanceClass(MeshAnimClass);
	}
	SetComponentTickEnabled(false);
}

void UGrifinikSceneView::EndPlay(const EEndPlayReason::Type Reason)
{
	Stage = EGrifinikScene::None;
	Super::EndPlay(Reason);
}

/** Where the view would be now without the mouse (degrees from the body: to the right, up). */
FVector2D UGrifinikSceneView::Script() const
{
	switch (Stage)
	{
	case EGrifinikScene::Stand:
		return LookTurn * LookWeight() + Steered();
	case EGrifinikScene::Fall:
		return ViewAt(FallView, StageTime) + Rest * (1.0f - FMath::SmoothStep(0.0f, 1.0f, StageTime / 0.45f)) + Steered();
	case EGrifinikScene::Sit:
		return ViewAt(SitView, StageTime) + Steered();
	case EGrifinikScene::GetUp:
		return ViewAt(GetUpView, StageTime) + Steered();
	case EGrifinikScene::Approach:
	{
		if (Next == EGrifinikScene::Stand)
		{
			return Rest * (1.0f - FMath::SmoothStep(0.0f, 1.0f, StageTime / StageLength));
		}
		const TArray<FViewKey>& Keys = Next == EGrifinikScene::Take ? TakeView : Next == EGrifinikScene::HandOver ? HandView : ClimbView;
		return FMath::Lerp(Rest, FVector2D(0.0, Keys[0].Pitch), FMath::SmoothStep(0.0f, 1.0f, StageTime / StageLength));
	}
	case EGrifinikScene::Take:
		return ViewAt(TakeView, StageTime);
	case EGrifinikScene::HandOver:
		return ViewAt(HandView, StageTime);
	case EGrifinikScene::Climb:
		return ViewAt(ClimbView, StageTime);
	case EGrifinikScene::Seat:
		return FVector2D(ClimbView.Last().Yaw, ClimbView.Last().Pitch);
	default:
		return FVector2D::ZeroVector;
	}
}

void UGrifinikSceneView::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(DeltaTime, TickType, Tick);
	ACharacter* Me = Cast<ACharacter>(GetOwner());
	AController* Mind = Me ? Me->GetController() : nullptr;
	if (Stage == EGrifinikScene::None || !Mind || !Camera || !OwnBody)
	{
		return;
	}
	StageTime += DeltaTime;
	SteerTime += DeltaTime;
	if (bLooking)
	{
		LookTime += DeltaTime;
	}

	const bool bTaking = Stage == EGrifinikScene::Approach || Stage == EGrifinikScene::Take || Stage == EGrifinikScene::HandOver || Stage == EGrifinikScene::Climb;
	const bool bBackAfter = Stage == EGrifinikScene::GetUp || Stage == EGrifinikScene::Take || Stage == EGrifinikScene::HandOver;
	if (Stage == EGrifinikScene::Approach)
	{
		const float A = FMath::SmoothStep(0.0f, 1.0f, StageTime / StageLength);
		Me->SetActorLocationAndRotation(FMath::Lerp(FromPlace, ToPlace, A),
			FRotator(0.0, FromYaw + FMath::FindDeltaAngleDegrees(FromYaw, BodyYaw) * A, 0.0));
	}

	// ---- the view: its own movement + the mouse (within limits that move softly)
	const FRotator Now = Mind->GetControlRotation();
	// (the shortest way from where the view itself was: its own turn can be more than half a circle)
	FVector2D Mouse(FMath::FindDeltaAngleDegrees(BodyYaw + LastScript.X, Now.Yaw), FRotator::NormalizeAxis(Now.Pitch) - LastScript.Y);
	const FVector2D Own = Script();
	const double Little = Stage == EGrifinikScene::Climb || (Stage == EGrifinikScene::Approach && Next == EGrifinikScene::Climb) ? ClimbMouse : TakeMouse;
	const FVector2D Want = bTaking ? FVector2D(-Little, Little) : Stage == EGrifinikScene::Stand ? FVector2D(-120.0, 120.0)
		: Stage == EGrifinikScene::GetUp ? FVector2D(-35.0, 35.0) : FVector2D(-95.0, 80.0);
	const double Speed = 70.0 * DeltaTime;
	YawLimit.X = FMath::FInterpConstantTo(YawLimit.X, Want.X, 1.0, Speed);
	YawLimit.Y = FMath::FInterpConstantTo(YawLimit.Y, Want.Y, 1.0, Speed);
	Mouse.X = FMath::Clamp(Mouse.X, YawLimit.X, YawLimit.Y);
	if (bTaking)
	{
		Mouse.Y = FMath::Clamp(Mouse.Y, -Little, Little);
	}
	// down: never into your own collar. While you look back you lean over your shoulder, that is further down than you
	// could look by yourself; sitting and getting up the view is never lower than the movement itself wants it
	double Lowest = -65.0;
	if (Stage == EGrifinikScene::Stand)
	{
		Lowest = FMath::Lerp(LowestLook(Own.X + Mouse.X), LookFloor, double(LookWeight()));
	}
	else if (Stage == EGrifinikScene::GetUp || bTaking)
	{
		Lowest = FMath::Min(Own.Y, LowestAhead);
	}
	const double Pitch = FMath::Min(StopSoftly(Own.Y + Mouse.Y, Lowest, DeltaTime), IsDown() ? 50.0 : 70.0);
	LastScript = Own;
	const FRotator View(Pitch, BodyYaw + Own.X + Mouse.X, 0.0);
	Mind->SetControlRotation(View);

	// ---- the eyes: on the normal body, or on the one that falls, sits and gets up
	const FVector Ahead = View.Vector();
	const float Lean = LookWeight();
	const FTransform Neck = OwnBody->GetSocketTransform(Camera->GetAttachSocketName());
	const FVector Standing = Neck.TransformPosition(CameraPlace) + Ahead * (LookLean * Lean) + FVector(0.0, 0.0, LookRise * Lean);
	FVector Eyes = Standing;
	if (OnSceneBody() && FallBody)
	{
		const bool bUpAgain = bBackAfter && StageTime > StageLength - 0.35f;
		DownWeight = FMath::FInterpConstantTo(DownWeight, bUpAgain ? 0.0f : 1.0f, DeltaTime, bUpAgain ? 3.0f : 10.0f);
		// (level, not along the view: when the chin drops to the chest the eyes would dip into your own collar)
		// (beside the guard: along the view, the animation is made for that; level you would be in front of his helmet)
		const FVector Down = FallBody->GetSocketLocation(HeadBone) + FVector(0.0, 0.0, EyesUp)
			+ (Stage >= EGrifinikScene::Take ? Ahead * 9.0 : Ahead.GetSafeNormal2D() * EyesAhead);
		Eyes = FMath::Lerp(Stage == EGrifinikScene::Climb || Stage == EGrifinikScene::Seat ? HeldEyes : Standing, Down, FMath::SmoothStep(0.0f, 1.0f, DownWeight));
	}
	Camera->SetWorldLocation(Eyes);
	if (UsualFov > 0.0f)
	{
		CloserTime += DeltaTime;
		Camera->SetFieldOfView(UsualFov * Closer());
		if (CloserTime >= CloserLength && CloserTo >= 1.0f)
		{
			UsualFov = 0.0f;                     // (from here on the camera is left alone again)
		}
	}
	// (she stands right under the lamp in a dark room: the eye would open too far and her face would be white. 1 = as usual)
	Camera->PostProcessSettings.bOverride_AutoExposureBias = Lean > 0.0f;
	Camera->PostProcessSettings.AutoExposureBias = 1.0f - LookDarker * Lean;

	if (bLooking && LookTime > LookIn + LookHold + LookOut)
	{
		bLooking = false;
		LastScript = Steered();
	}
	if (Stage == EGrifinikScene::Fall && StageTime >= StageLength)
	{
		SetStage(EGrifinikScene::Sit, TEXT("A_FP_Sit"), true, 0.2f);
	}
	else if (Stage == EGrifinikScene::Approach && StageTime >= StageLength)
	{
		if (Next == EGrifinikScene::Stand)
		{
			Stage = EGrifinikScene::Stand;
			StageTime = 0.0f;
			YawLimit = FVector2D(-TakeMouse, TakeMouse);     // (wider again bit by bit)
		}
		else
		{
			BeginScene();
		}
	}
	else if (Stage == EGrifinikScene::Take && Pistol && !bPistolIsMine && StageTime >= PistolIsMineAt)
	{
		// (up to this moment both places are the same)
		bPistolIsMine = true;
		Pistol->AttachToComponent(FallBody, FAttachmentTransformRules::SnapToTargetNotIncludingScale, MyHand);
	}
	else if (Stage == EGrifinikScene::Climb && StageTime >= StageLength)
	{
		SetStage(EGrifinikScene::Seat, TEXT("A_FP_HeliSeat"), true, 0.2f);
	}
	else if (bBackAfter && StageTime >= StageLength)
	{
		Finish();
	}
	if (Handed)
	{
		Handed->SetVisibility(Stage == EGrifinikScene::HandOver && StageTime >= HandedFrom && StageTime < HandedUntil);
	}
}
