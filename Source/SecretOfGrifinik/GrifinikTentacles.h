// The monster's tentacles move by themselves: each one hangs on its back like a row of stiff springs. It wants to go where the
// animation has it, but it has a weight of its own: in a turn it swings outwards, when the monster brakes it shoots forward,
// with every step it shakes a little. On top of that slow waves run along it that never fit the steps, so it never does the same
// thing twice. Nothing gets longer or shorter, and nothing goes into the floor or the body (that isn't there in the animation).
//
// A part of the pose (GrifinikStoryAnim): it works on another thread and only sees what it is told.

#pragma once

#include "BoneContainer.h"
#include "CoreMinimal.h"

struct FCompactPose;

class FGrifinikTentacles
{
public:
	/** Before every pose: where the mesh is, how much time has gone, how loose they are (0 = exactly the animation, 1 = all of it)
	 *  and how much of a short loop's own swing is left out (it comes back with every step). */
	void Tell(const FTransform& InMesh, float DeltaSeconds, float InAmount, float InCalm);

	/** Bends the tentacles of this pose. */
	void Swing(FCompactPose& Pose);

private:
	static constexpr int32 MaxBones = 14;
	static constexpr int32 MaxParts = 9;

	/** A thick line of the body that a tentacle can't go through. */
	struct FPart
	{
		FCompactPoseBoneIndex From = FCompactPoseBoneIndex(INDEX_NONE);
		FCompactPoseBoneIndex To = FCompactPoseBoneIndex(INDEX_NONE);
		double Thick = 0.0;
		FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
	};

	struct FArm
	{
		int32 Num = 0;
		FCompactPoseBoneIndex Bones[MaxBones];
		double Long = 0.0;                      // all of it (cm)
		double Length[MaxBones];                // from this bone to the next one
		FVector Along = FVector(0.0, -1.0, 0.0);      // which way a bone points, in its own space

		// what stays from one frame to the next (directions in the world)
		FVector Dir[MaxBones];
		FVector Turn[MaxBones];                 // how fast it changes (1/s)
		FVector Aim[MaxBones];                  // where the last pose wanted it
		FQuat Mean[MaxBones];                   // the loop's swing, smoothed away
		FVector Root = FVector::ZeroVector;     // in the world
		FVector RootBy = FVector::ZeroVector;   // from the mesh's middle
		FVector Slow = FVector::ZeroVector;     // its speed a moment ago
		double Phase[6] = {};
	};

	void Find(const FBoneContainer& Bones);
	void SwingOne(int32 Which, FCompactPose& Pose, const FTransform* InMesh, const FQuat& Parent);

	FArm Arms[8];
	int32 NumArms = 0;
	FPart Parts[MaxParts];
	int32 NumParts = 0;
	int32 Serial = INDEX_NONE;
	bool bFresh = true;                         // start from the pose itself

	FTransform Mesh = FTransform::Identity;
	double Time = 0.0;                          // since the last pose
	double Amount = 0.0;
	double Calm = 0.0;
};
