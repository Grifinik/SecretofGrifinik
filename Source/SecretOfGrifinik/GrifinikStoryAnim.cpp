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
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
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

	// what hands do while somebody talks: the animation, and which hands it moves
	struct FHands { const TCHAR* Name; bool bLeft, bRight; };
	const FHands AllHands[] = {{TEXT("A_Talk_Open"), false, true}, {TEXT("A_Talk_Beat"), false, true}, {TEXT("A_Talk_Sweep"), false, true},
		{TEXT("A_Talk_Both"), true, true}, {TEXT("A_Talk_Open_L"), true, false}, {TEXT("A_Talk_Beat_L"), true, false},
		{TEXT("A_Talk_Hand"), true, true}};
	constexpr int32 HandOnShoulder = 6;                    // the last one is no gesture: the back moves too, and it stays (talk.py)
	constexpr double HandThere = 1.0, HandBreathes = 0.5;  // he lies there from this second on, and breathes until so much later
	constexpr double HandReach = 98.0;                     // he has to stand so close (cm, from middle to middle)
	// his wrist from the joint of your shoulder: before it (toward him), above it, toward your neck (cm): then the palm lies on top
	constexpr double WristBefore = 8.5, WristAbove = 10.5, WristInward = 2.0;
	constexpr double WristMoves = 45.0;                    // the animation brings the hand near, the arm does no more than this by itself
	// his arm alone is too short for it: he bends and turns toward you, and his shoulder goes ahead (degrees); together they bring the hand so far (cm)
	constexpr double LeanDown = 8.0, LeanTurn = 30.0, LeanShoulder = 18.0, LeanBrings = 22.0, LeanMost = 1.6;
	constexpr float HandsIn = 0.3f, HandsOut = 0.45f;      // a gesture fades in and out (s)
	constexpr float GlanceSmooth = 0.3f;                   // a look around is softer than a look at somebody (s)

	// who doesn't stand like everybody (ArtSource/Anims/scripts/stand.py), found by the name of the model. The arms stay like that while they
	// take a step or walk; an arm that comes from behind the back keeps away from the hip meanwhile (degrees)
	struct FOwnWay { const TCHAR* Who; const TCHAR* Anim; bool bBehindBack; };
	const FOwnWay OwnWays[] = {{TEXT("Girl"), TEXT("A_Girl_Idle"), false}, {TEXT("General"), TEXT("A_General_Idle"), true}};
	constexpr float ArmsPerSecond = 3.0f, AwayFromHip = 24.0f;
	constexpr float BackHandsIn = 0.45f, BackHandsOut = 0.7f;    // (from behind the back a gesture needs a little longer, and it comes less often)

	/** What somebody does decides what his hands are free for. */
	enum class EHandsFree : uint8 { No, Left, Both };

	EHandsFree HandsFree(const UAnimSequenceBase* Anim)
	{
		const FString Name = Anim ? Anim->GetName() : FString();
		if (Name == TEXT("MM_Idle") || Name == TEXT("A_Step") || Name.StartsWith(TEXT("MF_Unarmed_Walk"))
			|| Name == OwnWays[0].Anim || Name == OwnWays[1].Anim)
		{
			return EHandsFree::Both;
		}
		return Name.StartsWith(TEXT("A_Rifle_Calm")) ? EHandsFree::Left : EHandsFree::No;      // (the right hand holds the rifle)
	}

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
	Tilt = Story->Tilt;
	Breath = Story->Breath;
	bBehindBack = Story->bBehindBack;
	HandGoal = Story->HandGoal;
	HandPull = Story->HandPull;
	Gesture = {nullptr, 0.0, 0.0f, false};
	if (Story->Hands.IsValidIndex(Story->GestureNow) && Story->GestureWeight > 0.0f)
	{
		Gesture = {Story->Hands[Story->GestureNow].Get(), Story->GestureTime, Story->GestureWeight, false};
		bGestureLeft = AllHands[Story->GestureNow].bLeft;
		bGestureRight = AllHands[Story->GestureNow].bRight;
		bGestureBack = Story->GestureNow == HandOnShoulder;
	}
	Arms = {Story->OwnWay.Get(), Story->OwnTime, Story->OwnWay ? FMath::SmoothStep(0.0f, 1.0f, Story->OwnArms) : 0.0f, true};
	const auto Halfway = [](float W) { return 4.0f * W * (1.0f - W); };
	const float Mine = bBehindBack ? Halfway(Arms.Weight) : 0.0f, Said = bBehindBack && Gesture.Anim ? Halfway(Gesture.Weight) * Arms.Weight : 0.0f;
	AwayLeft = AwayFromHip * FMath::Max(Mine, bGestureLeft ? Said : 0.0f);
	AwayRight = AwayFromHip * FMath::Max(Mine, bGestureRight ? Said : 0.0f);
}

/** The gesture lies over the arms only (the hand on your shoulder: over everything above the hips): the rest goes on as it was. */
void FGrifinikStoryProxy::LayOver(FPoseContext& Output, const FPlaying& What, bool bLeft, bool bRight, bool bBack) const
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	FPoseContext Over(Output);
	FAnimationPoseData Data(Over);
	What.Anim->GetAnimationPose(Data, FAnimExtractContext(What.Time, false, {}, What.bLoop));
	Over.Pose.NormalizeRotations();
	const auto Find = [&Bones](const TCHAR* Name)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(FName(Name));
		return Index != INDEX_NONE ? Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index)) : FCompactPoseBoneIndex(INDEX_NONE);
	};
	const FCompactPoseBoneIndex Left = Find(TEXT("clavicle_l")), Right = Find(TEXT("clavicle_r")), Back = Find(TEXT("spine_01"));
	TArray<bool, TInlineAllocator<256>> Arm;
	Arm.SetNumZeroed(Output.Pose.GetNumBones());
	for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
	{
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		const bool bArm = (Parent.IsValid() && Arm[Parent.GetInt()]) || (bLeft && Bone == Left) || (bRight && Bone == Right)
			|| (bBack && Bone == Back);
		Arm[Bone.GetInt()] = bArm;
		if (bArm)
		{
			FTransform& Mine = Output.Pose[Bone];
			Mine.SetRotation(FQuat::Slerp(Mine.GetRotation(), Over.Pose[Bone].GetRotation(), What.Weight).GetNormalized());
		}
	}
}

/** His right arm puts the hand exactly where the shoulder is (two bones, the elbow stays on its side, the hand keeps its turn). */
void FGrifinikStoryProxy::ReachOut(FPoseContext& Output) const
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	FQuat Held = FQuat::Identity;                          // how the last one of them is turned in the mesh
	const auto Place = [&](const TCHAR* Name, FVector& At)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(FName(Name));
		const FCompactPoseBoneIndex Me = Index != INDEX_NONE ? Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index)) : FCompactPoseBoneIndex(INDEX_NONE);
		if (!Me.IsValid())
		{
			return false;
		}
		FTransform InMesh = Output.Pose[Me];
		for (FCompactPoseBoneIndex B = Bones.GetParentBoneIndex(Me); B.IsValid(); B = Bones.GetParentBoneIndex(B))
		{
			InMesh = InMesh * Output.Pose[B];
		}
		At = InMesh.GetLocation();
		Held = InMesh.GetRotation();
		return true;
	};
	FVector Shoulder, Elbow, Wrist;
	if (!Place(TEXT("upperarm_r"), Shoulder) || !Place(TEXT("lowerarm_r"), Elbow) || !Place(TEXT("hand_r"), Wrist))
	{
		return;
	}
	const FQuat HandWas = Held;
	const FVector Goal = Wrist + (HandGoal - Wrist).GetClampedToMaxSize(WristMoves) * HandPull;
	double Lean = 0.0;
	for (int32 Try = 0; Try < 4 && Lean < LeanMost; ++Try)
	{
		const double Missing = FVector::Dist(Shoulder, Goal) - (FVector::Dist(Shoulder, Elbow) + FVector::Dist(Elbow, Wrist)) * 0.96;
		if (Missing < 0.5)
		{
			break;
		}
		const double More = FMath::Min(Missing / LeanBrings, LeanMost - Lean);
		Lean += More;
		// (the mesh: +X is his left, +Y ahead)
		const FQuat Down(FVector::ForwardVector, FMath::DegreesToRadians(-LeanDown * More * 0.5)), Round(FVector::UpVector, FMath::DegreesToRadians(-LeanTurn * More / 3.0));
		TurnBone(Output, TEXT("spine_01"), Down);
		TurnBone(Output, TEXT("spine_02"), Round * Down);
		TurnBone(Output, TEXT("spine_03"), Round);
		TurnBone(Output, TEXT("spine_04"), Round);
		TurnBone(Output, TEXT("neck_01"), (Round * Round * Round * Down * Down).Inverse());          // (his eyes stay on you)
		TurnBone(Output, TEXT("clavicle_r"), FQuat(FVector::UpVector, FMath::DegreesToRadians(-LeanShoulder * More)));
		Place(TEXT("upperarm_r"), Shoulder);
		Place(TEXT("lowerarm_r"), Elbow);
		Place(TEXT("hand_r"), Wrist);
	}
	const double Upper = FVector::Dist(Shoulder, Elbow), Lower = FVector::Dist(Elbow, Wrist);
	const FVector Way = (Goal - Shoulder).GetSafeNormal();
	const double Far = FMath::Clamp(FVector::Dist(Shoulder, Goal), FMath::Abs(Upper - Lower) + 1.0, (Upper + Lower) * 0.995);
	const FVector Side = FVector::VectorPlaneProject(Elbow - Shoulder, Way).GetSafeNormal();
	if (Way.IsNearlyZero() || Side.IsNearlyZero() || Upper < 1.0 || Lower < 1.0)
	{
		return;
	}
	const double Along = FMath::Clamp((Upper * Upper + Far * Far - Lower * Lower) / (2.0 * Far), -Upper, Upper);
	const FVector Bend = Shoulder + Way * Along + Side * FMath::Sqrt(FMath::Max(Upper * Upper - Along * Along, 0.0));
	const FQuat First = FQuat::FindBetweenVectors(Elbow - Shoulder, Bend - Shoulder);
	const FQuat Second = FQuat::FindBetweenVectors(First.RotateVector(Wrist - Elbow), Shoulder + Way * Far - Bend);
	TurnBone(Output, TEXT("upperarm_r"), First);
	TurnBone(Output, TEXT("lowerarm_r"), Second);
	Place(TEXT("hand_r"), Wrist);
	TurnBone(Output, TEXT("hand_r"), HandWas * Held.Inverse());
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
	if (Arms.Anim && Arms.Weight > 0.0f)
	{
		LayOver(Output, Arms, true, true, false);
	}
	if (Gesture.Anim)
	{
		LayOver(Output, Gesture, bGestureLeft, bGestureRight, bGestureBack);
	}
	if (AwayLeft > 0.1f || AwayRight > 0.1f)
	{
		TurnBone(Output, TEXT("upperarm_l"), FQuat(FVector::RightVector, FMath::DegreesToRadians(-AwayLeft)));
		TurnBone(Output, TEXT("upperarm_r"), FQuat(FVector::RightVector, FMath::DegreesToRadians(AwayRight)));
	}
	if (!Breath.IsNearlyZero(0.02))
	{
		const auto Turn = [](const FVector& Axis, double Degrees) { return FQuat(Axis, FMath::DegreesToRadians(Degrees)); };
		TurnBone(Output, TEXT("spine_01"), Turn(FVector::RightVector, Breath.Y) * Turn(FVector::UpVector, Breath.Z));
		TurnBone(Output, TEXT("spine_04"), Turn(FVector::ForwardVector, Breath.X));
	}

	if (FMath::Abs(LookYaw) > 0.1f || FMath::Abs(LookPitch) > 0.1f || FMath::Abs(Tilt) > 0.1f)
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
			TurnBone(Output, N.Key, FQuat(Ahead, FMath::DegreesToRadians(Tilt * N.Value)) * FQuat(Across, FMath::DegreesToRadians(LookPitch * N.Value))
				* Turn(Head * N.Value));
		}
	}
	if (Tentacles)
	{
		Tentacles->Swing(Output.Pose);
	}
	if (HandPull > 0.0f)
	{
		ReachOut(Output);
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
	if (Anim && Anim->GetFName() == TEXT("MM_Idle") && !HandFor.IsValid())       // (the hand on your shoulder was made for the common way)
	{
		FindOwnWay();
		Anim = OwnWay ? OwnWay.Get() : Anim;
	}
	if (!Anim || (Tracks.Num() > 0 && Tracks.Last().Anim == Anim && Tracks.Last().bLoop == bLoop && bLoop))
	{
		return;
	}
	FGrifinikTrack T;
	T.Anim = Anim;
	T.bLoop = bLoop;
	T.Fade = Fade;
	T.Alpha = (Tracks.Num() == 0 || Fade <= 0.0f) ? 1.0f : 0.0f;
	if (bLoop && Anim->GetName().Contains(TEXT("Idle")))
	{
		T.Time = FMath::FRand() * Anim->GetPlayLength();      // (a row of people who breathe in step looks like a row of dolls)
	}
	Tracks.Add(T);
	if (Tracks.Num() > 4)
	{
		Tracks.RemoveAt(0);
	}
}

void UGrifinikStoryAnim::FindOwnWay()
{
	const USkeletalMeshComponent* Body = GetSkelMeshComponent();
	if (bOwnWaySought || !Body || !Body->GetSkeletalMeshAsset())
	{
		return;
	}
	bOwnWaySought = true;
	const FString Mesh = Body->GetSkeletalMeshAsset()->GetName();
	for (const FOwnWay& W : OwnWays)
	{
		if (Mesh.Contains(W.Who))
		{
			OwnWay = LoadObject<UAnimSequenceBase>(nullptr, *FString::Printf(TEXT("/Game/Characters/Anims/%s.%s"), W.Anim, W.Anim), nullptr, LOAD_NoWarn);
			bBehindBack = W.bBehindBack;
		}
	}
}

/** The arms of one's own way to stand go on while one takes a step or walks. */
void UGrifinikStoryAnim::MoveOwnArms(float DeltaSeconds)
{
	const UAnimSequenceBase* Top = GetAnimationAsset();
	if (!OwnWay || !Top)
	{
		return;
	}
	OwnTime += DeltaSeconds;
	for (const FGrifinikTrack& T : Tracks)
	{
		OwnTime = T.Anim == OwnWay ? T.Time : OwnTime;
	}
	OwnTime = FMath::Fmod(OwnTime, FMath::Max(0.1, double(OwnWay->GetPlayLength())));
	const FString Name = Top->GetName();
	const bool bKeeps = !HandFor.IsValid() && GestureNow != HandOnShoulder
		&& (Top == OwnWay.Get() || Name == TEXT("A_Step") || Name.StartsWith(TEXT("MF_Unarmed_Walk")));
	OwnArms = FMath::FInterpConstantTo(OwnArms, bKeeps ? 1.0f : 0.0f, DeltaSeconds, ArmsPerSecond);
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

	Live(DeltaSeconds);
	MoveOwnArms(DeltaSeconds);

	const USkeletalMeshComponent* Body = GetSkelMeshComponent();
	const bool bListens = !LookTarget.IsValid() && Speaker.IsValid() && Clock > ListenFrom && Clock < ListenTill && IsIdle();
	const AActor* At = bListens ? Speaker.Get() : LookTarget.Get();
	float WantYaw = At ? 0.0f : float(Glance.X), WantPitch = At ? 0.0f : float(Glance.Y);
	if (Body && At)
	{
		const FVector Eyes = UGrifinikStoryLibrary::EyesOf(At);
		const FVector Dir = Body->GetComponentTransform().InverseTransformVectorNoScale(Eyes - Body->GetSocketLocation(TEXT("head")));
		WantYaw = YawInMesh(Dir);
		// straight behind: stay on the shoulder they already look over
		if (FMath::Abs(WantYaw) > 140.0f && LookYaw * WantYaw < 0.0f)
		{
			WantYaw = -WantYaw;
		}
		WantYaw = FMath::Clamp(WantYaw, -(HeadMax + ChestMax), HeadMax + ChestMax);
		WantPitch = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Dir.Z, Dir.Size2D())), -40.0, 30.0);
		WantYaw += float(Glance.X);                          // (who only faces a place, like the guards in the hall, looks around too)
		WantPitch += float(Glance.Y);
	}
	if (bListens && FMath::Abs(WantYaw) > 80.0f)
	{
		WantYaw = WantPitch = 0.0f;                          // (nobody twists his neck for that)
	}
	// who talks nods with the words, a little to the sides too
	const auto Wave = [this](double Speed) { return float(FMath::Sin((Clock + Luck.GetInitialSeed() % 97) * Speed)); };
	WantYaw += Talk * 3.0f * Wave(2.3);
	WantPitch += Talk * (2.2f * Wave(8.1) * (0.55f + 0.45f * Wave(1.9)) - 0.8f);
	Tilt = Talk * 3.0f * Wave(1.45);
	Breath = FVector(0.8 * Wave(1.75), 0.55 * Wave(0.61), 0.9 * Wave(0.43)) * Still;
	if (DeltaSeconds > 0.0f)
	{
		const float Smooth = LooksAtSomebody() ? LookSmooth : GlanceSmooth;
		FMath::CriticallyDampedSmoothing(LookYaw, LookYawRate, WantYaw, 0.0f, DeltaSeconds, Smooth);
		FMath::CriticallyDampedSmoothing(LookPitch, LookPitchRate, WantPitch, 0.0f, DeltaSeconds, Talk > 0.05f ? 0.07f : Smooth);
	}
	Sight.Tick(GetSkelMeshComponent(), Luck, DeltaSeconds, FVector2D(WantYaw - LookYaw, WantPitch - LookPitch), bListens || LooksAtSomebody());
}

bool UGrifinikStoryAnim::LooksAtSomebody() const
{
	return LookTarget.IsValid() && (LookTarget->IsA<APawn>() || LookTarget->FindComponentByClass<USkeletalMeshComponent>());
}

bool UGrifinikStoryAnim::IsIdle() const
{
	const UAnimSequenceBase* Anim = GetAnimationAsset();
	return Anim && (Anim == OwnWay.Get() || Anim->GetFName() == TEXT("MM_Idle") || Anim->GetFName() == TEXT("A_Rifle_Calm_Idle"));
}

void UGrifinikStoryAnim::LoadHands()
{
	if (Hands.Num() == 0)
	{
		for (const FHands& H : AllHands)
		{
			Hands.Add(LoadObject<UAnimSequenceBase>(nullptr, *FString::Printf(TEXT("/Game/Characters/Anims/%s.%s"), H.Name, H.Name), nullptr, LOAD_NoWarn));
		}
	}
}

void UGrifinikStoryAnim::LayHandOn(AActor* Whom)
{
	LoadHands();
	HandFor = Whom;
	if (Whom && OwnWay && GetAnimationAsset() == OwnWay.Get())
	{
		Play(LoadObject<UAnimSequenceBase>(nullptr, FittedPose), true, 0.5f);      // (the common way to stand: the arm was made for it)
	}
}

bool UGrifinikStoryAnim::IsHandOn() const
{
	return GestureNow == HandOnShoulder && GestureTime >= HandThere && GestureWeight > 0.95f;
}

void UGrifinikStoryAnim::Speak(float Seconds)
{
	LoadHands();
	TalkTill = Clock + FMath::Max(Seconds * 0.9f, 0.8f);
	NextGesture = FMath::Max(NextGesture, Clock + Luck.FRandRange(0.05f, 0.35f));
}

void UGrifinikStoryAnim::Listen(AActor* Who, float Delay, float Seconds)
{
	Speaker = Who;
	ListenFrom = Clock + Delay;
	ListenTill = ListenFrom + Seconds;
}

void UGrifinikStoryAnim::StartGesture(bool bLeftOnly)
{
	TArray<int32, TInlineAllocator<8>> Fit;
	for (int32 i = 0; i < Hands.Num(); ++i)
	{
		if (Hands[i] && i != GestureLast && i != HandOnShoulder && !(bLeftOnly && AllHands[i].bRight))
		{
			Fit.Add(i);
		}
	}
	if (Fit.Num() > 0)
	{
		GestureNow = GestureLast = Fit[Luck.RandHelper(Fit.Num())];
		GestureTime = 0.0;
		GestureRate = Luck.FRandRange(0.88f, 1.1f);
		++Gestures;
	}
}

/** What people do by themselves: look around while they wait, use their hands while they talk. */
void UGrifinikStoryAnim::Live(float DeltaSeconds)
{
	Clock += DeltaSeconds;
	const USkeletalMeshComponent* Body = GetSkelMeshComponent();
	if (!bKnowsHimself)
	{
		bKnowsHimself = true;
		const AActor* Owner = Body ? Body->GetOwner() : nullptr;
		const FString Mesh = Body && Body->GetSkeletalMeshAsset() ? Body->GetSkeletalMeshAsset()->GetName() : FString();
		Luck.Initialize(Owner ? int32(GetTypeHash(Owner->GetName()) & 0xffffff) : FMath::Rand());
		// the General's guards stand at attention, Grifinik and his soldiers stare, you are you
		Calm = Mesh.Contains(TEXT("Elite")) ? 0.3f : Mesh.Contains(TEXT("Grif")) || Cast<APawn>(Owner) ? 0.0f : 1.0f;
		NextGlance = Luck.FRandRange(0.5f, 6.0f);
	}

	if (Clock > GlanceTill && !Glance.IsZero())
	{
		Glance = FVector2D::ZeroVector;
	}
	if (Clock > NextGlance)
	{
		NextGlance = Clock + Luck.FRandRange(4.0f, 11.0f) / FMath::Max(Calm, 0.35f);
		if (Calm > 0.0f && !LooksAtSomebody() && IsIdle() && Clock > TalkTill)
		{
			const float Side = Luck.FRand() < 0.5f ? -1.0f : 1.0f;
			Glance = FVector2D(Side * Luck.FRandRange(14.0f, 52.0f), Luck.FRandRange(-12.0f, 5.0f)) * Calm;
			GlanceTill = Clock + Luck.FRandRange(1.1f, 3.6f);
			++Glances;
		}
	}
	if (!IsIdle() || LooksAtSomebody())
	{
		Glance = FVector2D::ZeroVector;
	}

	const UAnimSequenceBase* Top = GetAnimationAsset();
	const EHandsFree Free = HandsFree(Top);
	const bool bTalks = Clock < TalkTill;
	const bool bNods = bTalks && (Free != EHandsFree::No || (Top && Top->GetName().StartsWith(TEXT("A_Sit_"))));
	Talk = FMath::FInterpConstantTo(Talk, bNods ? 1.0f : 0.0f, DeltaSeconds, 3.0f);
	Still = FMath::FInterpConstantTo(Still, Top && Top->GetName().Contains(TEXT("Rifle")) && Top->GetName().Contains(TEXT("Idle")) ? 1.0f : 0.0f, DeltaSeconds, 2.0f);

	// the hand on your shoulder goes before everything else
	const bool bIdle = IsIdle();
	if (HandFor.IsValid() && bIdle && GestureNow != HandOnShoulder && Hands.IsValidIndex(HandOnShoulder) && Hands[HandOnShoulder] && Body && Body->GetOwner())
	{
		const FVector Way = HandFor->GetActorLocation() - Body->GetOwner()->GetActorLocation();
		const double Aside = FMath::Abs(FMath::FindDeltaAngleDegrees(Body->GetComponentRotation().Yaw + 90.0, Way.Rotation().Yaw));
		if (Way.Size2D() < HandReach && Aside < 12.0 && GestureWeight <= 0.0f)
		{
			GestureNow = HandOnShoulder;
			GestureTime = 0.0;
			GestureRate = 1.0f;
			HandSince = 0.0;
			FindShoulder();
		}
		NextGesture = FMath::Max(NextGesture, Clock + 0.3);          // (no other one begins now)
	}
	if (GestureNow == INDEX_NONE && bTalks && Free != EHandsFree::No && Clock > NextGesture && TalkTill - Clock > 0.9)
	{
		StartGesture(Free == EHandsFree::Left);
	}
	if (Hands.IsValidIndex(GestureNow))
	{
		const double Length = Hands[GestureNow]->GetPlayLength();
		if (GestureNow == HandOnShoulder && HandFor.IsValid() && bIdle && GestureTime >= HandThere)
		{
			HandSince += DeltaSeconds;
			GestureTime = HandThere + HandBreathes * (0.5 - 0.5 * FMath::Cos(HandSince * 1.5));
		}
		else
		{
			GestureTime += DeltaSeconds * GestureRate;
		}
		if (GestureNow == HandOnShoulder && !bIdle)
		{
			HandFor = nullptr;                                       // (he walks away: the hand comes back on its own way)
			GestureRate = 1.6f;
		}
		const bool bFromBack = bBehindBack && GestureNow != HandOnShoulder;
		const double In = bFromBack ? BackHandsIn : HandsIn, Out = bFromBack ? BackHandsOut : HandsOut;
		const float Shape = float(FMath::Min(FMath::SmoothStep(0.0, In, GestureTime), 1.0 - FMath::SmoothStep(Length - Out, Length, GestureTime)));
		const bool bMay = Free == EHandsFree::Both || GestureNow == HandOnShoulder || (Free == EHandsFree::Left && !AllHands[GestureNow].bRight);
		GestureWeight = bMay ? FMath::Min(Shape, GestureWeight + DeltaSeconds / 0.2f) : FMath::Max(0.0f, GestureWeight - DeltaSeconds / 0.2f);
		if (GestureTime >= Length || (!bMay && GestureWeight <= 0.0f))
		{
			GestureNow = INDEX_NONE;
			GestureWeight = 0.0f;
			NextGesture = Clock + (bBehindBack ? Luck.FRandRange(1.2f, 3.2f) : Luck.FRandRange(0.15f, 0.9f));
		}
	}
	HandPull = 0.0f;
	if (GestureNow == HandOnShoulder && Body && HandBody.IsValid())
	{
		const FTransform Mine = Body->GetComponentTransform();
		const FVector Joint = HandBody->GetSocketLocation(HandJoint);
		const FVector Neck = HandBody->GetSocketLocation(TEXT("neck_01"));
		HandGoal = Mine.InverseTransformPosition(Joint + (Mine.GetLocation() - Joint).GetSafeNormal2D() * WristBefore
			+ (Neck - Joint).GetSafeNormal2D() * WristInward + FVector(0.0, 0.0, WristAbove));
		HandPull = GestureWeight * float(FMath::SmoothStep(0.4, HandThere, GestureTime)
			* (1.0 - FMath::SmoothStep(HandThere + HandBreathes, HandThere + HandBreathes + 0.5, GestureTime)));
	}
}

/** Which shoulder it is: the one on his right; who stands sideways to him offers the nearer one. */
void UGrifinikStoryAnim::FindShoulder()
{
	HandBody = nullptr;
	TArray<USkeletalMeshComponent*> Theirs;
	HandFor->GetComponents(Theirs);
	double Best = TNumericLimits<double>::Max();
	for (USkeletalMeshComponent* One : Theirs)
	{
		for (const TCHAR* Joint : {TEXT("upperarm_l"), TEXT("upperarm_r")})
		{
			if (!One->IsVisible() || !One->DoesSocketExist(Joint))
			{
				continue;
			}
			const FVector At = GetSkelMeshComponent()->GetComponentTransform().InverseTransformPosition(One->GetSocketLocation(Joint));
			if (At.X + At.Y * 0.6 < Best)                               // (the mesh: +X is his left, +Y ahead)
			{
				Best = At.X + At.Y * 0.6;
				HandBody = One;
				HandJoint = Joint;
			}
		}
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

void UGrifinikStoryLibrary::SomebodySays(const UObject* WorldContextObject, const FString& Text, float Seconds)
{
	UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	FString Name, Words;
	if (!World || !Text.Split(TEXT(": "), &Name, &Words) || Name.Len() > 24)
	{
		return;
	}
	FVector Eyes = FVector::ZeroVector;
	FRotator View = FRotator::ZeroRotator;
	if (const APlayerController* You = World->GetFirstPlayerController())
	{
		You->GetPlayerViewPoint(Eyes, View);
	}
	// the one of that name who is nearest (somebody you look at counts as nearer)
	AActor* Best = nullptr;
	double BestFar = 2500.0;
	TArray<TPair<AActor*, UGrifinikStoryAnim*>> Near;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		const USkeletalMeshComponent* Body = It->IsHidden() ? nullptr : It->FindComponentByClass<USkeletalMeshComponent>();
		UGrifinikStoryAnim* Story = StoryAnim(Body);
		const FStrProperty* Called = Story ? CastField<FStrProperty>(It->GetClass()->FindPropertyByName(TEXT("DisplayName"))) : nullptr;
		if (!Called || Body->IsSimulatingPhysics())
		{
			continue;
		}
		Near.Emplace(*It, Story);
		const FVector Way = It->GetActorLocation() - Eyes;
		const double Far = Way.Size() * ((Way.GetSafeNormal() | View.Vector()) > 0.6 ? 1.0 : 2.0);
		if (Called->GetPropertyValue_InContainer(*It) == Name && Far < BestFar)
		{
			Best = *It;
			BestFar = Far;
		}
	}
	if (!Best)
	{
		return;
	}
	for (const auto& [Who, Story] : Near)
	{
		if (Who == Best)
		{
			Story->Speak(Seconds);
		}
		else if (FVector::Dist(Who->GetActorLocation(), Best->GetActorLocation()) < 900.0 && FMath::FRand() < 0.65f)
		{
			Story->Listen(Best, FMath::FRandRange(0.2f, 0.9f), FMath::FRandRange(0.5f, 1.0f) * Seconds);
		}
	}
}

void UGrifinikStoryLibrary::Speak(USkeletalMeshComponent* Body, float Seconds)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Body))
	{
		Story->Speak(Seconds);
	}
}

void UGrifinikStoryLibrary::LayHand(AActor* Who, AActor* Whom)
{
	if (UGrifinikStoryAnim* Story = StoryAnim(Who ? Who->FindComponentByClass<USkeletalMeshComponent>() : nullptr))
	{
		Story->LayHandOn(Whom);
	}
}

bool UGrifinikStoryLibrary::IsHandOnShoulder(const USkeletalMeshComponent* Body)
{
	const UGrifinikStoryAnim* Story = StoryAnim(Body);
	return Story && Story->IsHandOn();
}

void UGrifinikStoryLibrary::GetLife(const USkeletalMeshComponent* Body, int32& Gestures, int32& Glances, float& Gesture)
{
	const UGrifinikStoryAnim* Story = StoryAnim(Body);
	Gestures = Story ? Story->Gestures : 0;
	Glances = Story ? Story->Glances : 0;
	Gesture = Story ? Story->GestureWeight : 0.0f;
}

void UGrifinikStoryLibrary::GetEyes(const USkeletalMeshComponent* Body, int32& Blinks, float& Shut)
{
	const UGrifinikStoryAnim* Story = StoryAnim(Body);
	Blinks = Story ? Story->Sight.Blinks : 0;
	Shut = Story ? Story->Sight.Shut : 0.0f;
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
