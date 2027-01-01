#include "GrifinikFlare.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr int32 FlareClouds = 44;
	constexpr double FlareLife = 5.5;              // seconds that one cloud can be seen
	constexpr double FlareRise = 165.0;            // cm/s
	constexpr double FlareFar = 12000.0;           // further away than this it stands still (cm)
	constexpr float FlareLight = 2400.0f;          // lumens (more than this burns the ground white)
	const FVector FlareTip(15.0, 0.0, 9.0);
	const FVector FlareWind(28.0, 14.0, 0.0);      // cm/s, the same for the whole city
}

AGrifinikFlare::AGrifinikFlare()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Base")));

	Stick = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stick"));
	Stick->SetStaticMesh(Cylinder.Object);
	Stick->SetupAttachment(RootComponent);
	Stick->SetRelativeTransform(FTransform(FRotator(-70.0, 0.0, 0.0), FVector(0.0, 0.0, 4.0), FVector(0.035, 0.035, 0.3)));

	Tip = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Tip"));
	Tip->SetStaticMesh(Sphere.Object);
	Tip->SetupAttachment(RootComponent);
	Tip->SetRelativeTransform(FTransform(FRotator::ZeroRotator, FlareTip, FVector(0.1)));
	Tip->SetCastShadow(false);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Light->SetRelativeLocation(FlareTip + FVector(0.0, 0.0, 110.0));
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(FlareLight);
	Light->SetAttenuationRadius(900.0f);
	Light->SetLightColor(FLinearColor(1.0f, 0.03f, 0.015f));
	Light->bAffectTranslucentLighting = false;       // (so close to it the smoke would turn yellow)
	Light->SetCastShadows(false);
	Light->MaxDrawDistance = 8000.0f;
	Light->MaxDistanceFadeRange = 1500.0f;

	Smoke = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Smoke"));
	Smoke->SetStaticMesh(Sphere.Object);
	Smoke->SetupAttachment(RootComponent);
	Smoke->NumCustomDataFloats = 1;                // how thick this cloud is (0 to 1)
	Smoke->SetCastShadow(false);
	Smoke->SetBoundsScale(3.0f);

	for (UStaticMeshComponent* Part : {Stick.Get(), Tip.Get(), static_cast<UStaticMeshComponent*>(Smoke.Get())})
	{
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
	}
}

void AGrifinikFlare::BeginPlay()
{
	Super::BeginPlay();
	// (no two burn in step)
	Age = FMath::Abs(FMath::Frac(GetActorLocation().X * 0.00137 + GetActorLocation().Y * 0.00071)) * 20.0 + FlareLife;
	Places.Init(FTransform(FQuat::Identity, FlareTip, FVector(0.01)), FlareClouds);
	Smoke->ClearInstances();
	Smoke->AddInstances(Places, false, false);
}

int32 AGrifinikFlare::GetClouds() const
{
	return Smoke->GetInstanceCount();
}

void AGrifinikFlare::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Eye || FVector::Dist(Eye->GetCameraLocation(), GetActorLocation()) > FlareFar || Places.Num() == 0)
	{
		return;
	}
	Age += DeltaSeconds;
	const float Flicker = 0.78f + 0.14f * FMath::Sin(Age * 23.0) + 0.1f * FMath::Sin(Age * 37.0 + 1.3) + 0.06f * FMath::Sin(Age * 7.0);
	Light->SetIntensity(FlareLight * Flicker);
	Tip->SetRelativeScale3D(FVector(0.09 + 0.05 * Flicker));
	const FVector Wind = GetActorTransform().InverseTransformVectorNoScale(FlareWind);
	for (int32 i = 0; i < Places.Num(); ++i)
	{
		const double Turn = Age / FlareLife + static_cast<double>(i) / FlareClouds;
		const double T = FMath::Frac(Turn);                          // 0 = at the tip, 1 = gone
		const double Own = i * 2.4 + FMath::Floor(Turn) * 1.7;       // (every cloud goes its own way)
		const double Time = T * FlareLife;
		const FVector At = FlareTip + Wind * (Time * (0.5 + 0.5 * T))
			+ FVector(FMath::Sin(Own) * (8.0 + 75.0 * T), FMath::Cos(Own * 1.3) * (8.0 + 75.0 * T), FlareRise * Time * (1.0 - 0.18 * T));
		Places[i] = FTransform(FRotator(Own * 40.0, Own * 70.0, 0.0), At, FVector(0.3 + 2.7 * FMath::Pow(T, 0.8)));
		const double Thick = FMath::SmoothStep(0.0, 0.06, T) * FMath::Pow(1.0 - T, 0.75);
		Smoke->SetCustomDataValue(i, 0, static_cast<float>(Thick), false);
	}
	Smoke->BatchUpdateInstancesTransforms(0, Places, false, true, true);
}
