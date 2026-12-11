// Where the player is in the story: the save file "Progress" (Saved/SaveGames/Progress.sav), the game-instance
// subsystem that owns it, and the static Blueprint calls the missions use (Reach Checkpoint, Mark Mission Complete,
// Get Requested Start).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GrifinikProgress.generated.h"

/** The progress save file. */
UCLASS()
class SECRETOFGRIFINIK_API UGrifinikProgressSave : public USaveGame
{
	GENERATED_BODY()

public:
	/** True once a game was started (the menu shows Continue). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	bool bHasGame = false;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	FName MissionId;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	FName CheckpointId;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	FString CheckpointTitle;

	/** The place on the map where you ended. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	FName LocationId;

	/** Every place you have been to (the fog is cleared there and it has a marker). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	TArray<FName> VisitedLocations;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	bool bMissionComplete = false;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grifinik")
	FDateTime SavedAt;
};

/** Owns the progress save and remembers, between levels, how the next level should start. */
UCLASS()
class SECRETOFGRIFINIK_API UGrifinikProgressSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static const FString SlotName;

	static UGrifinikProgressSubsystem* Get(const UObject* WorldContextObject);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	/** Reads Progress.sav again (or starts empty when there is none). */
	void LoadProgress();
	void SaveProgress();

	const UGrifinikProgressSave* GetProgress() const { return Progress; }
	bool HasGame() const { return Progress && Progress->bHasGame; }
	bool HasVisited(FName Location) const { return Progress && Progress->VisitedLocations.Contains(Location); }

	void ReachCheckpoint(FName Mission, FName Checkpoint);
	void MarkMissionComplete(FName Mission);

	/** New Game: forgets everything (deletes Progress.sav). */
	void ResetProgress();

	/** Continue / New Game: the start code the mission's Story Director picks up in Begin Play. */
	void RequestStart(int32 StartCode);
	/** Returns the pending start code and clears it; 0 when nothing is pending. */
	int32 ConsumeRequestedStart();
	bool HasRequestedStart() const { return bHasRequestedStart; }

	/** "Back to the map": the menu then starts at the last place and pulls back to the overview. */
	void SetReturnToMap(bool bReturn) { bReturnToMap = bReturn; }
	bool ConsumeReturnToMap();

	/** The next level fades in from black (set right before a level is opened from a menu). */
	void SetFadeInOnNextLevel(bool bFade) { bFadeInOnNextLevel = bFade; }
	bool ConsumeFadeIn();

private:
	UPROPERTY()
	TObjectPtr<UGrifinikProgressSave> Progress;

	bool bHasRequestedStart = false;
	int32 RequestedStart = 0;
	bool bReturnToMap = false;
	bool bFadeInOnNextLevel = false;
};

/** Blueprint calls for the missions (and the play tests). */
UCLASS()
class SECRETOFGRIFINIK_API UGrifinikProgressLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** The game remembers this checkpoint: Continue in the menu starts here. Mission e.g. "breakout", Checkpoint e.g. "girls_room". */
	UFUNCTION(BlueprintCallable, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static void ReachCheckpoint(const UObject* WorldContextObject, FName Mission, FName Checkpoint);

	/** The mission is done: the map shows where it left you. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static void MarkMissionComplete(const UObject* WorldContextObject, FName Mission);

	/** The Story Director's start code for a pending Continue (and clears it). 0 when the level was opened directly. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static int32 GetRequestedStart(const UObject* WorldContextObject);

	UFUNCTION(BlueprintPure, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static bool HasSavedGame(const UObject* WorldContextObject);

	/** What the progress save says right now. Returns false when there is no game. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static bool GetProgressSummary(const UObject* WorldContextObject, FName& Mission, FName& Checkpoint, FString& CheckpointTitle,
		FName& Location, TArray<FName>& Visited, bool& bMissionComplete);

	/** Forgets all progress (like New Game). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static void ResetProgress(const UObject* WorldContextObject);

	/** Reads the save file from disk again (the play test uses it after changing the file). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik", meta = (WorldContext = "WorldContextObject"))
	static void ReloadProgress(const UObject* WorldContextObject);
};
