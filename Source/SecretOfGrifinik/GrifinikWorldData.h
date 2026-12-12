// The game's fixed data: the places on the world map, the missions and their checkpoints.
//
// Only places the player has already been to are ever shown on the map, so adding a place here
// never shows anything new until a checkpoint at that place is reached.

#pragma once

#include "CoreMinimal.h"
#include "GrifinikWorldData.generated.h"

/** A place on the world map. */
USTRUCT(BlueprintType)
struct FMapLocation
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName Id;

	/** Shown on the map label and the location card, e.g. "The Facility". */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString Name;

	/** Where it is on the map: X north (+) / south (-), Y east (+) / west (-), both from -1 to 1. */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FVector2D MapPosition = FVector2D::ZeroVector;

	/** How far the fog clears around it once you have been there (same units as MapPosition). */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	float RevealRadius = 0.2f;
};

/** A point in a mission the game remembers (Continue starts there). */
USTRUCT(BlueprintType)
struct FGrifinikCheckpoint
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName Mission;

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName Id;

	/** Shown under Continue and on the location card, e.g. "Subject G's room". */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString Title;

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName Location;

	/** What the mission's Story Director does when you continue from here (its Debug Start codes: 0 = from the start). */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	int32 StartCode = 0;
};

/** A mission: its level and what the map says once it is done. */
USTRUCT(BlueprintType)
struct FGrifinikMission
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName Id;

	/** e.g. "The Breakout" */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString Title;

	/** The level to open, e.g. /Game/Breakout/Maps/L_Breakout */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString MapPath;

	/** Where the story leaves you when the mission is done. */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName EndLocation;

	/** The two lines on the location card after the mission ("You left in the helicopter...", "To be continued"). */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString EndLine;

	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString EndLine2;

	/** Shown under Continue once the mission is done. */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString EndTitle;

	/** Where the story goes next: after the mission the map draws the flight there and clears the fog (none = nowhere). */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName NextLocation;

	/** The mission that starts there (none = the story so far ends here: Continue shows "To be continued"). */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FName NextMission;

	/** Optional, for the mission the story so far ends with: a short teaser level at the next place. After the map's
	 *  flight there (and on Continue) the camera dives down and opens it; it ends with "To be continued" and comes
	 *  back to the map. Empty = no teaser (the card says "To be continued" right away). */
	UPROPERTY(BlueprintReadOnly, Category = "Grifinik")
	FString EndTeaserMap;
};

namespace GrifinikWorld
{
	/** The mission a New Game starts with. */
	SECRETOFGRIFINIK_API FName FirstMission();

	SECRETOFGRIFINIK_API const TArray<FMapLocation>& Locations();
	SECRETOFGRIFINIK_API const FMapLocation* FindLocation(FName Id);

	SECRETOFGRIFINIK_API const TArray<FGrifinikMission>& Missions();
	SECRETOFGRIFINIK_API const FGrifinikMission* FindMission(FName Id);

	SECRETOFGRIFINIK_API const TArray<FGrifinikCheckpoint>& Checkpoints();
	SECRETOFGRIFINIK_API const FGrifinikCheckpoint* FindCheckpoint(FName Mission, FName Id);
	/** The first checkpoint of a mission (where a New Game starts). */
	SECRETOFGRIFINIK_API const FGrifinikCheckpoint* FirstCheckpoint(FName Mission);

	/** The menu level. */
	SECRETOFGRIFINIK_API const TCHAR* MenuMapPath();
}
