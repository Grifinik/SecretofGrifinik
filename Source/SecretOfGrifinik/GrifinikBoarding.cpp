#include "GrifinikBoarding.h"

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GrifinikStoryAnim.h"

namespace
{
	// in the helicopter's space (x to its nose, y right, from the ground up; ArtSource/Anims/story_anims.json, climb_in)
	const FVector InFrontOfDoor(2.0, 160.0, 0.0);
	constexpr double LooksAtDoor = -90.0;
	constexpr double NextAtDoor = 1.3;            // the next one is at the door this much later (s)
	constexpr float StepUp = 0.35f;        // so long they take to turn to the door
	constexpr float SitDown = 0.9f;        // from the door to the seat, while the climb blends into sitting
	const TCHAR* ClimbAnim = TEXT("/Game/Characters/Anims/A_ClimbIn.A_ClimbIn");
}

UGrifinikBoarding::UGrifinikBoarding()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

UGrifinikBoarding* UGrifinikBoarding::On(AActor* Owner)
{
	UGrifinikBoarding* Mine = Owner ? Owner->FindComponentByClass<UGrifinikBoarding>() : nullptr;
	if (Owner && !Mine)
	{
		Mine = NewObject<UGrifinikBoarding>(Owner, TEXT("Boarding"));
		Mine->RegisterComponent();
	}
	return Mine;
}

void UGrifinikBoarding::Join(AActor* Helicopter, AActor* Who)
{
	UGrifinikBoarding* Order = On(Helicopter);
	if (Order && Who && !Order->People.Contains(Who))
	{
		Order->People.Add(Who);
		Order->Sent.Add(false);
		// (no "[E] Talk" on somebody who climbs in: E is for the helicopter now)
		TArray<AActor*> Carried;
		Who->GetAttachedActors(Carried);
		for (AActor* Thing : Carried)
		{
			Thing->SetActorEnableCollision(false);
		}
	}
}

int32 UGrifinikBoarding::NextOne(AActor* Helicopter, float Speed)
{
	UGrifinikBoarding* Order = On(Helicopter);
	if (!Order || Speed <= 0.0f)
	{
		return -1;
	}
	const FVector There = Helicopter->GetActorTransform().TransformPosition(InFrontOfDoor);
	int32 Best = -1, Left = 0;
	double Way = 0.0;
	for (int32 i = Order->People.Num() - 1; i >= 0; --i)
	{
		if (!Order->People[i] || Order->Sent[i])
		{
			continue;
		}
		const double Dist = FVector::Dist2D(Order->People[i]->GetActorLocation(), There);
		if (i > 0 ? (Best < 0 || Dist < Way) : Left == 0)
		{
			Best = i;
			Way = Dist;
		}
		++Left;
	}
	const double Arrival = Helicopter->GetWorld()->GetTimeSeconds() + Way / Speed;
	if (Best < 0 || Arrival < Order->LastArrival + NextAtDoor)
	{
		return -1;
	}
	Order->Sent[Best] = true;
	Order->LastArrival = Arrival;
	return Best;
}

bool UGrifinikBoarding::IsDoorFree(const AActor* Helicopter)
{
	const UGrifinikBoarding* Order = Helicopter ? Helicopter->FindComponentByClass<UGrifinikBoarding>() : nullptr;
	return !Order || Helicopter->GetWorld()->GetTimeSeconds() >= Order->LastClimb + NextAtDoor - 0.1;
}

void UGrifinikBoarding::ClimbIn(AActor* Who, USkeletalMeshComponent* InBody, USceneComponent* InRifle, bool bInRifle, AActor* Helicopter,
	FVector InSeat, float InSeatYaw, UAnimSequence* Sit, float InSkip)
{
	UGrifinikBoarding* Mine = On(Who);
	UGrifinikBoarding* Order = On(Helicopter);
	UAnimSequence* Climb = LoadObject<UAnimSequence>(nullptr, ClimbAnim);
	if (!Mine || !Order || !InBody || !Climb)
	{
		return;
	}
	Order->LastClimb = Who->GetWorld()->GetTimeSeconds();
	Mine->Body = InBody;
	Mine->Rifle = InRifle;
	Mine->bRifle = bInRifle;
	Mine->SitAnim = Sit;
	Mine->Skip = InSkip;
	Mine->From = Who->GetActorLocation();
	Mine->FromYaw = Who->GetActorRotation().Yaw;
	Mine->Door = Helicopter->GetActorTransform().TransformPosition(InFrontOfDoor);
	Mine->Door.Z = Mine->From.Z;             // (they stand on the ground already)
	Mine->DoorYaw = Helicopter->GetActorRotation().Yaw + LooksAtDoor;
	Mine->Seat = InSeat;
	Mine->SeatYaw = InSeatYaw;
	Mine->ClimbLength = Climb->GetPlayLength();
	Mine->Time = 0.0f;
	Mine->Step = EStep::Climb;
	UGrifinikStoryLibrary::PlaySmooth(InBody, Climb, false, 0.25f);
	Mine->SetComponentTickEnabled(true);
}

int32 UGrifinikBoarding::CountSeated(const AActor* Helicopter)
{
	const UGrifinikBoarding* Order = Helicopter ? Helicopter->FindComponentByClass<UGrifinikBoarding>() : nullptr;
	int32 Seated = 0;
	for (int32 i = 0; Order && i < Order->People.Num(); ++i)
	{
		const AActor* Who = Order->People[i];
		const UGrifinikBoarding* Mine = Who ? Who->FindComponentByClass<UGrifinikBoarding>() : nullptr;
		Seated += Mine && Mine->Step == EStep::Seated;
	}
	return Seated;
}

void UGrifinikBoarding::Stand(const FVector& Place, double Yaw) const
{
	GetOwner()->SetActorLocationAndRotation(Place, FRotator(0.0, Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
}

void UGrifinikBoarding::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(DeltaTime, TickType, Tick);
	Time += DeltaTime;
	if (Step == EStep::Climb)
	{
		const double A = FMath::SmoothStep(0.0f, 1.0f, Time / StepUp);
		Stand(FMath::Lerp(From, Door, A), FromYaw + FMath::FindDeltaAngleDegrees(FromYaw, DoorYaw) * A);
		if (Time >= ClimbLength)
		{
			Step = EStep::Sit;
			Time = 0.0f;
			UGrifinikStoryLibrary::PlaySmooth(Body, SitAnim, true, SitDown);
			UGrifinikStoryLibrary::SkipAhead(Body, Skip);
		}
	}
	else if (Step == EStep::Sit)
	{
		// (the climb ends inside, a step ahead of the actor. That lead goes away as the climb fades out, so the actor has to
		// move exactly as fast as the animations blend: then the body itself goes straight to the seat)
		const double A = FMath::SmoothStep(0.0f, 1.0f, Time / SitDown);
		Stand(FMath::Lerp(Door, Seat, A), DoorYaw + FMath::FindDeltaAngleDegrees(DoorYaw, SeatYaw) * A);
		if (Time >= SitDown * 0.5f)
		{
			UGrifinikStoryLibrary::HideCarried(GetOwner(), true);
			if (Rifle)
			{
				Rifle->SetVisibility(bRifle, true);
			}
		}
		if (Time >= SitDown)
		{
			Step = EStep::Seated;
			SetComponentTickEnabled(false);
		}
	}
}
