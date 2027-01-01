#include "GrifinikEscort.h"

#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"

namespace
{
	constexpr double EscortStrip = 100.0;          // you may be this far beside the track (cm)
	constexpr double Soft = 4.25;            // the last 40 cm slow you down: cm/s for every cm that is left
	constexpr double BackRoom = 150.0;       // you may walk this far back
	constexpr double FrontRoom = 120.0;      // you don't come nearer than this to the soldier in front
	constexpr double WalkSpeed = 168.0;      // the line's pace (a bit less than your walk, 170: so the sprint meter rests)
	constexpr double GapFront = 240.0;       // he likes to be this far ahead of you
	constexpr double GapBack = 220.0;        // ...and the other one this far behind you
	constexpr double WaitAt = 360.0;         // he waits when you are further behind than this
	constexpr double GoOnAt = 300.0;
	constexpr double Jump = 300.0;           // further than this in one frame: a scene (or a test) has put you there
	constexpr double StuckTime = 3.0;

	bool IsFrozen(const ACharacter& You)
	{
		const FBoolProperty* Property = FindFProperty<FBoolProperty>(You.GetClass(), TEXT("bFrozen"));
		return Property && Property->GetPropertyValue_InContainer(&You);
	}

	const UGrifinikEscort* EscortOf(const ACharacter* You)
	{
		return You ? You->FindComponentByClass<UGrifinikEscort>() : nullptr;
	}

	FVector2D Flat(const AActor& Who)
	{
		return FVector2D(Who.GetActorLocation());
	}
}

// ---------------------------------------------------------------------------------------------------------------
// The track
// ---------------------------------------------------------------------------------------------------------------

void UGrifinikEscort::FTrack::Set(const TArray<FVector2D>& InPoints)
{
	Points.Reset();
	Way.Reset();
	for (const FVector2D& P : InPoints)
	{
		if (Points.Num() == 0)
		{
			Points.Add(P);
			Way.Add(0.0);
		}
		else if (const double Far = FVector2D::Distance(Points.Last(), P); Far > 1.0)
		{
			Way.Add(Way.Last() + Far);
			Points.Add(P);
		}
	}
}

double UGrifinikEscort::FTrack::Nearest(const FVector2D& At, double From, double To, FVector2D& Place, FVector2D& Ahead) const
{
	double Best = TNumericLimits<double>::Max(), Found = 0.0;
	Place = Points.Num() > 0 ? Points[0] : At;
	for (int32 i = 0; i + 1 < Points.Num(); ++i)
	{
		if (Way[i + 1] < From || Way[i] > To)
		{
			continue;
		}
		const double Long = Way[i + 1] - Way[i];
		const FVector2D Dir = (Points[i + 1] - Points[i]) / Long;
		const double T = FMath::Clamp((At - Points[i]) | Dir, FMath::Max(0.0, From - Way[i]), FMath::Min(Long, To - Way[i]));
		const FVector2D Here = Points[i] + Dir * T;
		const double Far = FVector2D::Distance(At, Here);
		if (Far < Best - 0.001)
		{
			Best = Far;
			Found = Way[i] + T;
			Place = Here;
			Ahead = Dir;
		}
	}
	return Found;
}

// ---------------------------------------------------------------------------------------------------------------
// Start and end
// ---------------------------------------------------------------------------------------------------------------

UGrifinikEscort::UGrifinikEscort()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UGrifinikEscort::StartLine(ACharacter* You, AActor* InFront, AActor* InBack, bool bBack, const TArray<FVector>& Route, FVector Beyond)
{
	if (!You || !InFront || Route.Num() == 0)
	{
		return;
	}
	UGrifinikEscort* E = You->FindComponentByClass<UGrifinikEscort>();
	if (!E)
	{
		E = NewObject<UGrifinikEscort>(You, NAME_None, RF_Transient);
		E->RegisterComponent();
		// after your keys were read, before you move
		if (AController* Controller = You->GetController())
		{
			E->AddTickPrerequisiteActor(Controller);
		}
		You->GetCharacterMovement()->AddTickPrerequisiteComponent(E);
	}
	E->Stop();

	TArray<FVector2D> Points = {Flat(*InFront)};
	for (const FVector& P : Route)
	{
		Points.Add(FVector2D(P));
	}
	if (!Beyond.IsNearlyZero())
	{
		Points.Add(FVector2D(Beyond));
	}
	E->Track.Set(Points);
	E->Front = InFront;
	E->bHasBack = bBack && InBack;
	E->Back = E->bHasBack ? InBack : nullptr;
	E->bOn = true;
	E->bKnown = E->bJoined = E->bFrontWaits = false;
	E->bBackWaits = true;
	E->YourPace = E->Still = E->Stuck = E->Held = E->FrontOff = E->ExtraSide = E->ExtraBack = 0.0;

	if (E->bHasBack)
	{
		// he walks to the place where you stand now, and then where you have walked
		FVector2D Place, Dir;
		const double Mine = E->Track.Nearest(Flat(*You), 0.0, E->Track.Length(), Place, Dir);
		const double Z = InBack->GetActorLocation().Z;
		TArray<FVector2D> Way = {Flat(*InBack), Flat(*You)};
		for (int32 i = 0; i < E->Track.Points.Num(); ++i)
		{
			if (E->Track.Way[i] > Mine + 30.0)
			{
				Way.Add(E->Track.Points[i]);
			}
		}
		E->BackTrack.Set(Way);
		for (int32 i = 1; i < E->BackTrack.Points.Num(); ++i)
		{
			E->BackWay.Add(FVector(E->BackTrack.Points[i], Z));
		}
	}
	E->Measure(*You, 0.0f);
	E->SetComponentTickEnabled(true);
}

void UGrifinikEscort::Stop()
{
	bOn = bHasBack = false;
	Front = Back = nullptr;
	BackWay.Reset();
	PaceA = PaceB = 0.0;
	SetComponentTickEnabled(false);
}

void UGrifinikEscort::EndLine(ACharacter* You)
{
	if (UGrifinikEscort* E = You ? You->FindComponentByClass<UGrifinikEscort>() : nullptr)
	{
		E->Stop();
	}
}

void UGrifinikEscort::FrontLeaves(ACharacter* You)
{
	if (UGrifinikEscort* E = You ? You->FindComponentByClass<UGrifinikEscort>() : nullptr)
	{
		E->Front = nullptr;
	}
}

bool UGrifinikEscort::InLine(const ACharacter* You)
{
	const UGrifinikEscort* E = EscortOf(You);
	return E && E->bOn;
}

TArray<FVector> UGrifinikEscort::BackRoute(const ACharacter* You)
{
	const UGrifinikEscort* E = EscortOf(You);
	return E ? E->BackWay : TArray<FVector>();
}

double UGrifinikEscort::FrontPace(const ACharacter* You)
{
	const UGrifinikEscort* E = EscortOf(You);
	return E && E->bOn && E->Front.IsValid() ? E->PaceA : -1.0;
}

double UGrifinikEscort::BackPace(const ACharacter* You)
{
	const UGrifinikEscort* E = EscortOf(You);
	return E && E->bOn && E->bHasBack ? E->PaceB : -1.0;
}

double UGrifinikEscort::StoodStill(const ACharacter* You)
{
	const UGrifinikEscort* E = EscortOf(You);
	return E && E->bOn ? E->Still : 0.0;
}

void UGrifinikEscort::GetLine(const ACharacter* You, double& Beside, double& Width, double& Ahead, double& Behind)
{
	Beside = Width = Ahead = Behind = 0.0;
	if (const UGrifinikEscort* E = EscortOf(You))
	{
		Beside = E->Beside;
		Width = E->Width;
		Ahead = E->Ahead;
		Behind = E->Behind;
	}
}

// ---------------------------------------------------------------------------------------------------------------
// Every frame
// ---------------------------------------------------------------------------------------------------------------

void UGrifinikEscort::Measure(const ACharacter& You, float Dt)
{
	const FVector2D At = Flat(You);
	const bool bJumped = !bKnown || FVector2D::Distance(At, Last) > Jump;
	FVector2D Place, Dir = Along;
	const double Before = S;
	S = bJumped ? Track.Nearest(At, 0.0, Track.Length(), Place, Dir) : Track.Nearest(At, S - 200.0, S + 200.0, Place, Dir);
	const FVector2D Off = At - Place;
	Beside = Off.Size();
	Along = Dir;
	Out = FVector2D::ZeroVector;
	if (Beside > 1.0)
	{
		Out = Off / Beside;
		const FVector2D Across(-Out.Y, Out.X);          // (round a corner the way bends with it)
		if (FMath::Abs(Across | Dir) > 0.05)
		{
			Along = (Across | Dir) > 0.0 ? Across : -Across;
		}
	}

	if (bJumped)
	{
		bJoined = false;
		Width = Beside + 150.0;
		Furthest = S;
		ExtraSide = ExtraBack = 0.0;
	}
	if (!bJoined && Beside < EscortStrip)
	{
		bJoined = true;
		Furthest = S;
	}
	// the strip is as wide as you need it at first and gets narrower while you come in. It never pulls you
	if (ExtraSide > 0.0 && Beside < EscortStrip - 5.0 && FMath::Abs(S - ExtraAt) > 150.0)
	{
		ExtraSide = 0.0;                              // (you are round it)
	}
	Width = FMath::Max(EscortStrip + ExtraSide, FMath::Min(Width, Beside + (bJoined ? 30.0 : 150.0)));
	if (S > Furthest)
	{
		Furthest = S;
		ExtraBack = 0.0;
	}

	const double YourRest = Track.Length() - S + FMath::Max(0.0, Beside - EscortStrip);
	if (Dt > 0.0f)
	{
		const double Speed = bJumped ? 0.0 : FMath::Clamp((S - Before) / Dt, 0.0, 250.0);
		YourPace = FMath::FInterpTo(YourPace, Speed, static_cast<double>(Dt), 6.0);
	}

	if (const AActor* A = Front.Get())
	{
		const FVector2D His = Flat(*A);
		FrontS = bKnown ? Track.Nearest(His, FrontS - 100.0, FrontS + 300.0, Place, Dir) : Track.Nearest(His, 0.0, 50.0, Place, Dir);
		Ahead = YourRest - (Track.Length() - FrontS);
		const double Gap = FMath::Max(Ahead, FVector2D::Distance(His, At));
		bFrontWaits = Ahead > 0.0 && Gap > (bFrontWaits ? GoOnAt : WaitAt);
		PaceA = bFrontWaits ? 0.0 : Ahead < 30.0 ? 240.0 : FMath::Clamp(170.0 + 0.8 * (GapFront - Gap), 130.0, 215.0);
	}
	if (const AActor* B = bHasBack ? Back.Get() : nullptr)
	{
		const FVector2D His = Flat(*B);
		const bool bLost = bKnown && FVector2D::Distance(His, BackTrack.Points[0]) > 1.0 && Behind > 900.0;
		const double From = bKnown && !bLost ? BackS - 100.0 : 0.0;
		BackS = BackTrack.Nearest(His, From, bKnown && !bLost ? BackS + 300.0 : (bLost ? BackTrack.Length() : 1.0), Place, Dir);
		Behind = BackTrack.Length() - BackS + FVector2D::Distance(His, Place) - YourRest;
		const double Want = YourPace + 1.5 * (Behind - GapBack);
		bBackWaits = Want < (bBackWaits ? 45.0 : 25.0);
		PaceB = bBackWaits ? 0.0 : FMath::Min(Want, Behind > 600.0 ? 480.0 : 235.0);
	}
	Last = At;
	bKnown = true;
}

FVector2D UGrifinikEscort::Limit(const FVector2D& Speed) const
{
	double Side = Speed | Out;
	double On = Speed | Along;
	if (Side > 0.0)
	{
		Side = FMath::Min(Side, Soft * FMath::Max(0.0, Width - Beside));
	}
	if (On > 0.0 && Front.IsValid() && FrontOff <= 0.0)
	{
		On = FMath::Min(On, Soft * FMath::Max(0.0, Ahead - FrontRoom));
	}
	else if (On < 0.0 && bJoined)
	{
		On = FMath::Max(On, -Soft * FMath::Max(0.0, S - (Furthest - BackRoom - ExtraBack)));
	}
	const FVector2D Rest = Out.IsNearlyZero() ? Speed - Along * (Speed | Along) : FVector2D::ZeroVector;
	return Out * Side + Along * On + Rest;
}

void UGrifinikEscort::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	ACharacter* You = Cast<ACharacter>(GetOwner());
	UCharacterMovementComponent* Move = You ? You->GetCharacterMovement() : nullptr;
	if (!bOn || !Move || DeltaTime <= 0.0f)
	{
		return;
	}
	if (IsFrozen(*You))
	{
		Stop();                                        // a scene has you now
		return;
	}
	Measure(*You, DeltaTime);
	You->StopJumping();

	// your keys, without the part that leads out of the line
	const double Top = FMath::Max(1.0, static_cast<double>(Move->GetMaxSpeed()));
	const FVector Keys = You->ConsumeMovementInputVector().GetClampedToMaxSize2D(1.0);
	const FVector2D Want = FVector2D(Keys) * FMath::Min(WalkSpeed, Top);
	const FVector2D Go = Limit(Want);
	if (!Go.IsNearlyZero(0.5))
	{
		You->AddMovementInput(FVector(Go / Top, 0.0), 1.0f, true);
	}
	const FVector2D Speed(Move->Velocity);
	const FVector2D Slow = Limit(Speed);
	Move->Velocity.X = Slow.X;
	Move->Velocity.Y = Slow.Y;

	// something is in your way for a while: then the strip gives you room to go round it
	const double Real = Speed.Size();
	Still = Real < 25.0 ? Still + DeltaTime : 0.0;
	Stuck = Go.Size() > 60.0 && Real < 20.0 ? Stuck + DeltaTime : 0.0;
	if (Stuck > StuckTime)
	{
		Stuck = 0.0;
		ExtraSide += 80.0;
		ExtraBack += 100.0;
		ExtraAt = S;
	}
	// the soldier in front does not get on, and you want to: then you may pass him
	FrontOff = FMath::Max(0.0, FrontOff - DeltaTime);
	const bool bHeld = Front.IsValid() && (Want | Along) > 80.0 && (Go | Along) < 20.0;
	if (!bHeld || FMath::Abs(FrontS - HeldFrontS) > 30.0)
	{
		Held = 0.0;
		HeldFrontS = FrontS;
	}
	else if ((Held += DeltaTime) > StuckTime)
	{
		Held = 0.0;
		FrontOff = 4.0;
	}
}
