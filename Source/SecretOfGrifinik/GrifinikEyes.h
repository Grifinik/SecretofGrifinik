// Eyes that live: whoever's model has the shapes for it (ArtSource/Faces/eyes.py: the girl and the General) blinks, looks from one point to the
// next like people do, and his eyes reach what he turns to before his head does. Part of GrifinikStoryAnim.

#pragma once

#include "CoreMinimal.h"

class USkeletalMesh;
class USkeletalMeshComponent;

struct FGrifinikEyes
{
	/** Every frame. Ahead: how far the head still has to turn to what he wants to look at (degrees, to the right and up).
	 *  bAtSomebody: he looks at a person, so the eyes stay on their face. */
	void Tick(USkeletalMeshComponent* Body, FRandomStream& Luck, float DeltaSeconds, const FVector2D& Ahead, bool bAtSomebody);

	int32 Blinks = 0;            // so far (for the play tests)
	float Shut = 0.0f;           // 0..1, right now

private:
	TWeakObjectPtr<const USkeletalMesh> Knows;
	bool bHasShapes = false;
	double Clock = 0.0, NextBlink = 1.5, BlinkSince = -1.0, NextJump = 0.0;
	FVector2D Spot = FVector2D::ZeroVector;      // the small jumps: where the eyes rest now (degrees from straight ahead)
	FVector2D Gaze = FVector2D::ZeroVector;
};
