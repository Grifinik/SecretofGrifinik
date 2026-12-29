#include "GrifinikSettings.h"

#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "Kismet/GameplayStatics.h"
#include "Scalability.h"

float UGrifinikLookModifier::Sensitivity = 1.0f;
bool UGrifinikLookModifier::bInvertY = false;

FInputActionValue UGrifinikLookModifier::ModifyRaw_Implementation(const UEnhancedPlayerInput* PlayerInput, FInputActionValue CurrentValue, float DeltaTime)
{
	FVector V = CurrentValue.Get<FVector>();
	V.X *= Sensitivity;
	V.Y *= Sensitivity * (bInvertY ? -1.0f : 1.0f);
	return FInputActionValue(CurrentValue.GetValueType(), V);
}

// ---------------------------------------------------------------------------------------------------------------

const FString UGrifinikSettingsSubsystem::SlotName = TEXT("Settings");

static UGameUserSettings* GUS()
{
	return GEngine ? GEngine->GetGameUserSettings() : nullptr;
}

UGrifinikSettingsSubsystem* UGrifinikSettingsSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UGrifinikSettingsSubsystem>() : nullptr;
}

void UGrifinikSettingsSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	LoadSettings();
}

// The engine's own override for the strength of the motion blur of every camera (-1 = as each picture wants it, 0 = none).
// The graphics quality never touches it, so the setting stays when you change the quality.
static IConsoleVariable* MotionBlurOverride()
{
	return IConsoleManager::Get().FindConsoleVariable(TEXT("r.MotionBlur.Amount"));
}

static void ApplyMotionBlur(bool bEnabled)
{
	if (IConsoleVariable* Amount = MotionBlurOverride())
	{
		Amount->Set(bEnabled ? -1.0f : 0.0f, ECVF_SetByGameSetting);
	}
}

void UGrifinikSettingsSubsystem::Deinitialize()
{
	ApplyMotionBlur(true);   // (in the editor the setting must not outlive the game)
	Super::Deinitialize();
}

void UGrifinikSettingsSubsystem::LoadSettings()
{
	Settings = nullptr;
	if (UGameplayStatics::DoesSaveGameExist(SlotName, 0))
	{
		Settings = Cast<UGrifinikSettingsSave>(UGameplayStatics::LoadGameFromSlot(SlotName, 0));
	}
	if (!Settings)
	{
		Settings = Cast<UGrifinikSettingsSave>(UGameplayStatics::CreateSaveGameObject(UGrifinikSettingsSave::StaticClass()));
	}
	Settings->MouseSensitivity = FMath::Clamp(Settings->MouseSensitivity, 0.1f, 5.0f);
	Settings->MasterVolume = FMath::Clamp(Settings->MasterVolume, 0.0f, 1.0f);
	UGrifinikLookModifier::Sensitivity = Settings->MouseSensitivity;
	UGrifinikLookModifier::bInvertY = Settings->bInvertMouseY;
	ApplyMotionBlur(Settings->bMotionBlur);
}

void UGrifinikSettingsSubsystem::SaveSettings()
{
	if (Settings)
	{
		UGameplayStatics::SaveGameToSlot(Settings, SlotName, 0);
	}
}

int32 UGrifinikSettingsSubsystem::GetGraphicsQuality() const
{
	const UGameUserSettings* S = GUS();
	if (!S)
	{
		return 3;
	}
	int32 Level = S->GetOverallScalabilityLevel();
	if (Level < 0)   // "custom": the groups differ, show the view distance quality
	{
		Level = S->GetViewDistanceQuality();
	}
	return FMath::Clamp(Level, 0, 3);
}

void UGrifinikSettingsSubsystem::SetGraphicsQuality(int32 Level)
{
	if (UGameUserSettings* S = GUS())
	{
		S->SetOverallScalabilityLevel(FMath::Clamp(Level, 0, 3));
		S->ApplyNonResolutionSettings();
		S->SaveSettings();
	}
}

EWindowMode::Type UGrifinikSettingsSubsystem::GetWindowMode() const
{
	const UGameUserSettings* S = GUS();
	return S ? S->GetFullscreenMode() : EWindowMode::Windowed;
}

void UGrifinikSettingsSubsystem::SetWindowMode(EWindowMode::Type Mode)
{
	if (UGameUserSettings* S = GUS())
	{
		S->SetFullscreenMode(Mode);
		S->SaveSettings();
		PendingDisplayApply = 0.8f;
	}
}

FIntPoint UGrifinikSettingsSubsystem::GetResolution() const
{
	const UGameUserSettings* S = GUS();
	return S ? S->GetScreenResolution() : FIntPoint(1920, 1080);
}

void UGrifinikSettingsSubsystem::SetResolution(FIntPoint Resolution)
{
	if (UGameUserSettings* S = GUS())
	{
		S->SetScreenResolution(Resolution);
		S->SaveSettings();
		PendingDisplayApply = 0.8f;
	}
}

TArray<FIntPoint> UGrifinikSettingsSubsystem::GetResolutionChoices() const
{
	const UGameUserSettings* S = GUS();
	const FIntPoint Desktop = S ? S->GetDesktopResolution() : FIntPoint(1920, 1080);
	TArray<FIntPoint> Out;
	for (const FIntPoint& R : {FIntPoint(1280, 720), FIntPoint(1366, 768), FIntPoint(1600, 900), FIntPoint(1920, 1080),
		FIntPoint(2560, 1440), FIntPoint(3840, 2160)})
	{
		if (Desktop.X <= 0 || (R.X <= Desktop.X && R.Y <= Desktop.Y))
		{
			Out.Add(R);
		}
	}
	if (Desktop.X > 0)
	{
		Out.AddUnique(Desktop);
	}
	Out.AddUnique(GetResolution());
	Out.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X * A.Y < B.X * B.Y; });
	return Out;
}

bool UGrifinikSettingsSubsystem::GetVSync() const
{
	const UGameUserSettings* S = GUS();
	return S && S->IsVSyncEnabled();
}

void UGrifinikSettingsSubsystem::SetVSync(bool bEnabled)
{
	if (UGameUserSettings* S = GUS())
	{
		S->SetVSyncEnabled(bEnabled);
		S->ApplyNonResolutionSettings();
		S->SaveSettings();
	}
}

void UGrifinikSettingsSubsystem::SetMouseSensitivity(float Value)
{
	if (Settings)
	{
		Settings->MouseSensitivity = FMath::Clamp(Value, 0.1f, 5.0f);
		UGrifinikLookModifier::Sensitivity = Settings->MouseSensitivity;
		SaveSettings();
	}
}

void UGrifinikSettingsSubsystem::SetInvertMouseY(bool bInvert)
{
	if (Settings)
	{
		Settings->bInvertMouseY = bInvert;
		UGrifinikLookModifier::bInvertY = bInvert;
		SaveSettings();
	}
}

void UGrifinikSettingsSubsystem::SetMotionBlur(bool bEnabled)
{
	if (Settings)
	{
		Settings->bMotionBlur = bEnabled;
		ApplyMotionBlur(bEnabled);
		SaveSettings();
	}
}

void UGrifinikSettingsSubsystem::SetMasterVolume(float Value)
{
	if (Settings)
	{
		Settings->MasterVolume = FMath::Clamp(Value, 0.0f, 1.0f);
		SaveSettings();
		ApplyRuntimeSettings(GetWorld());
	}
}

void UGrifinikSettingsSubsystem::ApplyRuntimeSettings(UWorld* World)
{
	if (!Settings)
	{
		return;
	}
	UGrifinikLookModifier::Sensitivity = Settings->MouseSensitivity;
	UGrifinikLookModifier::bInvertY = Settings->bInvertMouseY;
	ApplyMotionBlur(Settings->bMotionBlur);
	FAudioDevice* Device = World ? World->GetAudioDeviceRaw() : nullptr;
	if (!Device && GEngine)
	{
		Device = GEngine->GetMainAudioDeviceRaw();
	}
	if (Device)
	{
		Device->SetTransientPrimaryVolume(Settings->MasterVolume);
	}
	AppliedVolume = Settings->MasterVolume;
}

void UGrifinikSettingsSubsystem::TickPendingDisplayApply(float DeltaSeconds)
{
	if (PendingDisplayApply < 0.0f)
	{
		return;
	}
	PendingDisplayApply -= DeltaSeconds;
	if (PendingDisplayApply <= 0.0f)
	{
		FlushDisplaySettings();
	}
}

void UGrifinikSettingsSubsystem::FlushDisplaySettings()
{
	if (PendingDisplayApply < 0.0f)
	{
		return;
	}
	PendingDisplayApply = -1.0f;
	UGameUserSettings* S = GUS();
	if (!S)
	{
		return;
	}
	// In the editor the Play window belongs to the editor: the choice is saved and used by the real game.
	if (!GIsEditor)
	{
		S->ApplyResolutionSettings(false);
	}
	S->SaveSettings();
}

// ---------------------------------------------------------------------------------------------------------------

void UGrifinikSettingsLibrary::GetGrifinikSettings(const UObject* WorldContextObject, int32& GraphicsQuality, int32& WindowMode,
	FIntPoint& Resolution, bool& bVSync, float& MouseSensitivity, bool& bInvertMouseY, float& MasterVolume)
{
	const UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(WorldContextObject);
	GraphicsQuality = S ? S->GetGraphicsQuality() : -1;
	WindowMode = S ? (int32)S->GetWindowMode() : -1;
	Resolution = S ? S->GetResolution() : FIntPoint::ZeroValue;
	bVSync = S && S->GetVSync();
	MouseSensitivity = S ? S->GetMouseSensitivity() : 0.0f;
	bInvertMouseY = S && S->GetInvertMouseY();
	MasterVolume = S ? S->GetMasterVolume() : 0.0f;
}

void UGrifinikSettingsLibrary::SetGrifinikSettings(const UObject* WorldContextObject, int32 GraphicsQuality, bool bVSync,
	float MouseSensitivity, bool bInvertMouseY, float MasterVolume)
{
	if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(WorldContextObject))
	{
		S->SetGraphicsQuality(GraphicsQuality);
		S->SetVSync(bVSync);
		S->SetMouseSensitivity(MouseSensitivity);
		S->SetInvertMouseY(bInvertMouseY);
		S->SetMasterVolume(MasterVolume);
	}
}

void UGrifinikSettingsLibrary::GetAppliedSettings(const UObject* WorldContextObject, float& LookSensitivity, bool& bLookInvertY,
	float& Volume, int32& ScalabilityLevel)
{
	LookSensitivity = UGrifinikLookModifier::Sensitivity;
	bLookInvertY = UGrifinikLookModifier::bInvertY;
	const UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(WorldContextObject);
	Volume = S ? S->GetAppliedVolume() : -1.0f;
	// what the engine is rendering with right now (the view distance group follows the overall level)
	ScalabilityLevel = Scalability::GetQualityLevels().ViewDistanceQuality;
}

void UGrifinikSettingsLibrary::SetMotionBlur(const UObject* WorldContextObject, bool bEnabled)
{
	if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(WorldContextObject))
	{
		S->SetMotionBlur(bEnabled);
	}
}

void UGrifinikSettingsLibrary::GetMotionBlur(const UObject* WorldContextObject, bool& bEnabled, bool& bApplied)
{
	const UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(WorldContextObject);
	bEnabled = !S || S->GetMotionBlur();
	const IConsoleVariable* Amount = MotionBlurOverride();
	bApplied = !Amount || Amount->GetFloat() < 0.0f;
}

void UGrifinikSettingsLibrary::ReloadSettings(const UObject* WorldContextObject)
{
	if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(WorldContextObject))
	{
		S->LoadSettings();
		S->ApplyRuntimeSettings(GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr);
	}
}
