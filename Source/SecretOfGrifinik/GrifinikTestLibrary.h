// Calls the automatic play tests (Scripts/test_menu.py, test_breakout.py) use to look inside the menu, the map
// and the pause menu, and to press keys the same way a player would. Not used by the game itself.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GrifinikTestLibrary.generated.h"

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikTestLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** "Intro", "Overview", "FlyIn", "Hold", "FadeOut", "FlyBack", "ReturnIntro" ("" when this is not the menu level) */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static FString GetMenuFlow(const UObject* WorldContextObject);

	/** "Continue", "NewGame", "Epilogue" or "None" */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static FString GetMenuPurpose(const UObject* WorldContextObject);

	/** The page of the menu that is up: "Main", "Settings", "Confirm" (the pause menu when it is open). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static FString GetMenuPage(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static TArray<FString> GetMenuEntries(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static int32 GetMenuSelected(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static FString GetMenuValue(const UObject* WorldContextObject, const FString& Label);

	/** Every text on the menu's screen right now. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static TArray<FString> GetMenuTexts(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static TArray<FString> GetMenuCard(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static float GetMenuFade(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool IsMenuPanelShown(const UObject* WorldContextObject);

	/** A key on the menu, as if pressed on the keyboard or gamepad (e.g. "Enter", "Escape", "S", "Gamepad_DPad_Down"). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool MenuPressKey(const UObject* WorldContextObject, FName KeyName);

	/** Moves the mouse onto a menu entry (by its label). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool MenuHover(const UObject* WorldContextObject, const FString& Label);

	/** Clicks a menu entry (by its label). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool MenuClick(const UObject* WorldContextObject, const FString& Label);

	/** A click on the empty screen (skips the location card). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static void MenuClickScreen(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static TArray<FName> GetMapMarkers(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static float GetFogDensity(const UObject* WorldContextObject, FVector2D MapPosition);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool IsRouteVisible(const UObject* WorldContextObject);

	/** 0..1: how much of the dotted line is drawn (-1 = none). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static float GetRouteProgress(const UObject* WorldContextObject);

	/** The flight the menu is showing after a finished mission ("" when it is not showing one). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static FString GetMenuReveal(const UObject* WorldContextObject);

	/** Where a place is: its map position, the ground under it in the world, and the map height there (0 = sea level). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool GetLocationInfo(const UObject* WorldContextObject, FName Location, FVector2D& MapPosition, FVector& Ground, float& Height);

	/** The map's height function (0 = sea level, about 1 = the highest peaks). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Test")
	static float GetMapHeight(float North, float East);

	/** Ids of every place in the game's table (only for the test that checks none of the others is shown). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Test")
	static TArray<FName> GetAllLocationIds();

	UFUNCTION(BlueprintPure, Category = "Grifinik|Test")
	static FString GetLocationName(FName Location);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool GetMenuCamera(const UObject* WorldContextObject, FVector& Location, FRotator& Rotation, float& FieldOfView);

	/** A key pressed and released in the game. It goes through the game window, like a real key: when the window
	 *  keeps the keyboard from the game, nothing happens. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static void SimulateGameKey(const UObject* WorldContextObject, FName KeyName);

	/** The same, but only pressed (bDown) or only released: to hold a key for a while. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static void HoldGameKey(const UObject* WorldContextObject, FName KeyName, bool bDown);

	/** Moves the mouse of the running game to a point of its window (pixels). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static void MoveGameMouse(const UObject* WorldContextObject, int32 X, int32 Y);

	/** Sets a variable of an object in the running game, also one that is private to its Blueprint. Value as in a config
	 *  file: "True", "3.5", "(X=1,Y=2,Z=3)". False when there is no such variable or the value does not fit. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test")
	static bool SetVariable(UObject* Object, FName Name, const FString& Value);

	/** True while the game window keeps the keyboard and the mouse from the game (a menu has them). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool IsGameInputIgnored(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool IsPauseMenuOpen(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static bool IsGamePaused(const UObject* WorldContextObject);

	/** Saves a screenshot of the game window including the menu (Saved/Screenshots/... when Filename is relative). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test")
	static void RequestUIScreenshot(const FString& Filename);

	/** Editor only: starts Play-In-Editor in its own window of this size (the menu test plays at 1920 x 1080). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test")
	static bool StartPlayInNewWindow(int32 Width, int32 Height);

	/** The size of the game window (the PIE window in the editor). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Test", meta = (WorldContext = "WorldContextObject"))
	static FIntPoint GetViewportSize(const UObject* WorldContextObject);
};
