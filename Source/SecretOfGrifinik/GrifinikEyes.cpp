#include "GrifinikEyes.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace
{
	// how far the shapes of the model go (degrees): eyes.py, SIDE, UP, DOWN
	constexpr double GazeSide = 15.0, GazeUp = 10.0, GazeDown = 12.0;
	constexpr double EyesClose = 0.075, EyesHold = 0.035, EyesOpen = 0.17;      // one blink (s)
	constexpr float EyesQuick = 28.0f;                                         // eyes jump, they don't glide

	const FName EyesBlinkHalf(TEXT("BlinkHalf")), EyesBlink(TEXT("Blink")), EyesLeft(TEXT("LookLeft")), EyesRight(TEXT("LookRight")),
		EyesLookUp(TEXT("LookUp")), EyesLookDown(TEXT("LookDown"));
}

void FGrifinikEyes::Tick(USkeletalMeshComponent* Body, FRandomStream& Luck, float DeltaSeconds, const FVector2D& Ahead, bool bAtSomebody)
{
	const USkeletalMesh* Mesh = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	if (Mesh != Knows.Get())
	{
		Knows = Mesh;
		bHasShapes = Mesh && Mesh->FindMorphTarget(EyesBlink) != nullptr;
		NextBlink = Clock + Luck.FRandRange(0.5f, 3.5f);
	}
	if (!bHasShapes || DeltaSeconds <= 0.0f || Body->IsSimulatingPhysics())
	{
		return;
	}
	Clock += DeltaSeconds;

	// a new point every now and then: on somebody's face from eye to eye and to the mouth, otherwise farther round
	if (Clock > NextJump)
	{
		NextJump = Clock + (bAtSomebody ? Luck.FRandRange(0.5f, 1.9f) : Luck.FRandRange(0.7f, 2.8f));
		const bool bAside = Luck.FRand() < (bAtSomebody ? 0.08f : 0.2f);           // (nobody stares without a break)
		const float Wide = bAside ? 9.0f : bAtSomebody ? 1.8f : 4.5f;
		Spot = FVector2D(Luck.FRandRange(-Wide, Wide), Luck.FRandRange(bAside ? -6.0f : -2.2f, bAtSomebody ? 0.6f : 1.5f));
	}
	const FVector2D Want(FMath::Clamp(Ahead.X + Spot.X, -GazeSide, GazeSide), FMath::Clamp(Ahead.Y + Spot.Y, -GazeDown, GazeUp));
	if (FVector2D::Distance(Want, Gaze) > 14.0 && BlinkSince < 0.0 && NextBlink - Clock > 0.3 && Luck.FRand() < DeltaSeconds * 9.0f)
	{
		NextBlink = Clock;                                                         // (a long way: people blink while the eyes go there)
	}
	Gaze = FMath::Vector2DInterpTo(Gaze, Want, DeltaSeconds, EyesQuick);

	if (BlinkSince < 0.0 && Clock >= NextBlink)
	{
		BlinkSince = Clock;
		++Blinks;
	}
	Shut = 0.0f;
	if (BlinkSince >= 0.0)
	{
		const double T = Clock - BlinkSince;
		Shut = float(T < EyesClose ? FMath::SmoothStep(0.0, EyesClose, T) : 1.0 - FMath::SmoothStep(EyesClose + EyesHold, EyesClose + EyesHold + EyesOpen, T));
		if (T > EyesClose + EyesHold + EyesOpen)
		{
			BlinkSince = -1.0;
			Shut = 0.0f;
			NextBlink = Clock + (Luck.FRand() < 0.15f ? 0.12 : double(Luck.FRandRange(2.0f, 6.2f)));       // (now and then twice)
		}
	}

	// half shut is a shape of its own: from open to half, from half to shut
	Body->SetMorphTarget(EyesBlinkHalf, Shut < 0.5f ? Shut * 2.0f : 2.0f - Shut * 2.0f);
	Body->SetMorphTarget(EyesBlink, FMath::Max(0.0f, Shut * 2.0f - 1.0f));
	const float Open = 1.0f - 0.85f * Shut;                                        // (up and down move the lids too)
	Body->SetMorphTarget(EyesRight, float(FMath::Max(0.0, Gaze.X / GazeSide)));
	Body->SetMorphTarget(EyesLeft, float(FMath::Max(0.0, -Gaze.X / GazeSide)));
	Body->SetMorphTarget(EyesLookUp, float(FMath::Max(0.0, Gaze.Y / GazeUp)) * Open);
	Body->SetMorphTarget(EyesLookDown, float(FMath::Max(0.0, -Gaze.Y / GazeDown)) * Open);
}
