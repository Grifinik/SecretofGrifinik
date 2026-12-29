// The menu panel on the left side of the screen, built in C++ (no Widget Blueprint): the title, the menu entries,
// the settings, the confirm questions, the location card, the map labels and the fade to black.
// The same widget is the main menu (on the map) and the pause menu (in a mission).
//
// Mouse, keyboard (W/S or arrows, A/D or left/right for values, Enter/Space, Esc/Backspace) and gamepad
// (D-pad or left stick, A, B, Start).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GrifinikMenuWidget.generated.h"

class UBorder;
class UCanvasPanel;
class UImage;
class UTextBlock;
class UVerticalBox;
class UGrifinikMenuWidget;
class UTexture2D;

UENUM()
enum class EGrifinikMenuMode : uint8
{
	MainMenu,
	Pause,
};

UENUM()
enum class EGrifinikEntryKind : uint8
{
	Button,
	Choice,     // < value >
	Slider,     // a bar
};

/** One line of the menu. */
UCLASS()
class SECRETOFGRIFINIK_API UGrifinikMenuEntry : public UUserWidget
{
	GENERATED_BODY()

public:
	void Build(UGrifinikMenuWidget* InOwner, int32 InIndex, FName InId, EGrifinikEntryKind InKind, const FString& InLabel, const FString& InSub);
	void SetValueText(const FString& Value);
	void SetSliderValue(float Fraction, const FString& Value);
	void SetSelected(bool bSelected) { bIsSelected = bSelected; }
	void TickVisual(float DeltaSeconds);

	FName GetId() const { return Id; }
	FString GetLabel() const { return Label; }
	FString GetSub() const { return Sub; }
	FString GetValue() const { return Value; }
	EGrifinikEntryKind GetKind() const { return Kind; }

protected:
	virtual void NativeOnMouseEnter(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void ClickAt(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent, bool bDrag);

	TWeakObjectPtr<UGrifinikMenuWidget> Owner;
	int32 Index = 0;
	FName Id;
	EGrifinikEntryKind Kind = EGrifinikEntryKind::Button;
	FString Label;
	FString Sub;
	FString Value;
	bool bIsSelected = false;
	float Hover = 0.0f;

	UPROPERTY()
	TObjectPtr<UBorder> Back;

	UPROPERTY()
	TObjectPtr<UImage> Bar;

	UPROPERTY()
	TObjectPtr<UTextBlock> LabelText;

	UPROPERTY()
	TObjectPtr<UTextBlock> SubText;

	UPROPERTY()
	TObjectPtr<UTextBlock> ValueText;

	UPROPERTY()
	TObjectPtr<UImage> SliderFill;

	UPROPERTY()
	TObjectPtr<UImage> SliderTrack;

	float SliderFraction = 0.0f;
	static constexpr float ValueWidth = 230.0f;
};

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** Called with an action name: Continue, NewGame, ConfirmNewGame, MainMenu, Settings, Quit, Resume, BackToMap, Skip, Back. */
	TFunction<void(FName)> OnAction;

	void Build(EGrifinikMenuMode InMode);

	// --- pages ---
	void ShowMainPage();
	/** After a mission the map waits: two small choices under the location card, Continue and Main menu. */
	void ShowMapPage();
	void ShowSettingsPage();
	/** A question with two answers: the first does ConfirmAction, the second goes back. */
	void ShowConfirmPage(const FString& Question, const FString& ConfirmLabel, FName ConfirmAction);
	FName GetPage() const { return Page; }

	/** Continue: shown only when there is a saved game; Sub is the small second line ("The Facility · Subject G's room"). */
	void SetContinueInfo(bool bHasSave, const FString& Sub);

	// --- what the flow controls ---
	/** Slides the panel in (true) or out (false). */
	void SetPanelShown(bool bShown, bool bInstant = false);
	bool IsPanelShown() const { return bPanelShown; }
	/** The interactive menu (false while the camera flies). */
	void SetInteractive(bool bInteractive) { bIsInteractive = bInteractive; }
	bool IsInteractive() const { return bIsInteractive; }

	void ShowCard(const FString& Title, const FString& Line1, const FString& Line2);
	void HideCard(float Seconds = 0.6f);
	TArray<FString> GetCardLines() const;
	bool IsCardShown() const { return CardTarget > 0.5f; }

	/** The hint at the bottom while the location card is up (skip / back). */
	/** The hint under the card; Text empty = "ENTER continue / ESC back to the menu". */
	void SetSkipHint(bool bShown, const FString& Text = FString());

	/** Fades the whole screen to black (1) or back (0). */
	void FadeTo(float Alpha, float Seconds);
	float GetFade() const { return FadeAlpha; }

	/** Map labels: one per visited place, positioned every frame in viewport pixels. */
	void SetLabels(const TArray<FString>& Names, const TArray<FVector2D>& ViewportPixels, const TArray<bool>& Visible, float Opacity);

	// --- input (also used by the play test) ---
	bool HandleKey(const FKey& Key);
	void MoveSelection(int32 Delta);
	void AdjustSelected(int32 Delta);
	void ActivateSelected();
	void GoBack();

	void EntryHovered(int32 InIndex);
	void EntryClicked(int32 InIndex, int32 Direction);
	void EntrySliderSet(int32 InIndex, float Fraction);

	// --- for the play test ---
	TArray<FString> GetEntryLabels() const;
	int32 GetSelectedIndex() const { return Selected; }
	FString GetEntryValue(const FString& Label) const;
	bool ClickEntryByLabel(const FString& Label);
	bool HoverEntryByLabel(const FString& Label);
	/** Every text on screen right now (titles, entries, values, card, labels, hints). */
	TArray<FString> GetVisibleTexts() const;

protected:
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	struct FEntryDef
	{
		FName Id;
		EGrifinikEntryKind Kind;
		FString Label;
		FString Sub;
	};

	void SetEntries(const TArray<FEntryDef>& Defs, int32 SelectIndex);
	/** The panel with the game's title in the middle of the left side, or only its entries under the location card. */
	void SetPanelSmall(bool bSmall);
	void RefreshValues();
	void ApplySetting(FName Id, int32 Delta, float Fraction = -1.0f);
	void SendAction(FName Action);
	UTexture2D* MakeGradientTexture();

	EGrifinikMenuMode Mode = EGrifinikMenuMode::MainMenu;
	FName Page;
	FName ConfirmAction;
	bool bHasContinue = false;
	FString ContinueSub;
	int32 Selected = 0;
	bool bPanelShown = false;
	bool bIsInteractive = true;
	float PanelAmount = 0.0f;
	float EntriesAmount = 1.0f;
	float CardAmount = 0.0f;
	float CardTarget = 0.0f;
	float CardSpeed = 1.2f;
	float FadeAlpha = 0.0f;
	float FadeTarget = 0.0f;
	float FadeSpeed = 1.0f;
	float HintAmount = 0.0f;
	bool bSkipHint = false;
	float Clock = 0.0f;
	float LabelOpacity = 0.0f;
	int32 MainSelected = 0;

	UPROPERTY()
	TObjectPtr<UCanvasPanel> RootCanvas;

	UPROPERTY()
	TObjectPtr<UImage> Shade;

	UPROPERTY()
	TObjectPtr<UVerticalBox> Panel;

	UPROPERTY()
	TObjectPtr<UTextBlock> TitleSmall;

	UPROPERTY()
	TObjectPtr<UTextBlock> TitleBig;

	UPROPERTY()
	TObjectPtr<UWidget> TitleAccent;

	UPROPERTY()
	TObjectPtr<UTextBlock> Heading;

	UPROPERTY()
	TObjectPtr<UTextBlock> Question;

	UPROPERTY()
	TObjectPtr<UVerticalBox> EntryBox;

	UPROPERTY()
	TArray<TObjectPtr<UGrifinikMenuEntry>> Entries;

	UPROPERTY()
	TObjectPtr<UVerticalBox> Card;

	UPROPERTY()
	TObjectPtr<UTextBlock> CardTitle;

	UPROPERTY()
	TObjectPtr<UTextBlock> CardLine1;

	UPROPERTY()
	TObjectPtr<UTextBlock> CardLine2;

	UPROPERTY()
	TObjectPtr<UTextBlock> Hint;

	UPROPERTY()
	TObjectPtr<UTextBlock> SkipHintText;

	UPROPERTY()
	TObjectPtr<UTextBlock> BuildNote;

	UPROPERTY()
	TObjectPtr<UCanvasPanel> LabelLayer;

	UPROPERTY()
	TArray<TObjectPtr<UTextBlock>> Labels;

	UPROPERTY()
	TObjectPtr<UImage> Black;

	UPROPERTY()
	TObjectPtr<UTexture2D> GradientTexture;
};
