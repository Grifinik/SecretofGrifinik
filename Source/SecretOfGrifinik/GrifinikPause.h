// Runs in every game world:
//  - applies the player's settings when a level starts (volume, mouse),
//  - fades a mission in from black when it was opened from the map,
//  - the pause menu in a mission: P (and Esc outside the editor, Start on a gamepad) pauses the game and shows
//    Resume / Settings / Back to the map / Quit. It keeps working while the game is paused, and the player
//    Blueprint does not need to know about it.
//  - gives the keyboard and the mouse back to the game when a mission was opened from the map.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GrifinikPause.generated.h"

class UGrifinikMenuWidget;

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikPauseSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableWhenPaused() const override { return true; }

	/** True in the main menu level (it has its own menu; no pause menu there). */
	bool IsMenuWorld() const;
	bool IsPauseMenuOpen() const { return PauseMenu != nullptr; }
	UGrifinikMenuWidget* GetPauseMenu() const { return PauseMenu; }

	void OpenPauseMenu();
	void ClosePauseMenu();

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void OnPauseAction(FName Action);

	UPROPERTY()
	TObjectPtr<UGrifinikMenuWidget> PauseMenu;

	bool bFadePending = false;
	bool bInputChecked = false;
	bool bCursorBefore = false;
	float LeaveTimer = -1.0f;
	FName LeaveAction;
};
