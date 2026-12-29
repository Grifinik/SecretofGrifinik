#include "GrifinikPause.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GrifinikMenuGameMode.h"
#include "GrifinikMenuWidget.h"
#include "GrifinikNotebook.h"
#include "GrifinikProgress.h"
#include "GrifinikSettings.h"
#include "GrifinikWorldData.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"

bool UGrifinikPauseSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UGrifinikPauseSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGrifinikPauseSubsystem, STATGROUP_Tickables);
}

bool UGrifinikPauseSubsystem::IsMenuWorld() const
{
	const UWorld* World = GetWorld();
	return World && Cast<AGrifinikMenuGameMode>(World->GetAuthGameMode()) != nullptr;
}

void UGrifinikPauseSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(&InWorld))
	{
		S->ApplyRuntimeSettings(&InWorld);
	}
	if (!IsMenuWorld())
	{
		if (UGrifinikProgressSubsystem* P = UGrifinikProgressSubsystem::Get(&InWorld))
		{
			bFadePending = P->ConsumeFadeIn();
		}
	}
}

void UGrifinikPauseSubsystem::Deinitialize()
{
	if (PauseMenu)
	{
		PauseMenu->RemoveFromParent();
		PauseMenu = nullptr;
	}
	Super::Deinitialize();
}

void UGrifinikPauseSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	if (!World || !World->HasBegunPlay())
	{
		return;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	if (bFadePending && PC && PC->PlayerCameraManager)
	{
		// opened from the map: the mission comes up out of black
		bFadePending = false;
		PC->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, 1.4f, FLinearColor::Black, false, false);
	}
	if (IsMenuWorld() || !PC || !PC->IsLocalController())
	{
		return;
	}
	if (!bInputChecked)
	{
		// The main menu gives the keyboard and the mouse to its own buttons only (FInputModeUIOnly), and the game window
		// keeps it that way when the next level opens: without this you could not move in a mission opened from the map.
		bInputChecked = true;
		UGameViewportClient* Viewport = World->GetGameViewport();
		if (Viewport && Viewport->IgnoreInput())
		{
			PC->SetInputMode(FInputModeGameOnly());
		}
	}

	if (LeaveTimer >= 0.0f)
	{
		LeaveTimer -= FApp::GetDeltaTime();
		if (LeaveTimer < 0.0f)
		{
			if (LeaveAction == TEXT("BackToMap"))
			{
				if (UGrifinikProgressSubsystem* P = UGrifinikProgressSubsystem::Get(World))
				{
					P->SetReturnToMap(true);
				}
				UGameplayStatics::SetGamePaused(World, false);
				UGameplayStatics::OpenLevel(World, FName(GrifinikWorld::MenuMapPath()));
			}
		}
		return;
	}

	if (!PauseMenu)
	{
		const bool bPause = PC->WasInputKeyJustPressed(EKeys::P) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right) ||
			(!GIsEditor && PC->WasInputKeyJustPressed(EKeys::Escape));
		if (bPause)
		{
			// Esc with the notebook open only closes the notebook (P closes it and pauses)
			const bool bClosed = UGrifinikNotebook::CloseNotebook(PC->GetPawn());
			if (!bClosed || !PC->WasInputKeyJustPressed(EKeys::Escape))
			{
				OpenPauseMenu();
			}
		}
	}
	else if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(World))
	{
		S->TickPendingDisplayApply(FApp::GetDeltaTime());
	}
}

void UGrifinikPauseSubsystem::OpenPauseMenu()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC || PauseMenu || IsMenuWorld())
	{
		return;
	}
	PauseMenu = CreateWidget<UGrifinikMenuWidget>(PC, UGrifinikMenuWidget::StaticClass());
	PauseMenu->Build(EGrifinikMenuMode::Pause);
	TWeakObjectPtr<UGrifinikPauseSubsystem> WeakThis(this);
	PauseMenu->OnAction = [WeakThis](FName Action)
	{
		if (WeakThis.IsValid())
		{
			WeakThis->OnPauseAction(Action);
		}
	};
	PauseMenu->AddToViewport(50);
	PauseMenu->SetPanelShown(true);
	PauseMenu->SetInteractive(true);

	UGameplayStatics::SetGamePaused(World, true);
	bCursorBefore = PC->bShowMouseCursor;
	PC->bShowMouseCursor = true;
	PC->FlushPressedKeys();
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(PauseMenu->TakeWidget());
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
}

void UGrifinikPauseSubsystem::ClosePauseMenu()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (PauseMenu)
	{
		PauseMenu->RemoveFromParent();
		PauseMenu = nullptr;
	}
	if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(World))
	{
		S->FlushDisplaySettings();
	}
	if (World)
	{
		UGameplayStatics::SetGamePaused(World, false);
	}
	if (PC)
	{
		PC->bShowMouseCursor = bCursorBefore;
		PC->SetInputMode(FInputModeGameOnly());
		PC->FlushPressedKeys();
	}
}

void UGrifinikPauseSubsystem::OnPauseAction(FName Action)
{
	if (Action == TEXT("Resume"))
	{
		ClosePauseMenu();
	}
	else if (Action == TEXT("ConfirmBackToMap"))
	{
		if (PauseMenu)
		{
			PauseMenu->SetInteractive(false);
			PauseMenu->SetPanelShown(false);
			PauseMenu->FadeTo(1.0f, 0.6f);
		}
		LeaveAction = TEXT("BackToMap");
		LeaveTimer = 0.65f;
	}
	else if (Action == TEXT("ConfirmQuit") || Action == TEXT("Quit"))
	{
		UWorld* World = GetWorld();
		UKismetSystemLibrary::QuitGame(World, World ? World->GetFirstPlayerController() : nullptr, EQuitPreference::Quit, false);
	}
}
