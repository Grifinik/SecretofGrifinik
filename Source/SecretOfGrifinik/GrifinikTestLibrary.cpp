#include "GrifinikTestLibrary.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "GrifinikMenuGameMode.h"
#include "GrifinikMenuWidget.h"
#include "GrifinikPause.h"
#include "GrifinikWorldData.h"
#include "GrifinikWorldMap.h"
#include "InputKeyEventArgs.h"
#include "UnrealClient.h"
#include "Engine/GameViewportClient.h"

#if WITH_EDITOR
#include "Editor.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#endif

namespace
{
	UWorld* WorldOf(const UObject* Ctx)
	{
		return GEngine ? GEngine->GetWorldFromContextObject(Ctx, EGetWorldErrorMode::ReturnNull) : nullptr;
	}

	AGrifinikMenuPlayerController* MenuPC(const UObject* Ctx)
	{
		UWorld* W = WorldOf(Ctx);
		return W ? Cast<AGrifinikMenuPlayerController>(W->GetFirstPlayerController()) : nullptr;
	}

	UGrifinikPauseSubsystem* Pause(const UObject* Ctx)
	{
		UWorld* W = WorldOf(Ctx);
		return W ? W->GetSubsystem<UGrifinikPauseSubsystem>() : nullptr;
	}

	/** The menu widget that is up: the pause menu when it is open, otherwise the main menu. */
	UGrifinikMenuWidget* ActiveMenu(const UObject* Ctx)
	{
		if (UGrifinikPauseSubsystem* P = Pause(Ctx))
		{
			if (P->GetPauseMenu())
			{
				return P->GetPauseMenu();
			}
		}
		AGrifinikMenuPlayerController* PC = MenuPC(Ctx);
		return PC ? PC->GetMenu() : nullptr;
	}

	AGrifinikWorldMap* MapOf(const UObject* Ctx)
	{
		AGrifinikMenuPlayerController* PC = MenuPC(Ctx);
		return PC ? PC->GetMap() : nullptr;
	}
}

FString UGrifinikTestLibrary::GetMenuFlow(const UObject* WorldContextObject)
{
	AGrifinikMenuPlayerController* PC = MenuPC(WorldContextObject);
	return PC ? StaticEnum<EGrifinikMenuFlow>()->GetNameStringByValue((int64)PC->GetFlow()) : FString();
}

FString UGrifinikTestLibrary::GetMenuPurpose(const UObject* WorldContextObject)
{
	AGrifinikMenuPlayerController* PC = MenuPC(WorldContextObject);
	return PC ? StaticEnum<EGrifinikMenuPurpose>()->GetNameStringByValue((int64)PC->GetPurpose()) : FString();
}

FString UGrifinikTestLibrary::GetMenuPage(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetPage().ToString() : FString();
}

TArray<FString> UGrifinikTestLibrary::GetMenuEntries(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetEntryLabels() : TArray<FString>();
}

int32 UGrifinikTestLibrary::GetMenuSelected(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetSelectedIndex() : -1;
}

FString UGrifinikTestLibrary::GetMenuValue(const UObject* WorldContextObject, const FString& Label)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetEntryValue(Label) : FString();
}

TArray<FString> UGrifinikTestLibrary::GetMenuTexts(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetVisibleTexts() : TArray<FString>();
}

TArray<FString> UGrifinikTestLibrary::GetMenuCard(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetCardLines() : TArray<FString>();
}

float UGrifinikTestLibrary::GetMenuFade(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M ? M->GetFade() : -1.0f;
}

bool UGrifinikTestLibrary::IsMenuPanelShown(const UObject* WorldContextObject)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M && M->IsPanelShown();
}

bool UGrifinikTestLibrary::MenuPressKey(const UObject* WorldContextObject, FName KeyName)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M && M->HandleKey(FKey(KeyName));
}

bool UGrifinikTestLibrary::MenuHover(const UObject* WorldContextObject, const FString& Label)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M && M->HoverEntryByLabel(Label);
}

bool UGrifinikTestLibrary::MenuClick(const UObject* WorldContextObject, const FString& Label)
{
	UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject);
	return M && M->ClickEntryByLabel(Label);
}

void UGrifinikTestLibrary::MenuClickScreen(const UObject* WorldContextObject)
{
	if (UGrifinikMenuWidget* M = ActiveMenu(WorldContextObject))
	{
		if (!M->IsInteractive())
		{
			M->HandleKey(EKeys::Enter);
		}
	}
}

TArray<FName> UGrifinikTestLibrary::GetMapMarkers(const UObject* WorldContextObject)
{
	AGrifinikWorldMap* Map = MapOf(WorldContextObject);
	return Map ? Map->GetMarkerLocations() : TArray<FName>();
}

float UGrifinikTestLibrary::GetFogDensity(const UObject* WorldContextObject, FVector2D MapPosition)
{
	AGrifinikWorldMap* Map = MapOf(WorldContextObject);
	return Map ? Map->GetFogDensityAt(MapPosition) : -1.0f;
}

bool UGrifinikTestLibrary::IsRouteVisible(const UObject* WorldContextObject)
{
	AGrifinikWorldMap* Map = MapOf(WorldContextObject);
	return Map && Map->IsRouteVisible();
}

float UGrifinikTestLibrary::GetRouteProgress(const UObject* WorldContextObject)
{
	AGrifinikWorldMap* Map = MapOf(WorldContextObject);
	return Map ? Map->GetRouteProgress() : -1.0f;
}

FString UGrifinikTestLibrary::GetMenuReveal(const UObject* WorldContextObject)
{
	AGrifinikMenuPlayerController* PC = MenuPC(WorldContextObject);
	if (!PC || PC->GetRevealTo().IsNone())
	{
		return FString();
	}
	return PC->GetRevealFrom().ToString() + TEXT(">") + PC->GetRevealTo().ToString();
}

bool UGrifinikTestLibrary::GetLocationInfo(const UObject* WorldContextObject, FName Location, FVector2D& MapPosition, FVector& Ground, float& Height)
{
	const FMapLocation* L = GrifinikWorld::FindLocation(Location);
	if (!L)
	{
		return false;
	}
	MapPosition = L->MapPosition;
	Height = AGrifinikWorldMap::HeightAt(L->MapPosition.X, L->MapPosition.Y);
	AGrifinikWorldMap* Map = MapOf(WorldContextObject);
	Ground = Map ? Map->GroundAt(L->MapPosition) : FVector::ZeroVector;
	return true;
}

float UGrifinikTestLibrary::GetMapHeight(float North, float East)
{
	return AGrifinikWorldMap::HeightAt(North, East);
}

TArray<FName> UGrifinikTestLibrary::GetAllLocationIds()
{
	TArray<FName> Out;
	for (const FMapLocation& L : GrifinikWorld::Locations())
	{
		Out.Add(L.Id);
	}
	return Out;
}

FString UGrifinikTestLibrary::GetLocationName(FName Location)
{
	const FMapLocation* L = GrifinikWorld::FindLocation(Location);
	return L ? L->Name : FString();
}

bool UGrifinikTestLibrary::GetMenuCamera(const UObject* WorldContextObject, FVector& Location, FRotator& Rotation, float& FieldOfView)
{
	AGrifinikMenuPlayerController* PC = MenuPC(WorldContextObject);
	ACameraActor* Cam = PC ? PC->GetMapCamera() : nullptr;
	if (!Cam)
	{
		return false;
	}
	Location = Cam->GetActorLocation();
	Rotation = Cam->GetActorRotation();
	FieldOfView = Cam->GetCameraComponent()->FieldOfView;
	return true;
}

void UGrifinikTestLibrary::SimulateGameKey(const UObject* WorldContextObject, FName KeyName)
{
	HoldGameKey(WorldContextObject, KeyName, true);
	HoldGameKey(WorldContextObject, KeyName, false);
}

void UGrifinikTestLibrary::HoldGameKey(const UObject* WorldContextObject, FName KeyName, bool bDown)
{
	UWorld* W = WorldOf(WorldContextObject);
	UGameViewportClient* Client = W ? W->GetGameViewport() : nullptr;
	if (!Client || !Client->Viewport)
	{
		return;
	}
	const FInputDeviceId Device = IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
	Client->InputKey(FInputKeyEventArgs(Client->Viewport, Device, FKey(KeyName), bDown ? IE_Pressed : IE_Released,
		FPlatformTime::Cycles64()));
}

void UGrifinikTestLibrary::MoveGameMouse(const UObject* WorldContextObject, int32 X, int32 Y)
{
	UWorld* W = WorldOf(WorldContextObject);
	if (APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr)
	{
		PC->SetMouseLocation(X, Y);
	}
}

bool UGrifinikTestLibrary::SetVariable(UObject* Object, FName Name, const FString& Value)
{
	const FProperty* Variable = Object ? Object->GetClass()->FindPropertyByName(Name) : nullptr;
	return Variable && Variable->ImportText_InContainer(*Value, Object, Object, PPF_None) != nullptr;
}

bool UGrifinikTestLibrary::IsGameInputIgnored(const UObject* WorldContextObject)
{
	UWorld* W = WorldOf(WorldContextObject);
	UGameViewportClient* Client = W ? W->GetGameViewport() : nullptr;
	return Client && Client->IgnoreInput();
}

bool UGrifinikTestLibrary::IsPauseMenuOpen(const UObject* WorldContextObject)
{
	UGrifinikPauseSubsystem* P = Pause(WorldContextObject);
	return P && P->IsPauseMenuOpen();
}

bool UGrifinikTestLibrary::IsGamePaused(const UObject* WorldContextObject)
{
	UWorld* W = WorldOf(WorldContextObject);
	return W && W->IsPaused();
}

void UGrifinikTestLibrary::RequestUIScreenshot(const FString& Filename)
{
	FScreenshotRequest::RequestScreenshot(Filename, true, false, false, FIntRect(), true);
}

bool UGrifinikTestLibrary::StartPlayInNewWindow(int32 Width, int32 Height)
{
#if WITH_EDITOR
	if (!GEditor || GEditor->IsPlaySessionInProgress() || GEditor->IsPlaySessionRequestQueued())
	{
		return false;
	}
	// a copy of the editor's play settings, so the user's own settings are not changed
	ULevelEditorPlaySettings* Settings = DuplicateObject<ULevelEditorPlaySettings>(GetDefault<ULevelEditorPlaySettings>(), GetTransientPackage());
	Settings->NewWindowWidth = Width;
	Settings->NewWindowHeight = Height;
	Settings->CenterNewWindow = true;
	FRequestPlaySessionParams Params;
	Params.WorldType = EPlaySessionWorldType::PlayInEditor;
	Params.SessionDestination = EPlaySessionDestinationType::InProcess;
	Params.EditorPlaySettings = Settings;   // no destination viewport: PIE opens its own window
	GEditor->RequestPlaySession(Params);
	return true;
#else
	return false;
#endif
}

FIntPoint UGrifinikTestLibrary::GetViewportSize(const UObject* WorldContextObject)
{
	UWorld* W = WorldOf(WorldContextObject);
	FVector2D Size(0, 0);
	if (W && W->GetGameViewport())
	{
		W->GetGameViewport()->GetViewportSize(Size);
	}
	return FIntPoint(FMath::RoundToInt(Size.X), FMath::RoundToInt(Size.Y));
}
