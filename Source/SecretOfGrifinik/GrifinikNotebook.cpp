#include "GrifinikNotebook.h"

#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

void UGrifinikNotebook::SetNotebookMouse(APlayerController* Controller, bool bOn)
{
	if (!Controller || Controller->bShowMouseCursor == bOn)
	{
		return;
	}
	Controller->SetShowMouseCursor(bOn);
	Controller->SetIgnoreLookInput(bOn);
	Controller->CurrentMouseCursor = EMouseCursor::Default;
	if (bOn)
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
		Controller->SetInputMode(Mode);
		int32 X = 0, Y = 0;
		Controller->GetViewportSize(X, Y);
		Controller->SetMouseLocation(X / 2, Y / 2);
	}
	else
	{
		Controller->SetInputMode(FInputModeGameOnly());
	}
}

void UGrifinikNotebook::NotebookSpot(APlayerController* Controller, int32 SizeX, int32 SizeY, int32 Things, int32& Index, bool& bLeave, bool& bOnPage)
{
	Index = -1;
	bLeave = bOnPage = false;
	float X = 0.0f, Y = 0.0f;
	if (!Controller || !Controller->GetMousePosition(X, Y))
	{
		return;
	}
	X -= SizeX / 2 - 470;
	Y -= SizeY / 2 - 330;
	bOnPage = X >= 0.0f && X <= 940.0f && Y >= 0.0f && Y <= 660.0f;
	for (int32 n = 0; n < Things; ++n)
	{
		const int32 Column = n >= 6 ? 1 : 0;
		const float Left = X - (80 + Column * 440), Top = Y - (64 + (n - Column * 6) * 92);
		if (Left >= -6.0f && Left < 416.0f && Top >= -4.0f && Top < 86.0f)
		{
			Index = n;
			bLeave = Left >= 322.0f && Top < 26.0f;
		}
	}
	Controller->CurrentMouseCursor = Index >= 0 ? EMouseCursor::Hand : EMouseCursor::Default;
}

bool UGrifinikNotebook::CloseNotebook(APawn* Player)
{
	const FBoolProperty* Open = Player ? FindFProperty<FBoolProperty>(Player->GetClass(), TEXT("bNotebookOpen")) : nullptr;
	UFunction* Toggle = Player ? Player->FindFunction(TEXT("ToggleNotebook")) : nullptr;
	if (!Open || !Toggle || !Open->GetPropertyValue_InContainer(Player))
	{
		return false;
	}
	Player->ProcessEvent(Toggle, nullptr);
	return true;
}
