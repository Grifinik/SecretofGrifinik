#include "GrifinikSoul.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr int32 SparkCount = 520;
	// a point of the body goes when 1.05 - 1.1 * Dissolve < Far * dist + Noise * noise (M_..._Dissolve does the same)
	constexpr float FarShare = 0.7f, NoiseShare = 0.3f;

	/** Pairs of bones with body between them, and how thick it is there (cm). */
	struct FLimb { const TCHAR* A; const TCHAR* B; float Thick; float Part; };
	const FLimb Limbs[] = {
		{TEXT("pelvis"), TEXT("spine_03"), 14, 0.15f}, {TEXT("spine_03"), TEXT("neck_01"), 16, 0.15f}, {TEXT("neck_01"), TEXT("head"), 9, 0.10f},
		{TEXT("upperarm_l"), TEXT("lowerarm_l"), 6, 0.06f}, {TEXT("lowerarm_l"), TEXT("hand_l"), 5, 0.07f},
		{TEXT("upperarm_r"), TEXT("lowerarm_r"), 6, 0.06f}, {TEXT("lowerarm_r"), TEXT("hand_r"), 5, 0.07f},
		{TEXT("thigh_l"), TEXT("calf_l"), 9, 0.08f}, {TEXT("calf_l"), TEXT("foot_l"), 6, 0.09f},
		{TEXT("thigh_r"), TEXT("calf_r"), 9, 0.08f}, {TEXT("calf_r"), TEXT("foot_r"), 6, 0.09f}};
}

AGrifinikSoul::AGrifinikSoul()
{
	PrimaryActorTick.bCanEverTick = true;
	Sparks = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Sparks"));
	SetRootComponent(Sparks);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Quad(TEXT("/Engine/BasicShapes/Plane.Plane"));
	Sparks->SetStaticMesh(Quad.Object);
	Sparks->SetMobility(EComponentMobility::Movable);
	Sparks->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sparks->SetCastShadow(false);
	Sparks->SetBoundsScale(4.0f);
}

AGrifinikSoul* AGrifinikSoul::Dissolve(AActor* Who, USkeletalMeshComponent* Body, AActor* Target, float Seconds, float Flight)
{
	UWorld* World = Who ? Who->GetWorld() : nullptr;
	if (!World || !Body)
	{
		return nullptr;
	}
	FActorSpawnParameters How;
	How.Owner = Who;
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGrifinikSoul* Soul = World->SpawnActor<AGrifinikSoul>(Body->GetSocketLocation(TEXT("spine_02")), FRotator::ZeroRotator, How);
	if (Soul)
	{
		Soul->Target = Target;
		Soul->Seconds = FMath::Max(Seconds, 0.1f);
		Soul->Flight = FMath::Max(Flight, 0.1f);
		Soul->Begin(Body);
	}
	return Soul;
}

void AGrifinikSoul::Begin(USkeletalMeshComponent* Body)
{
	if (UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Breakout/FX/M_SoulSpark.M_SoulSpark")))
	{
		Sparks->SetMaterial(0, Glow);
	}
	const FVector Middle = Body->GetSocketLocation(TEXT("spine_02"));
	float Reach = 60.0f;
	for (const TCHAR* End : {TEXT("head"), TEXT("hand_l"), TEXT("hand_r"), TEXT("ball_l"), TEXT("ball_r"), TEXT("foot_l"), TEXT("foot_r")})
	{
		Reach = FMath::Max(Reach, FVector::Dist(Middle, Body->GetSocketLocation(End)) + 12.0f);
	}

	// ---- the body, its gear and its gun wear materials that can dissolve
	TArray<UMeshComponent*> Meshes;
	GetOwner()->GetComponents(Meshes);
	for (UMeshComponent* Mesh : Meshes)
	{
		if (!Mesh->IsVisible())
		{
			continue;
		}
		for (int32 i = 0; i < Mesh->GetNumMaterials(); ++i)
		{
			UMaterialInterface* Now = Mesh->GetMaterial(i);
			const UMaterial* Base = Now ? Now->GetMaterial() : nullptr;
			if (!Base)
			{
				continue;
			}
			const FString Name = Base->GetName() + TEXT("_Dissolve");
			const FString Path = FPackageName::GetLongPackagePath(Base->GetOutermost()->GetName()) / Name + TEXT(".") + Name;
			UMaterialInterface* Skin = LoadObject<UMaterialInterface>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (!Skin)
			{
				++Missing;
				UE_LOG(LogTemp, Warning, TEXT("[Soul] %s: no %s"), *GetNameSafe(GetOwner()), *Path);
				continue;
			}
			UMaterialInstanceDynamic* Copy = UMaterialInstanceDynamic::Create(Skin, this);
			Copy->K2_CopyMaterialInstanceParameters(Now);
			Copy->SetVectorParameterValue(TEXT("DissolveMiddle"), FLinearColor(Middle));
			Copy->SetScalarParameterValue(TEXT("DissolveReach"), Reach);
			Copy->SetScalarParameterValue(TEXT("Dissolve"), 0.0f);
			Mesh->SetMaterial(i, Copy);
			Skins.Add(Copy);
			++Dissolving;
		}
	}

	// ---- the sparks: each comes off the body where it is just dissolving
	FRandomStream Dice(GetUniqueID());
	const FVector Way = Target.IsValid() ? (Target->GetActorLocation() - Middle).GetSafeNormal2D() : FVector::ForwardVector;
	const FVector Side = FVector::CrossProduct(Way, FVector::UpVector);
	const float Curve = Dice.FRandRange(0.6f, 1.0f) * (Dice.FRand() < 0.5f ? -1.0f : 1.0f);     // the stream bends one way
	for (int32 n = 0; n < SparkCount; ++n)
	{
		float Pick = Dice.FRand();
		const FLimb* Limb = &Limbs[0];
		for (const FLimb& L : Limbs)
		{
			Limb = &L;
			Pick -= L.Part;
			if (Pick <= 0.0f)
			{
				break;
			}
		}
		FSpark S;
		FVector Out = Dice.VRand();
		Out.Z = FMath::Abs(Out.Z);      // they lie on the floor: off the upper side
		S.Start = FMath::Lerp(Body->GetSocketLocation(Limb->A), Body->GetSocketLocation(Limb->B), Dice.FRandRange(0.0f, 1.1f)) + Out * Limb->Thick;
		const float Edge = FarShare * FMath::Min(1.0f, FVector::Dist(S.Start, Middle) / Reach) + NoiseShare * Dice.FRandRange(0.25f, 0.75f);
		S.Born = Seconds * FMath::Clamp((1.05f - Edge) / 1.1f, 0.0f, 1.0f);
		S.Drift = FVector(Dice.FRandRange(-7.0f, 7.0f), Dice.FRandRange(-7.0f, 7.0f), Dice.FRandRange(9.0f, 26.0f));
		S.Leaves = FMath::Max(S.Born + Dice.FRandRange(0.7f, 1.6f), Seconds * 0.7f + Dice.FRand() * (Seconds * 0.3f + 0.5f));
		S.Flight = Flight * Dice.FRandRange(0.8f, 1.0f);
		S.Bend = Side * (Curve * Dice.FRandRange(25.0f, 90.0f)) + FVector(0.0f, 0.0f, Dice.FRandRange(20.0f, 80.0f));
		S.Goal = Dice.VRand() * Dice.FRandRange(10.0f, 45.0f);
		S.Size = Dice.FRandRange(0.9f, 2.4f) * (Dice.FRand() < 0.08f ? 1.8f : 1.0f);
		S.Phase = Dice.FRandRange(0.0f, 6.28f);
		S.Last = S.Start;
		S.bArrived = false;
		All.Add(S);
	}
	Count = All.Num();
	Places.Init(FTransform(FQuat::Identity, Middle, FVector::ZeroVector), All.Num());
	Sparks->AddInstances(Places, false, true);
}

void AGrifinikSoul::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	const float Gone = GetDissolved();
	for (UMaterialInstanceDynamic* Skin : Skins)
	{
		Skin->SetScalarParameterValue(TEXT("Dissolve"), Gone);
	}

	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Camera ? Camera->GetCameraLocation() : GetActorLocation() + FVector(0, 0, 200);
	const FVector Chest = Target.IsValid() ? Target->GetActorLocation() + FVector(0.0, 0.0, 30.0) : GetActorLocation() + FVector(0, 0, 150);
	bool bBusy = Age < Seconds;
	Arrived = 0;
	for (int32 n = 0; n < All.Num(); ++n)
	{
		FSpark& S = All[n];
		FTransform& Place = Places[n];
		if (Age < S.Born)
		{
			bBusy = true;
			continue;
		}
		// it lifts off the body and sways...
		const float Up = FMath::Min(Age, S.Leaves) - S.Born;
		FVector At = S.Start + S.Drift * Up + FVector(FMath::Sin(Up * 2.1f + S.Phase), FMath::Cos(Up * 1.7f + S.Phase), 0.0f) * FMath::Min(Up, 1.5f) * 3.5f;
		float Size = S.Size * FMath::SmoothStep(0.0f, 0.35f, Up);
		if (Age > S.Leaves)
		{
			// ...then off to him, slowly at first, on a way that bends
			const float T = FMath::Min(1.0f, (Age - S.Leaves) / S.Flight);
			const float E = FMath::Pow(T, 1.7f) * (1.0f - T) + (1.0f - FMath::Square(1.0f - T)) * T;
			At = FMath::Lerp(At, Chest + S.Goal, E) + S.Bend * FMath::Sin(E * PI);
			Size *= T < 0.9f ? 1.0f : (1.0f - T) * 10.0f;
			if (T >= 1.0f && !S.bArrived)
			{
				S.bArrived = true;
			}
		}
		Arrived += S.bArrived ? 1 : 0;
		bBusy |= !S.bArrived;
		Size *= 0.8f + 0.2f * FMath::Sin(Age * 9.0f + S.Phase * 5.0f);       // they flicker a little
		Size *= FMath::SmoothStep(35.0f, 130.0f, static_cast<float>(FVector::Dist(Eye, At)));   // (one right before your eyes is only a big blur)

		// a small glowing speck that faces you, longer the faster it flies
		const FVector ToEye = (Eye - At).GetSafeNormal();
		const FVector Move = DeltaSeconds > 0.0f ? (At - S.Last) / DeltaSeconds : FVector::ZeroVector;
		FVector Along = FVector::VectorPlaneProject(Move, ToEye);
		const float Long = 1.0f + FMath::Min(5.0f, static_cast<float>(Along.Size()) / 90.0f);
		if (!Along.Normalize())
		{
			Along = FVector::CrossProduct(ToEye, FVector::UpVector).GetSafeNormal();
		}
		Place = FTransform(FRotationMatrix::MakeFromZX(ToEye, Along).ToQuat(), At, FVector(Size * Long, Size, 1.0f) * 0.01f * 2.0f);
		S.Last = At;
	}
	Sparks->BatchUpdateInstancesTransforms(0, Places, true, true, true);
	if (!bBusy)
	{
		Destroy();
	}
}
