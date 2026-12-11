#include "GrifinikMenuGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GrifinikMenuWidget.h"
#include "GrifinikProgress.h"
#include "GrifinikSettings.h"
#include "GrifinikWorldData.h"
#include "GrifinikWorldMap.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"

AGrifinikMenuGameMode::AGrifinikMenuGameMode()
{
	DefaultPawnClass = nullptr;     // nobody walks around on the map: the controller flies the camera
	PlayerControllerClass = AGrifinikMenuPlayerController::StaticClass();
	HUDClass = AHUD::StaticClass();
}

// ---------------------------------------------------------------------------------------------------------------

namespace
{
	float SmootherStep(float T)
	{
		T = FMath::Clamp(T, 0.0f, 1.0f);
		return T * T * T * (T * (T * 6.0f - 15.0f) + 10.0f);
	}

	UGrifinikProgressSubsystem* Progress(const UObject* Ctx)
	{
		return UGrifinikProgressSubsystem::Get(Ctx);
	}
}

AGrifinikMenuPlayerController::AGrifinikMenuPlayerController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	bShowMouseCursor = true;
	bAutoManageActiveCameraTarget = false;
}

void AGrifinikMenuPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalController())
	{
		return;
	}
	UWorld* World = GetWorld();
	for (TActorIterator<AGrifinikWorldMap> It(World); It; ++It)
	{
		Map = *It;
		break;
	}
	if (!Map)
	{
		Map = World->SpawnActor<AGrifinikWorldMap>();
	}

	// the camera above the map, with its look: dark, a vignette, a little bloom, a fixed exposure
	FActorSpawnParameters SP;
	SP.Name = TEXT("MapCamera");
	SP.NameMode = FActorSpawnParameters::ESpawnActorNameMode::Requested;
	MapCamera = World->SpawnActor<ACameraActor>(SP);
	UCameraComponent* Cam = MapCamera->GetCameraComponent();
	Cam->SetConstraintAspectRatio(false);
	Cam->PostProcessBlendWeight = 1.0f;
	FPostProcessSettings& PP = Cam->PostProcessSettings;
	PP.bOverride_AutoExposureMethod = true;
	PP.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
	PP.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	PP.AutoExposureApplyPhysicalCameraExposure = false;
	PP.bOverride_AutoExposureBias = true;
	PP.AutoExposureBias = 0.0f;
	PP.bOverride_VignetteIntensity = true;
	PP.VignetteIntensity = 0.85f;
	PP.bOverride_BloomIntensity = true;
	PP.BloomIntensity = 0.85f;
	PP.bOverride_LensFlareIntensity = true;
	PP.LensFlareIntensity = 0.0f;
	PP.bOverride_MotionBlurAmount = true;
	PP.MotionBlurAmount = 0.0f;
	PP.bOverride_FilmGrainIntensity = true;
	PP.FilmGrainIntensity = 0.12f;
	PP.bOverride_ColorSaturation = true;
	PP.ColorSaturation = FVector4(0.82f, 0.82f, 0.82f, 1.0f);
	PP.bOverride_ColorContrast = true;
	PP.ColorContrast = FVector4(1.06f, 1.06f, 1.06f, 1.0f);
	PP.bOverride_ColorGain = true;
	PP.ColorGain = FVector4(0.96f, 1.0f, 1.06f, 1.0f);
	PP.bOverride_DynamicGlobalIlluminationMethod = true;
	PP.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::None;
	PP.bOverride_ReflectionMethod = true;
	PP.ReflectionMethod = EReflectionMethod::None;
	SetViewTarget(MapCamera);

	Menu = CreateWidget<UGrifinikMenuWidget>(this, UGrifinikMenuWidget::StaticClass());
	Menu->Build(EGrifinikMenuMode::MainMenu);
	TWeakObjectPtr<AGrifinikMenuPlayerController> WeakThis(this);
	Menu->OnAction = [WeakThis](FName Action)
	{
		if (WeakThis.IsValid())
		{
			WeakThis->OnMenuAction(Action);
		}
	};
	Menu->AddToViewport(0);
	RefreshFromProgress();

	bShowMouseCursor = true;
	FInputModeUIOnly InputMode;
	InputMode.SetWidgetToFocus(Menu->TakeWidget());
	InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(InputMode);

	UGrifinikProgressSubsystem* P = Progress(this);
	const bool bReturn = P && P->ConsumeReturnToMap() && P->HasGame() && GrifinikWorld::FindLocation(P->GetProgress()->LocationId);
	if (P)
	{
		P->ConsumeFadeIn();   // the menu fades in by itself
	}
	Menu->FadeTo(1.0f, 0.0f);
	if (bReturn)
	{
		// back from a mission: start right above the place, then pull back to the overview
		const UGrifinikProgressSave* S = P->GetProgress();
		TargetLocation = S->LocationId;
		const FMapLocation* L = GrifinikWorld::FindLocation(TargetLocation);
		const FGrifinikMission* M = GrifinikWorld::FindMission(S->MissionId);
		Menu->ShowCard(L->Name, S->CheckpointTitle, M ? M->Title : FString());
		Flow = EGrifinikMenuFlow::ReturnIntro;
		Current = LocationPose(TargetLocation);
		Menu->SetInteractive(false);
		Menu->FadeTo(0.0f, 1.0f);
	}
	else
	{
		Flow = EGrifinikMenuFlow::Intro;
		Current = OverviewPose();
		Menu->SetInteractive(false);
		Menu->FadeTo(0.0f, 1.4f);
	}
	FlowTime = 0.0f;
	ApplyPose(Current);
}

void AGrifinikMenuPlayerController::RefreshFromProgress()
{
	UGrifinikProgressSubsystem* P = Progress(this);
	const UGrifinikProgressSave* S = P ? P->GetProgress() : nullptr;
	const bool bHas = P && P->HasGame();
	FString Sub;
	if (bHas)
	{
		const FMapLocation* L = GrifinikWorld::FindLocation(S->LocationId);
		Sub = FString::Printf(TEXT("%s  \u00B7  %s"), L ? *L->Name : TEXT("?"), *S->CheckpointTitle);
	}
	if (Menu)
	{
		Menu->SetContinueInfo(bHas, Sub);
	}
	if (Map)
	{
		Map->SetVisited(bHas ? S->VisitedLocations : TArray<FName>());
		Map->SetLastLocation(bHas ? S->LocationId : NAME_None);
	}
}

void AGrifinikMenuPlayerController::OnMenuAction(FName Action)
{
	UGrifinikProgressSubsystem* P = Progress(this);
	const UGrifinikProgressSave* S = P ? P->GetProgress() : nullptr;
	if (Action == TEXT("Continue"))
	{
		if (Flow == EGrifinikMenuFlow::Overview && P && P->HasGame())
		{
			StartFlight(S->bMissionComplete ? EGrifinikMenuPurpose::Epilogue : EGrifinikMenuPurpose::Continue, S->LocationId);
		}
	}
	else if (Action == TEXT("NewGame"))
	{
		if (Flow != EGrifinikMenuFlow::Overview)
		{
			return;
		}
		if (P && P->HasGame())
		{
			Menu->ShowConfirmPage(TEXT("Start over?\nYour progress will be lost."), TEXT("Start over"), TEXT("ConfirmNewGame"));
		}
		else
		{
			OnMenuAction(TEXT("ConfirmNewGame"));
		}
	}
	else if (Action == TEXT("ConfirmNewGame"))
	{
		if (Flow == EGrifinikMenuFlow::Overview)
		{
			const FGrifinikCheckpoint* First = GrifinikWorld::FirstCheckpoint(GrifinikWorld::FirstMission());
			StartFlight(EGrifinikMenuPurpose::NewGame, First ? First->Location : FName(TEXT("facility")));
		}
	}
	else if (Action == TEXT("Quit"))
	{
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
	}
	else if (Action == TEXT("Skip"))
	{
		if (Flow == EGrifinikMenuFlow::Hold)
		{
			EndHold(false);
		}
		else if (Flow == EGrifinikMenuFlow::ReturnIntro && FlowTime > 0.4f)
		{
			Menu->HideCard(0.4f);
			StartFlyBack();
		}
	}
	else if (Action == TEXT("Back"))
	{
		if (Flow == EGrifinikMenuFlow::Hold || Flow == EGrifinikMenuFlow::FlyIn)
		{
			EndHold(true);
		}
	}
}

void AGrifinikMenuPlayerController::StartFlight(EGrifinikMenuPurpose InPurpose, FName Location)
{
	if (!GrifinikWorld::FindLocation(Location) || !Map)
	{
		return;
	}
	Purpose = InPurpose;
	TargetLocation = Location;
	From = Current;
	Flow = EGrifinikMenuFlow::FlyIn;
	FlowTime = 0.0f;
	bCardShown = false;
	bRevealStarted = false;
	Menu->SetInteractive(false);
	Menu->SetPanelShown(false);

	UGrifinikProgressSubsystem* P = Progress(this);
	const UGrifinikProgressSave* S = P ? P->GetProgress() : nullptr;
	VisitedBefore = (P && P->HasGame()) ? S->VisitedLocations : TArray<FName>();
	LastBefore = (P && P->HasGame()) ? S->LocationId : NAME_None;
	if (Purpose == EGrifinikMenuPurpose::NewGame)
	{
		// a new game forgets every place: the fog rolls back in, then clears again as you arrive (discovering it)
		for (const FName& V : VisitedBefore)
		{
			Map->ForgetLocation(V, 0.9f);
		}
	}
	else
	{
		// the fog parts a little more around the place as you come down
		Map->SetRevealBoost(Location, 0.35f);
	}
}

void AGrifinikMenuPlayerController::EndHold(bool bBack)
{
	Menu->SetSkipHint(false);
	if (Purpose == EGrifinikMenuPurpose::Epilogue || bBack)
	{
		Menu->HideCard(0.6f);
		if (Purpose == EGrifinikMenuPurpose::NewGame)
		{
			// changed your mind: the map is as it was
			if (!VisitedBefore.Contains(TargetLocation))
			{
				Map->ForgetLocation(TargetLocation, 1.0f);
			}
			for (const FName& V : VisitedBefore)
			{
				Map->RevealLocation(V, 1.0f);
			}
			Map->SetLastLocation(LastBefore);
		}
		StartFlyBack();
		return;
	}
	Flow = EGrifinikMenuFlow::FadeOut;
	FlowTime = 0.0f;
	Menu->FadeTo(1.0f, 0.7f);
}

void AGrifinikMenuPlayerController::StartFlyBack()
{
	From = Current;
	Flow = EGrifinikMenuFlow::FlyBack;
	FlowTime = 0.0f;
	bMenuReturned = false;
	if (Map)
	{
		Map->SetRevealBoost(TargetLocation, 0.0f);
	}
}

void AGrifinikMenuPlayerController::EnterOverview()
{
	Flow = EGrifinikMenuFlow::Overview;
	FlowTime = 0.0f;
	Purpose = EGrifinikMenuPurpose::None;
	if (Map && Map->IsRouteVisible())
	{
		Map->FadeOutRoute(1.2f);
	}
}

void AGrifinikMenuPlayerController::OpenMission()
{
	UGrifinikProgressSubsystem* P = Progress(this);
	if (!P)
	{
		return;
	}
	FName MissionId;
	int32 Code = 0;
	if (Purpose == EGrifinikMenuPurpose::NewGame)
	{
		P->ResetProgress();
		MissionId = GrifinikWorld::FirstMission();
		const FGrifinikCheckpoint* First = GrifinikWorld::FirstCheckpoint(MissionId);
		Code = First ? First->StartCode : 0;
	}
	else
	{
		const UGrifinikProgressSave* S = P->GetProgress();
		MissionId = S->MissionId;
		const FGrifinikCheckpoint* C = GrifinikWorld::FindCheckpoint(S->MissionId, S->CheckpointId);
		Code = C ? C->StartCode : 0;
	}
	const FGrifinikMission* M = GrifinikWorld::FindMission(MissionId);
	if (!M)
	{
		return;
	}
	P->RequestStart(Code);
	P->SetFadeInOnNextLevel(true);
	LastRequestedStart = Code;
	PendingMap = M->MapPath;
	UGameplayStatics::OpenLevel(this, FName(*M->MapPath));
}

FGrifinikCamPose AGrifinikMenuPlayerController::OverviewPose() const
{
	FGrifinikCamPose P;
	const float T = DriftClock;
	P.Focus = Map ? Map->MapToWorld(FVector2D(-0.10, -0.06)) : FVector::ZeroVector;
	// a slow drift, as if the camera were breathing above the table
	P.Focus += FVector(380.0f * FMath::Sin(T * 2.0f * PI / 61.0f), 520.0f * FMath::Sin(T * 2.0f * PI / 47.0f + 1.0f), 0.0f);
	P.Distance = 27500.0f * (1.0f + 0.012f * FMath::Sin(T * 2.0f * PI / 39.0f));
	P.Pitch = -55.0f + 1.2f * FMath::Sin(T * 2.0f * PI / 71.0f);
	P.Yaw = 2.0f * FMath::Sin(T * 2.0f * PI / 53.0f);
	P.Fov = 50.0f;
	return P;
}

FGrifinikCamPose AGrifinikMenuPlayerController::LocationPose(FName Location) const
{
	FGrifinikCamPose P;
	const FMapLocation* L = GrifinikWorld::FindLocation(Location);
	P.Focus = (Map && L) ? Map->GroundAt(L->MapPosition) : FVector::ZeroVector;
	P.Distance = 5800.0f;
	P.Pitch = -63.0f;
	P.Yaw = 14.0f;
	P.Fov = 42.0f;
	return P;
}

FGrifinikCamPose AGrifinikMenuPlayerController::Blend(const FGrifinikCamPose& A, const FGrifinikCamPose& B, float T, float Arc)
{
	const float E = SmootherStep(T);
	FGrifinikCamPose P;
	P.Focus = FMath::Lerp(A.Focus, B.Focus, E);
	P.Distance = FMath::Exp(FMath::Lerp(FMath::Loge(A.Distance), FMath::Loge(B.Distance), E)) * (1.0f + Arc * FMath::Sin(PI * E));
	P.Pitch = FMath::Lerp(A.Pitch, B.Pitch, E);
	P.Yaw = FMath::Lerp(A.Yaw, B.Yaw, E);
	P.Fov = FMath::Lerp(A.Fov, B.Fov, E);
	// a gentle sideways curve, so the move is an arc and not a straight zoom
	const FVector Right = FRotator(0.0f, P.Yaw, 0.0f).RotateVector(FVector::RightVector);
	P.Focus += Right * (Arc * 9000.0f * FMath::Sin(PI * E));
	return P;
}

void AGrifinikMenuPlayerController::ApplyPose(const FGrifinikCamPose& Pose)
{
	if (!MapCamera)
	{
		return;
	}
	const FRotator Rot(Pose.Pitch, Pose.Yaw, 0.0f);
	MapCamera->SetActorLocationAndRotation(Pose.Focus - Rot.Vector() * Pose.Distance, Rot);
	MapCamera->GetCameraComponent()->SetFieldOfView(Pose.Fov);
}

void AGrifinikMenuPlayerController::UpdateCamera(float DeltaSeconds)
{
	switch (Flow)
	{
	case EGrifinikMenuFlow::Intro:
		Current = OverviewPose();
		if (FlowTime > 0.35f && !Menu->IsPanelShown())
		{
			Menu->ShowMainPage();
			Menu->SetPanelShown(true);
			Menu->SetInteractive(true);
		}
		if (FlowTime > 1.2f)
		{
			EnterOverview();
		}
		break;

	case EGrifinikMenuFlow::Overview:
		Current = OverviewPose();
		break;

	case EGrifinikMenuFlow::FlyIn:
	{
		const float T = FlowTime / FlightSeconds;
		Current = Blend(From, LocationPose(TargetLocation), T, 0.08f);
		if (Purpose == EGrifinikMenuPurpose::NewGame && T > 0.45f && !bRevealStarted)
		{
			bRevealStarted = true;
			Map->RevealLocation(TargetLocation, 2.2f);
			Map->SetLastLocation(TargetLocation);
		}
		if (T > 0.72f && !bCardShown)
		{
			bCardShown = true;
			const FMapLocation* L = GrifinikWorld::FindLocation(TargetLocation);
			UGrifinikProgressSubsystem* P = Progress(this);
			const UGrifinikProgressSave* S = P ? P->GetProgress() : nullptr;
			if (Purpose == EGrifinikMenuPurpose::NewGame)
			{
				const FGrifinikCheckpoint* First = GrifinikWorld::FirstCheckpoint(GrifinikWorld::FirstMission());
				const FGrifinikMission* M = GrifinikWorld::FindMission(GrifinikWorld::FirstMission());
				Menu->ShowCard(L->Name, First ? First->Title : FString(), M ? M->Title : FString());
			}
			else if (Purpose == EGrifinikMenuPurpose::Epilogue)
			{
				const FGrifinikMission* M = GrifinikWorld::FindMission(S->MissionId);
				Menu->ShowCard(L->Name, M ? M->EndLine : FString(), M ? M->EndLine2 : FString());
			}
			else
			{
				const FGrifinikMission* M = GrifinikWorld::FindMission(S->MissionId);
				Menu->ShowCard(L->Name, S->CheckpointTitle, M ? M->Title : FString());
			}
		}
		if (T >= 1.0f)
		{
			Flow = EGrifinikMenuFlow::Hold;
			FlowTime = 0.0f;
			HoldLength = HoldSeconds;
			Menu->SetSkipHint(true);
			if (Purpose == EGrifinikMenuPurpose::Epilogue)
			{
				Map->ShowRoute(TargetLocation, 3.2f);
				HoldLength = 6.5f;
			}
		}
		break;
	}

	case EGrifinikMenuFlow::Hold:
	{
		FGrifinikCamPose P = LocationPose(TargetLocation);
		const float K = SmootherStep(FMath::Min(FlowTime / 8.0f, 1.0f));
		P.Distance *= 1.0f - 0.05f * K;     // a slow push in while the card is up
		P.Yaw += 2.5f * K;
		Current = P;
		if (FlowTime >= HoldLength)
		{
			EndHold(false);
		}
		break;
	}

	case EGrifinikMenuFlow::FadeOut:
		if (FlowTime >= 0.8f && PendingMap.IsEmpty())
		{
			OpenMission();
		}
		break;

	case EGrifinikMenuFlow::FlyBack:
	{
		const float T = FlowTime / FlightSeconds;
		Current = Blend(From, OverviewPose(), T, 0.05f);
		if (T > 0.68f && !bMenuReturned)
		{
			bMenuReturned = true;
			Menu->ShowMainPage();
			Menu->SetPanelShown(true);
			Menu->SetInteractive(true);
		}
		if (T >= 1.0f)
		{
			EnterOverview();
		}
		break;
	}

	case EGrifinikMenuFlow::ReturnIntro:
	{
		FGrifinikCamPose P = LocationPose(TargetLocation);
		P.Distance *= 1.0f - 0.03f * SmootherStep(FlowTime / 2.6f);
		Current = P;
		if (FlowTime > 2.4f)
		{
			Menu->HideCard(0.7f);
			StartFlyBack();
		}
		break;
	}
	}
	ApplyPose(Current);
}

void AGrifinikMenuPlayerController::UpdateLabels()
{
	if (!Map || !Menu)
	{
		return;
	}
	float Target = 0.0f;
	if (Flow == EGrifinikMenuFlow::Intro || Flow == EGrifinikMenuFlow::Overview ||
		(Flow == EGrifinikMenuFlow::FlyBack && FlowTime > FlightSeconds * 0.45f) ||
		(Flow == EGrifinikMenuFlow::FlyIn && FlowTime < FlightSeconds * 0.5f))
	{
		Target = 1.0f;
	}
	LabelAlpha = FMath::FInterpConstantTo(LabelAlpha, Target, GetWorld()->GetDeltaSeconds(), 2.5f);

	TArray<FString> Names;
	TArray<FVector2D> Pixels;
	TArray<bool> Visible;
	for (const FName& Id : Map->GetMarkerLocations())
	{
		const FMapLocation* L = GrifinikWorld::FindLocation(Id);
		FVector Anchor;
		FVector2D Screen;
		const bool bOk = L && Map->GetLabelAnchor(Id, Anchor) && ProjectWorldLocationToScreen(Anchor, Screen, true);
		Names.Add(L ? L->Name : FString());
		Pixels.Add(Screen);
		Visible.Add(bOk);
	}
	Menu->SetLabels(Names, Pixels, Visible, LabelAlpha * LabelAlpha);
}

void AGrifinikMenuPlayerController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Menu || !Map)
	{
		return;
	}
	DriftClock += DeltaSeconds;
	FlowTime += DeltaSeconds;
	if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(this))
	{
		S->TickPendingDisplayApply(DeltaSeconds);
	}
	UpdateCamera(DeltaSeconds);
	UpdateLabels();
}
