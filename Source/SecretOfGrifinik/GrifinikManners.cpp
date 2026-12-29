#include "GrifinikManners.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GrifinikStoryAnim.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr float PushTime = 0.3f;        // you push this long, then they step aside (s)
	constexpr float NarrowTime = 0.15f;     // ...or you walk toward them this long in a narrow place
	constexpr float GiveUp = 1.5f;          // nobody blocks your way longer than this (s)
	constexpr float AsideSpeed = 200.0f;    // cm/s
	constexpr float BackSpeed = 130.0f;
	constexpr float Air = 4.0f;             // whoever goes round you leaves this much air (cm)
	constexpr float PersonRadius = 27.0f;   // for finding a place: as wide as the shape of a grown-up
	constexpr float Apart = 65.0f;          // people who walk keep their middles this far from each other, softly
	constexpr float ApartSpeed = 130.0f;    // ...and step out to the side this fast at most (cm/s)

	TArray<TWeakObjectPtr<UGrifinikManners>> Everybody;

	const UGrifinikManners* MannersOf(const AActor* Who)
	{
		return Who ? Who->FindComponentByClass<UGrifinikManners>() : nullptr;
	}

	bool Flag(const UObject& Thing, FName Name)
	{
		const FBoolProperty* Property = FindFProperty<FBoolProperty>(Thing.GetClass(), Name);
		return Property && Property->GetPropertyValue_InContainer(&Thing);
	}

	double Flat(const FVector& A, const FVector& B)
	{
		return FVector::Dist2D(A, B);
	}

	/** How close the way from A to B comes to P (seen from above). */
	double WayTo(const FVector& A, const FVector& B, const FVector& P)
	{
		const FVector2D Way(B - A), Off(P - A);
		const double L2 = Way.SizeSquared();
		const double T = L2 > 1.0 ? FMath::Clamp((Off | Way) / L2, 0.0, 1.0) : 0.0;
		return (Off - Way * T).Size();
	}
}

void UGrifinikManners::OnRegister()
{
	Super::OnRegister();
	Everybody.AddUnique(this);
}

void UGrifinikManners::OnUnregister()
{
	Everybody.Remove(this);
	Super::OnUnregister();
}

bool UGrifinikManners::MindYou(AActor* Who, USkeletalMeshComponent* Body, UPrimitiveComponent* Shape, bool bWalks, bool bOwn,
	bool bDown, bool bRifle, bool bCalm, float DeltaSeconds)
{
	ACharacter* You = Who ? UGameplayStatics::GetPlayerCharacter(Who, 0) : nullptr;
	if (!You || !You->GetCapsuleComponent() || !Shape)
	{
		return false;
	}
	UGrifinikManners* Manners = Who->FindComponentByClass<UGrifinikManners>();
	if (!Manners)
	{
		Manners = NewObject<UGrifinikManners>(Who, NAME_None, RF_Transient);
		Manners->RegisterComponent();
	}
	return Manners->Mind(*You, Body, *Shape, bWalks, bOwn, bDown, bRifle, bCalm, DeltaSeconds);
}

bool UGrifinikManners::CloseEnough(const AActor* Who, FVector Place)
{
	const UGrifinikManners* Manners = MannersOf(Who);
	const ACharacter* You = Manners && Manners->bSolid ? UGameplayStatics::GetPlayerCharacter(Who, 0) : nullptr;
	if (!You)
	{
		return false;
	}
	const FVector At = You->GetActorLocation(), Here = Who->GetActorLocation();
	return FMath::Abs(At.Z - Here.Z) < 150.0 && Flat(At, Place) < Manners->Touch + Air + 2.0
		&& Flat(At, Here) < Manners->Touch + 15.0 && Flat(Here, Place) < Manners->Touch + 25.0;
}

int32 UGrifinikManners::TimesAside(const AActor* Who)
{
	const UGrifinikManners* Manners = MannersOf(Who);
	return Manners ? Manners->Count : 0;
}

int32 UGrifinikManners::TimesLetThrough(const AActor* Who)
{
	const UGrifinikManners* Manners = MannersOf(Who);
	return Manners ? Manners->Through : 0;
}

void UGrifinikManners::End()
{
	Aside = EAside::No;
	Path.Reset();
	Push = Narrow = Wait = 0.0f;
}

bool UGrifinikManners::Mind(ACharacter& You, USkeletalMeshComponent* Body, UPrimitiveComponent& Shape, bool bWalks, bool bOwn,
	bool bDown, bool bRifle, bool bCalm, float Dt)
{
	AActor& Me = *GetOwner();
	const FVector Moved = Me.GetActorLocation();                  // where their walk (or a scene) has put them
	const FVector At = You.GetActorLocation();
	Touch = You.GetCapsuleComponent()->GetScaledCapsuleRadius() + 50.0f * Shape.GetComponentScale().X;   // (the engine's cylinder is 1 m wide)

	// a scene moves you (then people may come as close as it wants), or SCP-682 is after you: nobody is in your way
	const bool bFree = !Flag(You, TEXT("bFrozen")) && !Flag(You, TEXT("bFearLegs"));
	const bool bThere = !bDown && !Me.IsHidden() && FMath::Abs(At.Z - Moved.Z) < 150.0;
	const bool bJumped = !bKnown || FVector::Dist(Moved, Last) > 40.0 + 700.0 * Dt;
	if (Aside != EAside::No && (bJumped || !bThere || !bFree || bOwn || (bWalks && !bWalked)))
	{
		End();                                                    // (the story has something else for them to do)
	}

	FVector Here = Moved;
	FVector Wish = bFree ? You.GetLastMovementInputVector() : FVector::ZeroVector;
	Wish.Z = 0.0;
	const bool bWish = Wish.Size() > 0.2;
	Wish = Wish.GetSafeNormal();

	if (Aside != EAside::No)
	{
		if (bReturns)
		{
			Home += FVector(Moved.X - Last.X, Moved.Y - Last.Y, 0.0);   // (a scene that moves them bit by bit)
		}
		Here = Last;
		Here.Z = Moved.Z;
	}
	else if (bThere && bFree && bSolid && bWalks && !bJumped)
	{
		const FVector Step(Moved.X - Last.X, Moved.Y - Last.Y, 0.0);
		const double Before = Flat(Last, At), Now = Flat(Moved, At);
		if (Now < Touch + Air && Now < Before - 0.001 && Before > Touch - 5.0)
		{
			Here = GoRound(Last, Step, At, Dt);
			Here.Z = Moved.Z;
		}
		else if (Now > Touch + 25.0)
		{
			Side = Contact = Stuck = 0.0f;
		}
		Here = KeepApart(Here, Step, Dt);
	}

	// do you push, or walk toward them where nobody fits past?
	const FVector ToMe = (Here - At).GetSafeNormal2D();
	const double Gap = Flat(Here, At) - Touch;
	const bool bPushes = bThere && bWish && Gap < 8.0 && (Wish | ToMe) > 0.35;
	Push = bPushes ? Push + Dt : FMath::Max(0.0f, Push - 2.0f * Dt);
	Blocked = bPushes ? Blocked + Dt : FMath::Max(0.0f, Blocked - 2.0f * Dt);
	const bool bStands = FVector::Dist2D(Here, Last) < 20.0 * Dt + 0.01;
	const bool bToward = bThere && bWish && !bPushes && bStands && Gap < 130.0 && (Wish | ToMe) > 0.9
		&& You.GetVelocity().Size2D() > 60.0;
	Narrow = bToward && Aside == EAside::No && !RoomBeside(Here, Wish) ? Narrow + Dt : 0.0f;

	const bool bAsk = Push > PushTime || Narrow > NarrowTime;
	if (bAsk && bFree && !bOwn && !bLetThrough && Aside != EAside::Going)
	{
		const EAside Was = Aside;
		if (FindSpot(Here, At, Wish))
		{
			if (Was == EAside::No)
			{
				Home = Here;
				HomeYaw = Me.GetActorRotation().Yaw;
				bReturns = !bWalks;
				++Count;
			}
			Aside = EAside::Going;
			Wait = Push = 0.0f;
		}
	}
	if (Blocked > GiveUp && !bLetThrough)
	{
		bLetThrough = true;                                       // the last way out
		++Through;
	}

	FVector Stride = FVector::ZeroVector;
	if (Aside == EAside::Going)
	{
		const FVector Old = Here;
		if (WalkPath(Here, AsideSpeed, Dt))
		{
			Aside = EAside::Waiting;
			Wait = 0.0f;
		}
		Stride = Here - Old;
	}
	else if (Aside == EAside::Waiting)
	{
		Wait += Dt;
		const FVector Toward = Home - At;
		const bool bComing = You.GetVelocity().Size2D() > 50.0 && Toward.Size2D() < 220.0
			&& (You.GetVelocity().GetSafeNormal2D() | Toward.GetSafeNormal2D()) > 0.7;
		if (!bReturns)
		{
			if (Wait > 0.5f && !bPushes)
			{
				End();
			}
		}
		else if (Wait > 0.7f && !bComing && WayTo(Here, Home, At) > Touch + 30.0)
		{
			Path.Reset();
			if (bHasMid)
			{
				Path.Add(FVector(Mid.X, Mid.Y, Here.Z));
			}
			Path.Add(Home);
			Aside = EAside::Back;
		}
	}
	else if (Aside == EAside::Back)
	{
		FVector Next = Here;
		const bool bHome = WalkPath(Next, BackSpeed, Dt);
		if (Flat(Next, At) < Touch + 12.0 && Flat(Next, At) < Flat(Here, At))
		{
			Path.Insert(Next, 0);                                 // you stand in the way: wait a moment
		}
		else
		{
			Stride = Next - Here;
			Here = Next;
			if (bHome)
			{
				End();
			}
		}
	}

	if (!Here.Equals(Moved, 0.001))
	{
		Me.SetActorLocation(FVector(Here.X, Here.Y, Moved.Z));
	}
	if (Aside != EAside::No)
	{
		Me.SetActorRotation(FRotator(0.0, HomeYaw, 0.0));
		Feet(Body, Stride, bRifle, bCalm, Dt);
	}

	// solid, unless the two of you already overlap (a scene put them there): then you can get out first
	const double Room = Flat(Here, At) - Touch;
	if (bLetThrough && Room > 5.0)
	{
		bLetThrough = false;
		Push = Blocked = 0.0f;
	}
	bSolid = bThere && bFree && !bLetThrough && Room > (bSolid ? -3.0 : 1.0);
	const ECollisionResponse Want = bSolid ? ECR_Block : ECR_Overlap;
	if (Shape.GetCollisionResponseToChannel(ECC_Pawn) != Want)
	{
		Shape.SetCollisionResponseToChannel(ECC_Pawn, Want);
	}
	Last = Me.GetActorLocation();
	bKnown = true;
	bWalked = bWalks;
	return Aside != EAside::No;
}

FVector UGrifinikManners::GoRound(const FVector& From, const FVector& Step, const FVector& You, float Dt)
{
	const FVector Out = (From - You).GetSafeNormal2D();
	const FVector Across(-Out.Y, Out.X, 0.0);
	const double Length = Step.Size2D();
	Contact += Dt;
	if (Side == 0.0f)
	{
		// the way that leads on; head-on: where there is more room
		const double Along = (Step.GetSafeNormal2D() | Across);
		Side = Along < 0.0 ? -1.0f : 1.0f;
		if (FMath::Abs(Along) < 0.3 && !IsClear(From, From + Across * Side * 90.0) && IsClear(From, From - Across * Side * 90.0))
		{
			Side = -Side;
		}
	}
	const double Radius = FMath::Min<double>(Touch + Air, FMath::Max<double>(Flat(From, You), Touch) + 60.0 * Dt);
	for (int32 Try = 0; Try < 2; ++Try)
	{
		const FVector Dir = (From + Across * Side * Length - You).GetSafeNormal2D();
		const FVector Next(You.X + Dir.X * Radius, You.Y + Dir.Y * Radius, From.Z);
		if (IsClear(From, Next, false))                           // (they may brush past each other, rather than get stuck)
		{
			Stuck = FMath::Max(0.0f, Stuck - Dt);
			if (Contact > 3.0f * GiveUp)
			{
				bLetThrough = true;                               // round and round: enough
				++Through;
				Contact = 0.0f;
			}
			return Next;
		}
		Side = -Side;
	}
	Stuck += Dt;
	if (Stuck > GiveUp)
	{
		bLetThrough = true;
		++Through;
		Stuck = Contact = 0.0f;
	}
	return From;
}

FVector UGrifinikManners::KeepApart(const FVector& At, const FVector& Step, float Dt) const
{
	const FVector Ahead = Step.GetSafeNormal2D();
	if (Ahead.IsZero())
	{
		return At;
	}
	const FVector Right(-Ahead.Y, Ahead.X, 0.0);
	double Away = 0.0;
	for (const TWeakObjectPtr<UGrifinikManners>& Weak : Everybody)
	{
		const UGrifinikManners* Other = Weak.Get();
		if (!Other || Other == this || !Other->bSolid || Other->GetWorld() != GetWorld())
		{
			continue;
		}
		const FVector Off = At - Other->Last;
		const double Far = Off.Size2D();
		if (Far < Apart && FMath::Abs(Off.Z) < 100.0)
		{
			const double Beside = Off | Right;                    // (head-on: each keeps to the right)
			Away += (Beside > -4.0 ? 1.0 : -1.0) * FMath::Min(1.0, 1.6 * (1.0 - Far / Apart));
		}
	}
	if (FMath::Abs(Away) < 0.01)
	{
		return At;
	}
	const FVector Next = At + Right * FMath::Clamp(Away, -1.0, 1.0) * ApartSpeed * Dt;
	return IsClear(At, Next, false) ? Next : At;
}

bool UGrifinikManners::RoomBeside(const FVector& At, const FVector& Wish) const
{
	// is there a lane for you on one side of them? (your width and a bit)
	const FVector Right(-Wish.Y, Wish.X, 0.0);
	for (const double S : {1.0, -1.0})
	{
		const FVector Lane = At + Right * S * (Touch + 6.0);
		if (IsClear(Lane - Wish * 50.0, Lane + Wish * 50.0))
		{
			return true;
		}
	}
	return false;
}

bool UGrifinikManners::FindSpot(const FVector& From, const FVector& You, const FVector& Wish)
{
	const FVector Right(-Wish.Y, Wish.X, 0.0);
	const double Mine = ((From - You) | Right) < 0.0 ? -1.0 : 1.0;    // the side of your way they stand on already
	double Best = TNumericLimits<double>::Max();
	FVector Spot = FVector::ZeroVector, Corner = FVector::ZeroVector;
	bool bCorner = false;

	const auto Consider = [&](const FVector& Start, double Cost, bool bVia)
	{
		for (const double S : {Mine, -Mine})
		{
			for (const double Angle : {90.0, 60.0, 115.0, 35.0})
			{
				for (const double Length : {55.0, 75.0, 95.0, 125.0})
				{
					const double A = FMath::DegreesToRadians(Angle);
					const FVector Place = Start + (Wish * FMath::Cos(A) + Right * S * FMath::Sin(A)) * Length;
					const double Score = Cost + Length + (S == Mine ? 0.0 : 35.0) + FMath::Abs(Angle - 90.0) * 0.2;
					if (Score >= Best || FMath::Abs((Place - You) | Right) < Touch + 5.0      // out of your way
						|| WayTo(Start, Place, You) < Touch - 3.0                             // ...and not through you
						|| !IsClear(Start, Place) || !IsGoodPlace(Place))
					{
						continue;
					}
					Best = Score;
					Spot = Place;
					bCorner = bVia;
					Corner = Start;
				}
			}
		}
	};
	Consider(From, 0.0, false);
	for (double Back = 60.0; Back <= 240.0 && Best > Back + 90.0; Back += 45.0)      // first back, then to the side
	{
		const FVector Start = From + Wish * Back;
		if (!IsClear(From, Start))
		{
			break;
		}
		Consider(Start, Back + 30.0, true);
	}
	if (Best == TNumericLimits<double>::Max())
	{
		return false;
	}
	Path.Reset();
	if (bCorner)
	{
		Path.Add(Corner);
	}
	Path.Add(Spot);
	if (Aside == EAside::No)
	{
		bHasMid = bCorner;
		Mid = Corner;
	}
	else
	{
		bHasMid = true;                                           // (pushed on from there: back the way they came)
		Mid = From;
	}
	return true;
}

bool UGrifinikManners::IsClear(const FVector& From, const FVector& To, bool bPeople) const
{
	const UWorld* World = GetWorld();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrifinikManners), false, GetOwner());
	Params.AddIgnoredActor(UGameplayStatics::GetPlayerCharacter(this, 0));
	for (const TWeakObjectPtr<UGrifinikManners>& Weak : Everybody)
	{
		if (!bPeople && Weak.IsValid())
		{
			Params.AddIgnoredActor(Weak->GetOwner());
		}
	}
	const FCollisionShape Upright = FCollisionShape::MakeCapsule(PersonRadius, 62.0f);
	const FVector Up(0.0, 0.0, 12.0);                             // (above a sill or a cable on the floor)
	FHitResult Hit;
	if (!World->SweepSingleByChannel(Hit, From + Up, To + Up, FQuat::Identity, ECC_Pawn, Upright, Params))
	{
		return true;
	}
	// they lean against something already: away from it is fine
	return Hit.bStartPenetrating && !World->OverlapBlockingTestByChannel(To + Up, FQuat::Identity, ECC_Pawn, Upright, Params)
		&& !World->LineTraceSingleByChannel(Hit, From + Up, To + Up, ECC_Pawn, Params);
}

bool UGrifinikManners::FloorAt(const FVector& Place, double& Z) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrifinikFloor), false, GetOwner());
	Params.AddIgnoredActor(UGameplayStatics::GetPlayerCharacter(this, 0));
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Place, Place - FVector(0.0, 0.0, 150.0), ECC_Pawn, Params))
	{
		return false;
	}
	Z = Hit.ImpactPoint.Z;
	return true;
}

bool UGrifinikManners::IsGoodPlace(const FVector& Place) const
{
	for (const TWeakObjectPtr<UGrifinikManners>& Weak : Everybody)
	{
		const UGrifinikManners* Other = Weak.Get();
		if (!Other || Other == this || Other->GetWorld() != GetWorld() || Other->GetOwner()->IsHidden())
		{
			continue;
		}
		if (FMath::Abs(Other->Last.Z - Place.Z) < 100.0 && (Flat(Other->Last, Place) < 60.0
			|| (Other->Path.Num() > 0 && Flat(Other->Path.Last(), Place) < 60.0)))
		{
			return false;                                         // (somebody stands there, or is on the way there)
		}
	}
	double Floor = 0.0, Z = 0.0;
	if (!FloorAt(GetOwner()->GetActorLocation(), Floor))
	{
		return true;                                              // (no floor to compare with)
	}
	for (const FVector& Off : {FVector::ZeroVector, FVector(35, 0, 0), FVector(-35, 0, 0), FVector(0, 35, 0), FVector(0, -35, 0)})
	{
		if (!FloorAt(Place + Off, Z) || FMath::Abs(Z - Floor) > 20.0)
		{
			return false;                                         // an edge
		}
	}
	return true;
}

bool UGrifinikManners::WalkPath(FVector& At, float Speed, float Dt)
{
	double Left = Speed * Dt;
	while (Path.Num() > 0)
	{
		const FVector To(Path[0].X, Path[0].Y, At.Z);
		const double Far = Flat(At, To);
		if (Far > Left)
		{
			At += (To - At).GetSafeNormal2D() * Left;
			return false;
		}
		Left -= Far;
		At = To;
		Path.RemoveAt(0);
	}
	return true;
}

void UGrifinikManners::Feet(USkeletalMeshComponent* Body, const FVector& Step, bool bRifle, bool bCalm, float Dt) const
{
	if (!Body)
	{
		return;
	}
	const double Speed = Dt > 0.0f ? Step.Size2D() / Dt : 0.0;
	const TCHAR* Way = TEXT("Idle");
	if (Speed > 15.0)
	{
		const double Turn = FRotator::NormalizeAxis(Step.Rotation().Yaw - HomeYaw);
		Way = FMath::Abs(Turn) < 45.0 ? TEXT("Fwd") : FMath::Abs(Turn) > 135.0 ? TEXT("Bwd") : Turn > 0.0 ? TEXT("Right") : TEXT("Left");
	}
	const bool bIdle = Speed <= 15.0;
	const FString All = TEXT("/Game/Characters/Mannequins/Anims/");
	FString Path1;
	if (bRifle && bCalm)
	{
		const FString Name = bIdle ? TEXT("A_Rifle_Calm_Idle") : FCString::Strcmp(Way, TEXT("Fwd")) == 0
			? TEXT("A_Rifle_Calm_Walk") : FString::Printf(TEXT("A_Rifle_Calm_Walk_%s"), Way);
		Path1 = TEXT("/Game/Characters/Anims/") + Name + TEXT(".") + Name;
	}
	else if (bRifle)
	{
		const FString Name = bIdle ? TEXT("MF_Rifle_Idle_ADS") : FString::Printf(TEXT("MF_Rifle_Walk_%s"), Way);
		Path1 = All + (bIdle ? TEXT("Rifle/") : TEXT("Rifle/Walk/")) + Name + TEXT(".") + Name;
	}
	else
	{
		const FString Name = bIdle ? TEXT("MM_Idle") : FString::Printf(TEXT("MF_Unarmed_Walk_%s"), Way);
		Path1 = All + (bIdle ? TEXT("Unarmed/") : TEXT("Unarmed/Walk/")) + Name + TEXT(".") + Name;
	}
	if (UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *Path1))
	{
		UGrifinikStoryLibrary::PlaySmooth(Body, Anim, true, 0.18f);
		const double Size = FMath::Max(0.3, Body->GetComponentScale().Z);
		UGrifinikStoryLibrary::SetSmoothRate(Body, bIdle ? 1.0f : static_cast<float>(Speed / (160.0 * Size)));
	}
}
