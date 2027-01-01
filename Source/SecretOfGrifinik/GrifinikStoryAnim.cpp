#include "GrifinikStoryAnim.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Engine/StaticMeshActor.h"
#include "GrifinikTentacles.h"
#include "HAL/IConsoleManager.h"

namespace
{
	constexpr float HeadMax = 70.0f;       // the neck and head turn this far (degrees)
	constexpr float ChestMax = 30.0f;      // ...and the chest this far
	constexpr float ChestShare = 0.35f;    // the chest takes this part of the turn
	constexpr float LookSmooth = 0.16f;    // how softly the head follows (s)

	// the rifle on the back: the bone it hangs on, the pose it was fitted in, and its place in that pose (the mesh's space)
	const FName BackBone(TEXT("spine_05"));
	const TCHAR* FittedPose = TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle");
	const FVector FittedAt(-0.7, -24.0, 117.5);
	constexpr double RifleCloser = 2.2;    // the rifle itself lies this much closer: it touches the pack's lower pouch (cm)
	constexpr double FittedPitch = 58.0;

	constexpr double StepLoop = 1.0;       // a loop shorter than this (s) is a run: its tentacles swing the same way with every step
	constexpr float StepCalm = 0.55f;       // ...so this much of that is left out where they move by themselves

	int32 bTentaclesSwing = 1;
	FAutoConsoleVariableRef TentaclesSwing(TEXT("grifinik.Tentacles"), bTentaclesSwing,
		TEXT("1: the monster's tentacles move by themselves. 0: only as in its animations."));

	UGrifinikStoryAnim* StoryAnim(const USkeletalMeshComponent* Body)
	{
		return Body ? Cast<UGrifinikStoryAnim>(Body->GetAnimInstance()) : nullptr;
	}

	/** The mannequin's mesh looks along its own +Y, its actor along +X. */
	float YawInMesh(const FVector& Dir)
	{
		return FMath::RadiansToDegrees(FMath::Atan2(-Dir.X, Dir.Y));
	}
}

// ------------------------------------------------------------------------------------------------ the pose

void FGrifinikStoryProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	const UGrifinikStoryAnim* Story = CastChecked<UGrifinikStoryAnim>(InAnimInstance);
	Playing.Reset();
	for (const FGrifinikTrack& T : Story->Tracks)
	{
		if (T.Anim)
		{
			Playing.Add({T.Anim.Get(), T.Time, FMath::SmoothStep(0.0f, 1.0f, T.Alpha), T.bLoop});
		}
	}
	LookYaw = Story->LookYaw;
	LookPitch = Story->LookPitch;
	if (Story->Loose >= 0.0f)
	{
		if (!Tentacles)
		{
			Tentacles = MakeShared<FGrifinikTentacles>();
		}
		float Steps = 0.0f;
		for (const FPlaying& P : Playing)      // (each one covers those below it)
		{
			Steps = FMath::Lerp(Steps, P.bLoop && P.Anim->GetPlayLength() < StepLoop ? 1.0f : 0.0f, &P == &Playing[0] ? 1.0f : P.Weight);
		}
		Tentacles->Tell(GetComponentTransform(), DeltaSeconds, bTentaclesSwing ? FMath::SmoothStep(0.0f, 1.0f, Story->Loose) : 0.0f, StepCalm * Steps);
	}
}

bool FGrifinikStoryProxy::Evaluate(FPoseContext& Output)
{
	if (Playing.Num() == 0)
	{
		Output.ResetToRefPose();
		return true;
	}
	for (int32 i = 0; i < Playing.Num(); ++i)
	{
		const FPlaying& P = Playing[i];
		const UAnimSequence* Sequence = Cast<UAnimSequence>(P.Anim);
		const FAnimExtractContext Extract(P.Time, Sequence && Sequence->bEnableRootMotion, {}, P.bLoop);
		if (i == 0)
		{
			FAnimationPoseData Pose(Output);
			P.Anim->GetAnimationPose(Pose, Extract);
		}
		else
		{
			FPoseContext Next(Output);
			FAnimationPoseData Pose(Output), NextPose(Next);
			P.Anim->GetAnimationPose(NextPose, Extract);
			FAnimationRuntime::BlendTwoPosesTogetherInPlace(Pose, NextPose, 1.0f - P.Weight);
		}
	}
	Output.Pose.NormalizeRotations();

	if (FMath::Abs(LookYaw) > 0.1f || FMath::Abs(LookPitch) > 0.1f)
	{
		const float Chest = FMath::Clamp(LookYaw * ChestShare, -ChestMax, ChestMax);
		const float Head = FMath::Clamp(LookYaw - Chest, -HeadMax, HeadMax);
		auto Turn = [](float Yaw) { return FQuat(FVector::UpVector, FMath::DegreesToRadians(Yaw)); };
		for (const TCHAR* Bone : {TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05")})
		{
			TurnBone(Output, Bone, Turn(Chest / 3.0f));
		}
		// up and down round the axis across the direction the head looks by then
		const FVector Ahead = Turn(Chest + Head).RotateVector(FVector::RightVector);
		const FVector Across = FVector::CrossProduct(Ahead, FVector::UpVector);
		const TPair<const TCHAR*, float> Neck[] = {{TEXT("neck_01"), 0.25f}, {TEXT("neck_02"), 0.25f}, {TEXT("head"), 0.5f}};
		for (const TPair<const TCHAR*, float>& N : Neck)
		{
			TurnBone(Output, N.Key, FQuat(Across, FMath::DegreesToRadians(LookPitch * N.Value)) * Turn(Head * N.Value));
		}
	}
	if (Tentacles)
	{
		Tentacles->Swing(Output.Pose);
	}
	return true;
}

void FGrifinikStoryProxy::TurnBone(FPoseContext& Output, const TCHAR* Bone, const FQuat& Turn) const
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const int32 Index = Bones.GetPoseBoneIndexForBoneName(FName(Bone));
	if (Index == INDEX_NONE)
	{
		return;
	}
	const FCompactPoseBoneIndex Me = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	if (!Me.IsValid())
	{
		return;
	}
	// the parent's rotation in the mesh: the turn is meant in the mesh's axes, the pose keeps it against the parent
	FQuat Parent = FQuat::Identity;
	for (FCompactPoseBoneIndex B = Bones.GetParentBoneIndex(Me); B.IsValid(); B = Bones.GetParentBoneIndex(B))
	{
		Parent = Output.Pose[B].GetRotation() * Parent;
	}
	FTransform& Local = Output.Pose[Me];
	Local.SetRotation((Parent.Inverse() * Turn * Parent * Local.GetRotation()).GetNormalized());
}

// ------------------------------------------------------------------------------------------------ the instance

FAnimInstanceProxy* UGrifinikStoryAnim::CreateAnimInstanceProxy()
{
	return new FGrifinikStoryProxy(this);
}

void UGrifinikStoryAnim::Play(UAnimSequenceBase* Anim, bool bLoop, float Fade)
{
	if (!Anim || (Tracks.Num() > 0 && Tracks.Last().Anim == Anim && Tracks.Last().bLoop == bLoop && bLoop))
	{
		return;
	}
	FGrifinikTrack T;
	T.Anim = Anim;
	T.bLoop = bLoop;
	T.Fade = Fade;
	T.Alpha = (Tracks.Num() == 0 || Fade <= 0.0f) ? 1.0f : 0.0f;
	Tracks.Add(T);
	if (Tracks.Num() > 4)
	{
		Tracks.RemoveAt(0);
	}
}

void UGrifinikStoryAnim::PlayInStep(UAnimSequenceBase* Anim, float Fade)
{
	if (Tracks.Num() == 0 || !Anim || Tracks.Last().Anim == Anim)
	{
		return;
	}
	const auto Time = Tracks.Last().Time;
	const auto Rate = Tracks.Last().Rate;
	Play(Anim, true, Fade);
	Tracks.Last().Time = Time;
	Tracks.Last().Rate = Rate;
}

void UGrifinikStoryAnim::SetRate(float Rate)
{
	if (Tracks.Num() > 0)
	{
		Tracks.Last().Rate = Rate;
	}
}

void UGrifinikStoryAnim::Skip(float Seconds)
{
	if (Tracks.Num() > 0 && Tracks.Last().Anim)
	{
		Tracks.Last().Time = FMath::Fmod(Tracks.Last().Time + Seconds, double(Tracks.Last().Anim->GetPlayLength()));
	}
}

void UGrifinikStoryAnim::HoldAt(double Seconds)
{
	if (Tracks.Num() > 0)
	{
		Tracks.Last().Rate = 0.0f;
		Tracks.Last().Time = Seconds;
	}
}

UAnimSequenceBase* UGrifinikStoryAnim::GetAnimationAsset() const
{
	return Tracks.Num() > 0 ? Tracks.Last().Anim.Get() : nullptr;
}

void UGrifinikStoryAnim::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	int32 Full = 0;
	for (int32 i = 0; i < Tracks.Num(); ++i)
	{
		FGrifinikTrack& T = Tracks[i];
		const double Length = T.Anim ? T.Anim->GetPlayLength() : 0.0;
		T.Time += DeltaSeconds * T.Rate;
		T.Time = T.bLoop && Length > 0.0 ? FMath::Fmod(T.Time, Length) : FMath::Clamp(T.Time, 0.0, Length);
		T.Alpha = T.Fade > 0.0f ? FMath::Min(1.0f, T.Alpha + DeltaSeconds / T.Fade) : 1.0f;
		if (T.Alpha >= 1.0f)
		{
			Full = i;   // everything below this one is covered
		}
	}
	if (Full > 0)
	{
		Tracks.RemoveAt(0, Full);
	}

	if (Loose >= 0.0f)
	{
		Loose = FMath::FInterpConstantTo(Loose, LooseWant, DeltaSeconds, LooseRate);
	}

	float WantYaw = 0.0f, WantPitch = 0.0f;
	const USkeletalMeshComponent* Body = GetSkelMeshComponent();
	if (Body && LookTarget.IsValid())
	{
		const FVector Eyes = UGrifinikStoryLibrary::EyesOf(LookTarget.Get());
		const FVector Dir = Body->GetComponentTransform().InverseTransformVectorNoScale(Eyes - Body->GetSocketLocation(TEXT("head")));
		WantYaw = YawInMesh(Dir);
		// straight behind: stay on the shoulder they already look over
		if (FMath::Abs(WantYaw) > 140.0f && LookYaw * WantYaw < 0.0f)
		{
			WantYaw = -WantYaw;
		}
		WantYaw = FMath::Clamp(WantYaw, -(HeadMax + ChestMax), HeadMax + ChestMax);
		WantPitch = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Dir.Z, Dir.Size2D())), -40.0, 30.0);
	}
	if (DeltaSeconds > 0.0f)
	{
		FMath::CriticallyDampedSmoothing(LookYaw, LookYawRate, WantYaw, 0.0f, DeltaSeconds, LookSmooth);
		FMath::CriticallyDampedSmoothing(LookPitch, LookPitchRate, WantPitch, 0.0f, DeltaSeconds, LookSmooth);
	}
}

void UGrifinikStoryAnim::OwnerMoved(USceneComponent* Root, EUpdateTransformFlags, ETeleportType)
{
	USkeletalMeshComponent* Body = GetSkelMeshComponent();
	if (bHasBodyYaw && Root && Body && Body != Root && !Body->IsSimulatingPhysics())
	{
		// (written directly: the root has turned but its children have not been moved yet - they are right after this - so
		// for SetRelativeRotation the body would still point the right way, and it would do nothing)
		Body->SetRelativeRotation_Direct(FRotator(0.0f, FRotator::NormalizeAxis(BodyYaw - Root->GetComponentRotation().Yaw) - 90.0f, 0.0f));
	}
}

// ------------------------------------------------------------------------------------------------ for the Blueprints

void UGrifinikStoryLibrary::PlaySmooth(USkeletalMeshComponent* Body, UAnimSequenceBase* Anim, bool bLoop, float Fade)
{
	if (!Body || !Anim)
	{
		return;
	}
	UGrifinikStoryAnim* Story = StoryAnim(Body);
	if (!Story)
	{
		Body->SetAnimInstanceClass(UGrifinikStoryAnim::StaticClass());
		Story = StoryAnim(Body);
		WearOnBack(Body->GetOwner(), Body);
	}
	if (Story)
	{
		Story->Play(Anim, bLoop, Fade);
	}
}

void UGrifinikStoryLibrary::PlayInStep(USkeletalMeshComponent* Body, UAnimSequenceBase* Anim, float Fade)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Body))
	{
		Story->PlayInStep(Anim, Fade);
	}
}

void UGrifinikStoryLibrary::SetSmoothRate(USkeletalMeshComponent* Body, float Rate)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Body))
	{
		Story->SetRate(Rate);
	}
}

void UGrifinikStoryLibrary::LoosenTentacles(USkeletalMeshComponent* Body, float Amount, float Seconds)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Body))
	{
		Story->LooseWant = FMath::Clamp(Amount, 0.0f, 1.0f);
		Story->Loose = Story->Loose < 0.0f || Seconds <= 0.0f ? Story->LooseWant : Story->Loose;
		Story->LooseRate = FMath::Abs(Story->LooseWant - Story->Loose) / FMath::Max(Seconds, 0.01f);
	}
}

void UGrifinikStoryLibrary::LookAtActor(USkeletalMeshComponent* Body, AActor* Target)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Body))
	{
		Story->LookTarget = Target;
	}
}

float UGrifinikStoryLibrary::TurnBody(USkeletalMeshComponent* Body, float MaxRate)
{
	UGrifinikStoryAnim* Story = StoryAnim(Body);
	const AActor* Owner = Body ? Body->GetOwner() : nullptr;
	const UWorld* World = Body ? Body->GetWorld() : nullptr;
	if (!Story || !Owner || !World || Body->IsSimulatingPhysics())
	{
		return 0.0f;
	}
	if (!Story->bHasBodyYaw && Owner->GetRootComponent())
	{
		Owner->GetRootComponent()->TransformUpdated.AddUObject(Story, &UGrifinikStoryAnim::OwnerMoved);
	}
	const float Dt = World->GetDeltaSeconds();
	const float Want = Owner->GetActorRotation().Yaw;
	const FVector Place = Owner->GetActorLocation();
	// the first time, while nobody can see them, and after a jump to another place: at once
	if (!Story->bHasBodyYaw || Owner->IsHidden() || FVector::Dist(Place, Story->LastPlace) > 150.0f + 1000.0f * Dt)
	{
		Story->bHasBodyYaw = true;
		Story->BodyYaw = Want;
		Story->BodyRate = 0.0f;
	}
	Story->LastPlace = Place;
	const float Left = FMath::FindDeltaAngleDegrees(Story->BodyYaw, Want);
	const float WantRate = FMath::Clamp(Left * 5.0f, -MaxRate, MaxRate);
	Story->BodyRate = FMath::FInterpConstantTo(Story->BodyRate, WantRate, Dt, 700.0f);
	const float Step = FMath::Clamp(Story->BodyRate * Dt, -FMath::Abs(Left), FMath::Abs(Left));
	Story->BodyYaw = FRotator::NormalizeAxis(Story->BodyYaw + Step);
	Body->SetRelativeRotation(FRotator(0.0f, FRotator::NormalizeAxis(Story->BodyYaw - Want) - 90.0f, 0.0f));
	return FMath::Abs(FMath::FindDeltaAngleDegrees(Story->BodyYaw, Want));
}

float UGrifinikStoryLibrary::BodyTurnLeft(const USkeletalMeshComponent* Body)
{
	const UGrifinikStoryAnim* Story = StoryAnim(Body);
	return Story && Story->bHasBodyYaw && Body->GetOwner()
		? FMath::Abs(FMath::FindDeltaAngleDegrees(Story->BodyYaw, Body->GetOwner()->GetActorRotation().Yaw)) : 0.0f;
}

bool UGrifinikStoryLibrary::FallMeetsWall(const USkeletalMeshComponent* Body)
{
	const AActor* Who = Body ? Body->GetOwner() : nullptr;
	if (!Who || !Body->GetWorld() || Body->IsSimulatingPhysics())
	{
		return false;
	}
	// how much room each part needs in front of a wall (cm); the hands and feet may touch it
	static const TPair<FName, float> Parts[] = {{TEXT("pelvis"), 40.0f}, {TEXT("spine_05"), 35.0f}, {TEXT("head"), 25.0f},
		{TEXT("hand_l"), 5.0f}, {TEXT("hand_r"), 5.0f}, {TEXT("foot_l"), 5.0f}, {TEXT("foot_r"), 5.0f}};
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(FallMeetsWall), false, Who);
	const FCollisionObjectQueryParams Walls(ECC_WorldStatic);
	const FVector Stood = Who->GetActorLocation();   // where he stood is free
	for (const TPair<FName, float>& Part : Parts)
	{
		FVector To = Body->GetSocketLocation(Part.Key);
		To.Z = FMath::Max(To.Z, Stood.Z - 60.0);     // not along the floor
		const FVector From(Stood.X, Stood.Y, To.Z);
		FHitResult Hit;
		if (Body->GetWorld()->LineTraceSingleByObjectType(Hit, From, To + (To - From).GetSafeNormal() * Part.Value, Walls, Params))
		{
			return true;
		}
	}
	return false;
}

void UGrifinikStoryLibrary::SeatIn(AActor* Who, const AActor* Vehicle, FVector Place, float Yaw)
{
	if (Who && Vehicle)
	{
		const FTransform At = Vehicle->GetActorTransform();
		Who->SetActorLocationAndRotation(At.TransformPosition(Place), At.GetRotation() * FRotator(0.0f, Yaw, 0.0f).Quaternion(),
			false, nullptr, ETeleportType::TeleportPhysics);
	}
}

void UGrifinikStoryLibrary::SkipAhead(USkeletalMeshComponent* Body, float Seconds)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Body))
	{
		Story->Skip(Seconds);
	}
}

void UGrifinikStoryLibrary::HideCarried(AActor* Who, bool bHide)
{
	TArray<AActor*> Carried;
	if (Who)
	{
		Who->GetAttachedActors(Carried);
	}
	for (AActor* Thing : Carried)
	{
		if (Cast<AStaticMeshActor>(Thing))
		{
			Thing->SetActorHiddenInGame(bHide);
		}
	}
}

void UGrifinikStoryLibrary::WearOnBack(AActor* Who, USkeletalMeshComponent* Body)
{
	TArray<AActor*> Carried;
	if (Who && Body && Body->GetAnimInstance())
	{
		Who->GetAttachedActors(Carried);
	}
	Carried.RemoveAll([](const AActor* Thing)
	{
		const AStaticMeshActor* Part = Cast<AStaticMeshActor>(Thing);
		const UStaticMesh* Mesh = Part ? Part->GetStaticMeshComponent()->GetStaticMesh() : nullptr;
		return !Mesh || (Mesh->GetFName() != TEXT("SM_Rifle_Slung") && Mesh->GetFName() != TEXT("SM_Rifle_Sling"));
	});
	const UAnimSequence* Idle = Carried.Num() > 0 ? LoadObject<UAnimSequence>(nullptr, FittedPose) : nullptr;
	const FBoneContainer* Bones = Idle ? &Body->GetAnimInstance()->GetRequiredBones() : nullptr;
	if (!Bones || !Bones->IsValid())
	{
		return;
	}
	const int32 Index = Bones->GetPoseBoneIndexForBoneName(BackBone);
	const FCompactPoseBoneIndex Back = Index != INDEX_NONE ? Bones->MakeCompactPoseIndex(FMeshPoseBoneIndex(Index)) : FCompactPoseBoneIndex(INDEX_NONE);
	if (!Back.IsValid())
	{
		return;
	}
	// where the bone is in the pose the rifle was fitted in (worked out from the animation, not from how they stand now)
	FTransform Bone;
	{
		FMemMark Mark(FMemStack::Get());
		FCompactPose Pose;
		FBlendedCurve Curve;
		UE::Anim::FStackAttributeContainer Attributes;
		Pose.SetBoneContainer(Bones);
		Curve.InitFrom(*Bones);
		Pose.ResetToRefPose();
		FAnimationPoseData Data(Pose, Curve, Attributes);
		Idle->GetAnimationPose(Data, FAnimExtractContext(0.0, false));
		FCSPose<FCompactPose> InMesh;
		InMesh.InitPose(MoveTemp(Pose));
		Bone = InMesh.GetComponentSpaceTransform(Back);
	}
	for (AActor* Thing : Carried)
	{
		const bool bRifle = Cast<AStaticMeshActor>(Thing)->GetStaticMeshComponent()->GetStaticMesh()->GetFName() == TEXT("SM_Rifle_Slung");
		const FTransform Fitted(FRotator(FittedPitch, 0.0, 180.0), FittedAt + FVector(0.0, bRifle ? RifleCloser : 0.0, 0.0));
		const FTransform OnBone = Fitted.GetRelativeTransform(Bone);
		Thing->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, BackBone);
		Thing->SetActorRelativeTransform(OnBone);              // (as big as their body: it is a part of it now)
	}
}

FRotator UGrifinikStoryLibrary::AimBreath(const UObject* WorldContextObject, double Size, double DeltaSeconds)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World || Size <= 0.0)
	{
		return FRotator::ZeroRotator;
	}
	const auto At = [Size](double T)
	{
		return FRotator(Size * FMath::Sin(T * UE_DOUBLE_TWO_PI / 3.5), 0.6 * Size * FMath::Sin(T * UE_DOUBLE_TWO_PI / 5.9 + 1.0), 0.0);
	};
	const double Now = World->GetTimeSeconds();
	return At(Now) - At(Now - DeltaSeconds);
}

float UGrifinikStoryLibrary::GetLookYaw(const USkeletalMeshComponent* Body)
{
	const UGrifinikStoryAnim* Story = StoryAnim(Body);
	return Story ? Story->LookYaw : 0.0f;
}

FVector UGrifinikStoryLibrary::EyesOf(const AActor* Actor)
{
	if (!Actor)
	{
		return FVector::ZeroVector;
	}
	if (const APawn* Pawn = Cast<APawn>(Actor))
	{
		if (const UCameraComponent* Camera = Pawn->FindComponentByClass<UCameraComponent>())
		{
			return Camera->GetComponentLocation();
		}
	}
	if (const USkeletalMeshComponent* Body = Actor->FindComponentByClass<USkeletalMeshComponent>())
	{
		if (Body->GetSkeletalMeshAsset() && Body->DoesSocketExist(TEXT("head")))
		{
			return Body->GetSocketLocation(TEXT("head")) + FVector(0.0, 0.0, 8.0);
		}
	}
	return Actor->GetActorLocation() + FVector(0.0, 0.0, 60.0);
}
