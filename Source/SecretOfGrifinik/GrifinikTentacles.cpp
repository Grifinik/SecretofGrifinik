#include "GrifinikTentacles.h"

#include "BoneContainer.h"
#include "BonePose.h"

namespace
{
	constexpr double TentStep = 1.0 / 90.0;        // the springs are worked out at least this often (s)
	constexpr int32 TentMostSteps = 12;
	constexpr double TentLongest = 0.14;           // after a longer pause than this it just goes on
	constexpr double TentJump = 200.0;             // further than this (and 25 m/s) in one frame: it was put somewhere else

	constexpr double TentRoot = 3.0, TentTip = 1.05;      // how fast it swings by itself at the root and at the tip (1/s)
	constexpr double TentDamp = 0.42;              // 1: no swinging over
	constexpr double TentFollow = 0.45;            // how much of the animation's own speed it has from the start
	constexpr double TentPass = 0.72;              // how much of a bend goes on into the next bone
	constexpr double TentFeels = 1.35;             // how much it feels that the body speeds up or brakes
	constexpr double TentAir = 0.55;               // the wind of running (1/s)
	constexpr double TentMostPush = 4200.0;        // (cm/s2)
	constexpr double TentSlow = 0.07;              // a push lasts at least this long (s)
	constexpr double TentMeanTime = 0.5;
	constexpr double TentMostRoot = 14.0, TentMostTip = 75.0;      // furthest from the animation (degrees)
	constexpr double TentWave = 3.7, TentWaveTip = 5.0, TentCurl = 12.0;     // degrees for every bone
	constexpr double TentFloor = 7.0;

	double TentTurn(double Part)
	{
		return UE_DOUBLE_TWO_PI * Part;
	}

	/** Different for every tentacle, the same in every game. */
	double TentOwn(int32 Arm, int32 What)
	{
		const double X = FMath::Sin(Arm * 12.9898 + What * 78.233 + 1.7) * 43758.5453;
		return X - FMath::FloorToDouble(X);
	}

	FVector TentFlat(const FVector& V, const FVector& N)
	{
		return V - N * (V | N);
	}
}

void FGrifinikTentacles::Tell(const FTransform& InMesh, float DeltaSeconds, float InAmount, float InCalm)
{
	const bool bJump = FVector::Dist(InMesh.GetLocation(), Mesh.GetLocation()) > TentJump + 2500.0 * DeltaSeconds
		|| FMath::RadiansToDegrees(InMesh.GetRotation().AngularDistance(Mesh.GetRotation())) > 60.0 + 720.0 * DeltaSeconds;
	bFresh = bFresh || bJump || (Amount <= 0.0 && InAmount > 0.0f);
	Mesh = InMesh;
	Time += DeltaSeconds;
	Amount = InAmount;
	Calm = InCalm;
}

void FGrifinikTentacles::Find(const FBoneContainer& Bones)
{
	const auto Get = [&Bones](const FString& Name)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(FName(*Name));
		return Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	};
	NumArms = 0;
	for (const TCHAR* Row : {TEXT("a"), TEXT("b"), TEXT("c"), TEXT("d")})
	{
		for (const TCHAR* Side : {TEXT("l"), TEXT("r")})
		{
			FArm& Arm = Arms[NumArms++];           // (always the same place, so it keeps its swing when the mesh gets simpler)
			Arm.Num = 0;
			Arm.Long = 0.0;
			for (int32 i = 0; i < MaxBones; ++i)
			{
				const FCompactPoseBoneIndex Bone = Get(FString::Printf(TEXT("tentacle_%s%02d_%s"), Row, i + 1, Side));
				if (!Bone.IsValid())
				{
					break;
				}
				Arm.Bones[Arm.Num++] = Bone;
			}
			if (Arm.Num < 3)
			{
				Arm.Num = 0;
				continue;
			}
			for (int32 i = 1; i < Arm.Num; ++i)
			{
				Arm.Length[i - 1] = Bones.GetRefPoseTransform(Arm.Bones[i]).GetTranslation().Size();
				Arm.Long += Arm.Length[i - 1];
			}
			Arm.Length[Arm.Num - 1] = Arm.Length[Arm.Num - 2] * 0.9;
			Arm.Long += Arm.Length[Arm.Num - 1];
			Arm.Along = Bones.GetRefPoseTransform(Arm.Bones[1]).GetTranslation().GetSafeNormal();
		}
	}
	static const struct { const TCHAR* From; const TCHAR* To; double Thick; } Body[MaxParts] = {
		{TEXT("pelvis"), TEXT("spine_03"), 24.0}, {TEXT("spine_03"), TEXT("neck_01"), 32.0}, {TEXT("neck_01"), TEXT("head"), 19.0},
		{TEXT("upperarm_l"), TEXT("lowerarm_l"), 13.0}, {TEXT("upperarm_r"), TEXT("lowerarm_r"), 13.0},
		{TEXT("lowerarm_l"), TEXT("hand_l"), 11.0}, {TEXT("lowerarm_r"), TEXT("hand_r"), 11.0},
		{TEXT("thigh_l"), TEXT("calf_l"), 17.0}, {TEXT("thigh_r"), TEXT("calf_r"), 17.0}};
	NumParts = 0;
	for (const auto& P : Body)
	{
		const FCompactPoseBoneIndex From = Get(P.From), To = Get(P.To);
		if (From.IsValid() && To.IsValid())
		{
			Parts[NumParts].From = From;
			Parts[NumParts].To = To;
			Parts[NumParts++].Thick = P.Thick;
		}
	}
	Serial = Bones.GetSerialNumber();
}

void FGrifinikTentacles::Swing(FCompactPose& Pose)
{
	if (Amount <= 0.0)
	{
		Time = 0.0;
		return;
	}
	const FBoneContainer& Bones = Pose.GetBoneContainer();
	if (Serial != Bones.GetSerialNumber())
	{
		const int32 Was[] = {Arms[0].Num, Arms[2].Num, Arms[7].Num};
		Find(Bones);
		bFresh = bFresh || Was[0] != Arms[0].Num || Was[1] != Arms[2].Num || Was[2] != Arms[7].Num;
	}

	// every bone in the mesh's space (parents come first)
	TArray<FTransform, FAnimStackAllocator> InMesh;
	InMesh.SetNumUninitialized(Pose.GetNumBones());
	for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
	{
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		InMesh[Bone.GetInt()] = Parent.IsValid() ? Pose[Bone] * InMesh[Parent.GetInt()] : Pose[Bone];
	}
	for (int32 i = 0; i < NumParts; ++i)
	{
		Parts[i].A = Mesh.TransformVector(InMesh[Parts[i].From.GetInt()].GetLocation());
		Parts[i].B = Mesh.TransformVector(InMesh[Parts[i].To.GetInt()].GetLocation());
	}
	for (int32 i = 0; i < NumArms; ++i)
	{
		if (Arms[i].Num > 0)
		{
			const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Arms[i].Bones[0]);
			SwingOne(i, Pose, InMesh.GetData(), Parent.IsValid() ? InMesh[Parent.GetInt()].GetRotation() : FQuat::Identity);
		}
	}
	Time = 0.0;
	bFresh = false;
}

void FGrifinikTentacles::SwingOne(int32 Which, FCompactPose& Pose, const FTransform* InMesh, const FQuat& Parent)
{
	FArm& Arm = Arms[Which];
	const int32 Num = Arm.Num;
	const FQuat ToWorld = Mesh.GetRotation();
	const FVector Up = ToWorld.GetUpVector();
	const double Big = Mesh.GetScale3D().Z;
	const double Dt = Time;

	// where it wants to go: the animation (without most of a short loop's own swing) and the slow waves
	const double Speed = Dt > 0.0 && !bFresh ? FMath::Min((Mesh.TransformPosition(InMesh[Arm.Bones[0].GetInt()].GetLocation()) - Arm.Root).Size() / Dt, 1500.0) : 0.0;
	const double Tempo = Dt * (1.0 + 0.8 * FMath::Min(Speed / 900.0, 1.0));
	const double Own = 0.46 + 0.28 * TentOwn(Which, 0);
	const double Waves[6] = {Own, Own * 1.73, Own * 0.81, 0.10 + 0.05 * TentOwn(Which, 1), 0.17 + 0.06 * TentOwn(Which, 2), 0.05 + 0.04 * TentOwn(Which, 3)};
	for (int32 i = 0; i < 6; ++i)
	{
		Arm.Phase[i] = bFresh && Arm.Phase[i] == 0.0 ? TentTurn(TentOwn(Which, 10 + i)) : FMath::Fmod(Arm.Phase[i] + TentTurn(Waves[i]) * Tempo, UE_DOUBLE_TWO_PI);
	}
	const FVector Across = FVector::CrossProduct(Arm.Along, FMath::Abs(Arm.Along.X) < 0.7 ? FVector::XAxisVector : FVector::ZAxisVector).GetSafeNormal();
	const FVector Other = FVector::CrossProduct(Arm.Along, Across);
	const double Awake = 0.72 + 0.28 * FMath::Sin(Arm.Phase[4]);
	const double Curl = TentCurl * FMath::Sin(Arm.Phase[3]) * FMath::Sin(Arm.Phase[4] + 1.3);
	const double Learn = bFresh ? 1.0 : 1.0 - FMath::Exp(-Dt / TentMeanTime);

	FQuat Goal[MaxBones];
	FVector Aim[MaxBones];
	FQuat Above = Parent;
	for (int32 i = 0; i < Num; ++i)
	{
		const double U = double(i) / (Num - 1);
		const FQuat Local = Pose[Arm.Bones[i]].GetRotation();
		Arm.Mean[i] = bFresh ? Local : FQuat::Slerp(Arm.Mean[i], Local, Learn).GetNormalized();
		const double Size = Awake * (TentWave + TentWaveTip * U);
		const double Twist = Curl * U * U;
		const double X = Size * (0.7 * FMath::Sin(Arm.Phase[0] - 0.68 * i) + 0.3 * FMath::Sin(Arm.Phase[1] - 1.05 * i)) + Twist * FMath::Cos(Arm.Phase[5]);
		const double Y = Size * (0.6 * FMath::Sin(Arm.Phase[2] - 0.6 * i) + 0.3 * FMath::Cos(Arm.Phase[1] - 0.95 * i)) + Twist * FMath::Sin(Arm.Phase[5]);
		const FQuat Bend = FQuat::MakeFromRotationVector((Across * X + Other * Y) * UE_DOUBLE_PI / 180.0);
		Above = (Above * FQuat::Slerp(Local, Arm.Mean[i], Calm) * Bend).GetNormalized();
		Goal[i] = Above;
		Aim[i] = ToWorld.RotateVector(Above.RotateVector(Arm.Along));
	}
	const FVector RootBy = Mesh.TransformVector(InMesh[Arm.Bones[0].GetInt()].GetLocation());
	const FVector Root = Mesh.GetLocation() + RootBy;
	if (bFresh)
	{
		for (int32 i = 0; i < Num; ++i)
		{
			Arm.Dir[i] = Arm.Aim[i] = Aim[i];
			Arm.Turn[i] = FVector::ZeroVector;
		}
		Arm.Root = Root;
		Arm.RootBy = RootBy;
		Arm.Slow = FVector::ZeroVector;
	}

	// how near the animation itself brings it to the floor and to the body: it may be as near as that, but not nearer
	double Low[MaxBones];
	double Near[MaxBones][MaxParts];
	for (int32 i = 0; i < Num; ++i)
	{
		const FTransform& Me = InMesh[Arm.Bones[i].GetInt()];
		const FVector End = Mesh.TransformVector(i + 1 < Num ? InMesh[Arm.Bones[i + 1].GetInt()].GetLocation() : Me.GetLocation() + Me.GetRotation().RotateVector(Arm.Along) * Arm.Length[i]);
		const double Thick = 2.0 + 7.0 * (1.0 - double(i) / (Num - 1));
		Low[i] = FMath::Min(TentFloor * Big, End | Up);
		for (int32 k = 0; k < NumParts && i > 1; ++k)
		{
			Near[i][k] = FMath::Min((Parts[k].Thick + Thick) * Big, FMath::PointDistToSegment(End, Parts[k].A, Parts[k].B));
		}
	}

	if (Dt > 0.0 && !bFresh)
	{
		const int32 Steps = FMath::Clamp(FMath::CeilToInt32(FMath::Min(Dt, TentLongest) / TentStep), 1, TentMostSteps);
		const double H = FMath::Min(Dt, TentLongest) / Steps;
		const FVector Goes = (Root - Arm.Root) / Dt;
		const double Nimble = (0.88 + 0.24 * TentOwn(Which, 4)) * (Num > 11 ? 0.9 : 1.1);
		for (int32 Step = 1; Step <= Steps; ++Step)
		{
			const double Part = double(Step) / Steps;
			const FVector Push = (((Goes - Arm.Slow) / TentSlow) * TentFeels).GetClampedToMaxSize(TentMostPush) + Goes * TentAir;
			Arm.Slow += (Goes - Arm.Slow) * (1.0 - FMath::Exp(-H / TentSlow));
			FVector At = FMath::Lerp(Arm.RootBy, RootBy, Part);
			FQuat Bent = FQuat::Identity;
			double Left = Arm.Long * Big;
			for (int32 i = 0; i < Num; ++i)
			{
				const double U = double(i) / (Num - 1);
				const double Long = Arm.Length[i] * Big;
				const FVector Want = FMath::Lerp(Arm.Aim[i], Aim[i], Part).GetSafeNormal();
				const FVector To = FMath::Lerp(Want, Bent.RotateVector(Want), TentPass).GetSafeNormal();
				FVector D = Arm.Dir[i];
				FVector V = Arm.Turn[i];

				// the spring, stiffer the further it is bent; the damping is worked out in the step, so it can't blow up
				const double Most = FMath::DegreesToRadians(FMath::Lerp(TentMostRoot, TentMostTip, FMath::Sqrt(U)));
				const double Away = FMath::Acos(FMath::Clamp(Want | D, -1.0, 1.0)) / Most;
				const double W = TentTurn(FMath::Lerp(TentRoot, TentTip, FMath::Pow(U, 0.7)) * Nimble);
				const double Stiff = W * W * (1.0 + 1.5 * Away * Away);
				const double Damp = 2.0 * TentDamp * W;
				const FVector Side = TentFlat(To, D);
				const double Sin = Side.Size();
				const FVector Back = Sin > 1.0e-5 ? Side * (FMath::Atan2(Sin, To | D) / Sin) : FVector::ZeroVector;
				const double Lever = FMath::Max(0.66 * Left, 0.4 * Arm.Long * Big);
				V = (V + H * (Stiff * Back - TentFlat(Push, D) / Lever + Damp * TentFollow * TentFlat((Aim[i] - Arm.Aim[i]) / Dt, D))) / (1.0 + H * Damp + H * H * Stiff);
				D = (D + V * H).GetSafeNormal();

				// not further than it can bend
				const double Angle = FMath::Acos(FMath::Clamp(Want | D, -1.0, 1.0));
				if (Angle > Most)
				{
					const FVector Out = TentFlat(D, Want).GetSafeNormal();
					D = Want * FMath::Cos(Most) + Out * FMath::Sin(Most);
					V -= Out * FMath::Max(V | Out, 0.0);
				}
				// not into the body, not into the floor
				const FVector Free = D;
				for (int32 k = 0; k < NumParts && i > 1; ++k)
				{
					const FVector End = At + D * Long;
					const FVector On = FMath::ClosestPointOnSegment(End, Parts[k].A, Parts[k].B);
					const double Gap = FVector::Dist(End, On);
					if (Gap < Near[i][k] - 0.01 && Gap > 0.1)
					{
						D = (On + (End - On) * (Near[i][k] / Gap) - At).GetSafeNormal();
					}
				}
				const double Rise = (Low[i] - (At | Up)) / Long;
				if ((D | Up) < Rise)
				{
					const double Z = FMath::Min(Rise, 0.97);
					const FVector Flat = TentFlat(D, Up).GetSafeNormal(UE_SMALL_NUMBER, TentFlat(Want, Up).GetSafeNormal(UE_SMALL_NUMBER, ToWorld.GetAxisY()));
					D = Flat * FMath::Sqrt(1.0 - Z * Z) + Up * Z;
				}
				if (const FVector Shoved = D - Free; Shoved.SizeSquared() > 1.0e-10)
				{
					const FVector N = Shoved.GetSafeNormal();
					V -= N * FMath::Min(V | N, 0.0);
				}
				V = TentFlat(V, D);

				Arm.Dir[i] = D;
				Arm.Turn[i] = V;
				Bent = FQuat::FindBetweenNormals(Want, D);
				At += D * Long;
				Left -= Long;
			}
		}
	}

	// into the pose: every bone only turns
	FQuat Was = Parent;
	FVector Ends = RootBy;
	for (int32 i = 0; i < Num; ++i)
	{
		const FQuat Loose = ToWorld.Inverse() * FQuat::FindBetweenNormals(Aim[i], Arm.Dir[i]) * ToWorld * Goal[i];
		FQuat Now = FQuat::Slerp(InMesh[Arm.Bones[i].GetInt()].GetRotation(), Loose, Amount).GetNormalized();
		FVector Along = (ToWorld * Now).RotateVector(Arm.Along);
		if (const double Long = Arm.Length[i] * Big, Rise = (Low[i] - (Ends | Up)) / Long; (Along | Up) < Rise)      // (half way between two that are above the floor can be under it)
		{
			const double Z = FMath::Min(Rise, 0.97);
			const FVector Free = TentFlat(Along, Up).GetSafeNormal(UE_SMALL_NUMBER, ToWorld.GetAxisY()) * FMath::Sqrt(1.0 - Z * Z) + Up * Z;
			Now = (ToWorld.Inverse() * FQuat::FindBetweenNormals(Along, Free) * ToWorld * Now).GetNormalized();
			Along = Free;
		}
		Ends += Along * (Arm.Length[i] * Big);
		Pose[Arm.Bones[i]].SetRotation((Was.Inverse() * Now).GetNormalized());
		Was = Now;
		Arm.Aim[i] = Aim[i];
	}
	Arm.Root = Root;
	Arm.RootBy = RootBy;
}
