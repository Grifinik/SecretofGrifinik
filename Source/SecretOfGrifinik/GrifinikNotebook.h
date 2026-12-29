// The notebook (TAB) with the mouse: the cursor comes up, the view stands still, and the page knows what the cursor is on.
// The page itself is drawn by BP_BreakoutHUD (DrawNotebook); the places on it are the same here and there.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GrifinikNotebook.generated.h"

class APawn;
class APlayerController;

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikNotebook : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** The cursor for the notebook, on or off. Off always gives the mouse back to looking around. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Notebook")
	static void SetNotebookMouse(APlayerController* Controller, bool bOn);

	/** What the cursor is on: Index = the thing in the list (-1 = none; the cursor is a hand over a thing), bLeave = the
	 *  corner where "leave it" stands for things you can leave behind, bOnPage = anywhere on the page. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Notebook")
	static void NotebookSpot(APlayerController* Controller, int32 SizeX, int32 SizeY, int32 Things, int32& Index, bool& bLeave, bool& bOnPage);

	/** Closes the player's notebook if it is open. True when it was. (Esc: the pause menu asks this first.) */
	static bool CloseNotebook(APawn* Player);
};
