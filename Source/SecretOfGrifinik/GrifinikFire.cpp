#include "GrifinikFire.h"

#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

AGrifinikFire::AGrifinikFire()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Base")));

	Card = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Card"));
	Card->SetupAttachment(RootComponent);
	Card->SetMobility(EComponentMobility::Movable);
	Card->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Card->SetCastShadow(false);
	Card->SetCanEverAffectNavigation(false);
	Card->SetBoundsScale(1.5f);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(RootComponent);
	Glow->SetMobility(EComponentMobility::Movable);
	Glow->SetRelativeLocation(FVector(0.0, 0.0, 190.0));
	Glow->SetIntensityUnits(ELightUnits::Lumens);
	Glow->SetIntensity(Brightness);
	Glow->SetAttenuationRadius(1300.0f);
	Glow->SetLightColor(FLinearColor(1.0f, 0.38f, 0.09f));
	Glow->SetCastShadows(false);
	Glow->bAffectTranslucentLighting = false;
	Glow->MaxDrawDistance = 9000.0f;
	Glow->MaxDistanceFadeRange = 2000.0f;

	Crackle = CreateDefaultSubobject<UAudioComponent>(TEXT("Crackle"));
	Crackle->SetupAttachment(RootComponent);
	Crackle->SetRelativeLocation(FVector(0.0, 0.0, 80.0));
	Crackle->bAutoActivate = true;
	Crackle->bOverrideAttenuation = true;
	Crackle->AttenuationOverrides.AttenuationShapeExtents = FVector(250.0);
	Crackle->AttenuationOverrides.FalloffDistance = 2200.0f;
}

bool AGrifinikFire::ShouldTickIfViewportsOnly() const
{
	return true;        // (in the editor too: pictures of the level show the fire from the front)
}

void AGrifinikFire::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	FVector Eye = FVector::ZeroVector;
	bool bSeen = false;
	if (const APlayerController* You = World->IsGameWorld() ? World->GetFirstPlayerController() : nullptr)
	{
		FRotator Look;
		You->GetPlayerViewPoint(Eye, Look);
		bSeen = true;
	}
	else if (World->ViewLocationsRenderedLastFrame.Num() > 0)
	{
		Eye = World->ViewLocationsRenderedLastFrame[0];
		bSeen = true;
	}
	if (bSeen)
	{
		const FVector Away = Eye - GetActorLocation();
		if (Away.SizeSquared2D() > FMath::Square(40.0))        // (the card looks along its +Y)
		{
			Card->SetWorldRotation(FRotator(0.0, FMath::RadiansToDegrees(FMath::Atan2(Away.Y, Away.X)) - 90.0, 0.0));
		}
	}
	if (Brightness > 0.0f && bSeen && FVector::DistSquared(Eye, GetActorLocation()) < FMath::Square(11000.0))
	{
		Burning += DeltaSeconds;
		const double Own = GetActorLocation().X * 0.013 + GetActorLocation().Y * 0.007;        // (no two flicker in step)
		const double Flicker = 0.8 + 0.1 * FMath::Sin(Burning * 11.0 + Own) + 0.08 * FMath::Sin(Burning * 17.3 + Own * 2.0) + 0.12 * FMath::Sin(Burning * 3.1 + Own * 3.0);
		Glow->SetIntensity(static_cast<float>(Brightness * Flicker));
		Glow->SetRelativeLocation(FVector(14.0 * FMath::Sin(Burning * 5.3 + Own), 14.0 * FMath::Cos(Burning * 4.1 + Own), 190.0 + 12.0 * FMath::Sin(Burning * 7.7)));
	}
}
