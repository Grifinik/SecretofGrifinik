// Player settings. Graphics, window mode, resolution and VSync go through Unreal's own UGameUserSettings
// (Saved/Config/.../GameUserSettings.ini). Mouse sensitivity, invert Y, motion blur and the master volume are in the save
// file "Settings" (Saved/SaveGames/Settings.sav) and applied when the game starts.
//
// Mouse sensitivity and invert Y work through UGrifinikLookModifier, an input modifier that build_menu.py adds
// to the look input actions (IA_Look, IA_MouseLook), so the player Blueprint does not need to know about them.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "GenericPlatform/GenericWindow.h"
#include "InputModifiers.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GrifinikSettings.generated.h"

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikSettingsSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	float MouseSensitivity = 1.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	bool bInvertMouseY = false;

	/** 0..1 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	float MasterVolume = 1.0f;

	/** Off: the picture stays sharp when you turn quickly. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	bool bMotionBlur = true;
};

/** Scales the look input by the mouse sensitivity and flips Y when "Invert mouse Y" is on. */
UCLASS(meta = (DisplayName = "Grifinik Look Settings"))
class SECRETOFGRIFINIK_API UGrifinikLookModifier : public UInputModifier
{
	GENERATED_BODY()

public:
	/** Set by UGrifinikSettingsSubsystem; read every frame while you look around. */
	static float Sensitivity;
	static bool bInvertY;

protected:
	virtual FInputActionValue ModifyRaw_Implementation(const UEnhancedPlayerInput* PlayerInput, FInputActionValue CurrentValue, float DeltaTime) override;
};

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikSettingsSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static const FString SlotName;
	static UGrifinikSettingsSubsystem* Get(const UObject* WorldContextObject);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	void LoadSettings();
	void SaveSettings();

	// Graphics quality: 0 Low, 1 Medium, 2 High, 3 Epic
	int32 GetGraphicsQuality() const;
	void SetGraphicsQuality(int32 Level);

	EWindowMode::Type GetWindowMode() const;
	void SetWindowMode(EWindowMode::Type Mode);

	FIntPoint GetResolution() const;
	void SetResolution(FIntPoint Resolution);
	/** The resolutions offered in the settings (only ones that fit on this screen). */
	TArray<FIntPoint> GetResolutionChoices() const;

	bool GetVSync() const;
	void SetVSync(bool bEnabled);

	float GetMouseSensitivity() const { return Settings ? Settings->MouseSensitivity : 1.0f; }
	void SetMouseSensitivity(float Value);

	bool GetInvertMouseY() const { return Settings && Settings->bInvertMouseY; }
	void SetInvertMouseY(bool bInvert);

	float GetMasterVolume() const { return Settings ? Settings->MasterVolume : 1.0f; }
	void SetMasterVolume(float Value);

	bool GetMotionBlur() const { return !Settings || Settings->bMotionBlur; }
	void SetMotionBlur(bool bEnabled);

	/** Puts the look and volume settings into effect (the volume on this world's audio device). */
	void ApplyRuntimeSettings(UWorld* World);

	/** Window mode and resolution changes are applied a moment after the last change (so flicking through them
	    doesn't switch the screen mode every time). Call every frame from the menu. */
	void TickPendingDisplayApply(float DeltaSeconds);
	/** Applies a pending window mode / resolution change right now. */
	void FlushDisplaySettings();

	/** The volume last put into effect (for the play test). */
	float GetAppliedVolume() const { return AppliedVolume; }

private:
	UPROPERTY()
	TObjectPtr<UGrifinikSettingsSave> Settings;

	float PendingDisplayApply = -1.0f;
	float AppliedVolume = -1.0f;
};

/** Settings calls for Blueprints and the play test. */
UCLASS()
class SECRETOFGRIFINIK_API UGrifinikSettingsLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Settings", meta = (WorldContext = "WorldContextObject"))
	static void GetGrifinikSettings(const UObject* WorldContextObject, int32& GraphicsQuality, int32& WindowMode, FIntPoint& Resolution,
		bool& bVSync, float& MouseSensitivity, bool& bInvertMouseY, float& MasterVolume);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Settings", meta = (WorldContext = "WorldContextObject"))
	static void SetGrifinikSettings(const UObject* WorldContextObject, int32 GraphicsQuality, bool bVSync, float MouseSensitivity,
		bool bInvertMouseY, float MasterVolume);

	/** What the look modifier and the audio device are using right now. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Settings", meta = (WorldContext = "WorldContextObject"))
	static void GetAppliedSettings(const UObject* WorldContextObject, float& LookSensitivity, bool& bLookInvertY, float& Volume,
		int32& ScalabilityLevel);

	/** Reads Settings.sav from disk again and applies it. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Settings", meta = (WorldContext = "WorldContextObject"))
	static void ReloadSettings(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Settings", meta = (WorldContext = "WorldContextObject"))
	static void SetMotionBlur(const UObject* WorldContextObject, bool bEnabled);

	/** The setting; bApplied = what the engine is drawing with right now. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Settings", meta = (WorldContext = "WorldContextObject"))
	static void GetMotionBlur(const UObject* WorldContextObject, bool& bEnabled, bool& bApplied);
};
