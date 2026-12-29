#include "GrifinikMenuWidget.h"

#include "Blueprint/WidgetLayoutLibrary.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/BorderSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "GrifinikSettings.h"
#include "InputCoreTypes.h"

namespace GrifinikUI
{
	const FLinearColor Orange(1.0f, 0.42f, 0.10f, 1.0f);
	const FLinearColor TextBright(0.95f, 0.95f, 0.96f, 1.0f);
	const FLinearColor TextDim(0.60f, 0.62f, 0.66f, 1.0f);
	const FLinearColor TextFaint(0.42f, 0.44f, 0.48f, 1.0f);

	UObject* FontObject()
	{
		static TWeakObjectPtr<UObject> Cached;
		if (!Cached.IsValid())
		{
			Cached = LoadObject<UObject>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
		}
		return Cached.Get();
	}

	FSlateFontInfo Font(float Size, const TCHAR* Face = TEXT("Regular"), int32 Spacing = 0)
	{
		FSlateFontInfo F(FontObject(), Size, FName(Face));
		F.LetterSpacing = Spacing;
		return F;
	}

	UTextBlock* Text(UWidgetTree* Tree, const FString& S, const FSlateFontInfo& F, const FLinearColor& C)
	{
		UTextBlock* T = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		T->SetText(FText::FromString(S));
		T->SetFont(F);
		T->SetColorAndOpacity(FSlateColor(C));
		T->SetShadowOffset(FVector2D(1.0f, 1.0f));
		T->SetShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.55f));
		return T;
	}

	UImage* Solid(UWidgetTree* Tree, const FLinearColor& C)
	{
		UImage* I = Tree->ConstructWidget<UImage>(UImage::StaticClass());
		I->SetColorAndOpacity(C);
		return I;
	}

	USizeBox* Sized(UWidgetTree* Tree, UWidget* Content, float W, float H)
	{
		USizeBox* B = Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		if (W > 0.0f)
		{
			B->SetWidthOverride(W);
		}
		if (H > 0.0f)
		{
			B->SetHeightOverride(H);
		}
		if (Content)
		{
			B->SetContent(Content);
		}
		return B;
	}

	float Ease(float T)
	{
		T = FMath::Clamp(T, 0.0f, 1.0f);
		return T * T * (3.0f - 2.0f * T);
	}

	bool IsAny(const FKey& K, std::initializer_list<FKey> Keys)
	{
		for (const FKey& X : Keys)
		{
			if (K == X)
			{
				return true;
			}
		}
		return false;
	}
}

using namespace GrifinikUI;

// ---------------------------------------------------------------------------------------------------------------
// One menu line
// ---------------------------------------------------------------------------------------------------------------

void UGrifinikMenuEntry::Build(UGrifinikMenuWidget* InOwner, int32 InIndex, FName InId, EGrifinikEntryKind InKind, const FString& InLabel, const FString& InSub)
{
	Owner = InOwner;
	Index = InIndex;
	Id = InId;
	Kind = InKind;
	Label = InLabel;
	Sub = InSub;

	const bool bButton = Kind == EGrifinikEntryKind::Button;
	Back = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Back->SetBrushColor(FLinearColor(1, 1, 1, 0));
	Back->SetPadding(FMargin(0.0f, bButton ? 7.0f : 5.0f, 12.0f, bButton ? 7.0f : 5.0f));
	Back->SetVisibility(ESlateVisibility::Visible);

	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Back->SetContent(Row);

	Bar = Solid(WidgetTree, Orange);
	UHorizontalBoxSlot* BarSlot = Row->AddChildToHorizontalBox(Sized(WidgetTree, Bar, 3.0f, bButton ? 26.0f : 20.0f));
	BarSlot->SetVerticalAlignment(VAlign_Center);
	BarSlot->SetPadding(FMargin(0, 0, 18.0f, 0));

	UVerticalBox* Texts = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	LabelText = Text(WidgetTree, Label, bButton ? Font(21.0f, TEXT("Regular"), 220) : Font(16.0f, TEXT("Regular"), 60), TextDim);
	Texts->AddChildToVerticalBox(LabelText);
	SubText = Text(WidgetTree, Sub, Font(12.5f, TEXT("Regular"), 40), TextFaint);
	UVerticalBoxSlot* SubSlot = Texts->AddChildToVerticalBox(SubText);
	SubSlot->SetPadding(FMargin(1.0f, 3.0f, 0, 0));
	SubText->SetVisibility(Sub.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	UHorizontalBoxSlot* TextSlot = Row->AddChildToHorizontalBox(Texts);
	TextSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	TextSlot->SetVerticalAlignment(VAlign_Center);

	if (Kind == EGrifinikEntryKind::Choice)
	{
		ValueText = Text(WidgetTree, TEXT(""), Font(16.0f, TEXT("Regular"), 40), TextBright);
		ValueText->SetJustification(ETextJustify::Right);
		UHorizontalBoxSlot* VS = Row->AddChildToHorizontalBox(Sized(WidgetTree, ValueText, ValueWidth, 0.0f));
		VS->SetVerticalAlignment(VAlign_Center);
	}
	else if (Kind == EGrifinikEntryKind::Slider)
	{
		UHorizontalBox* SliderRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		UOverlay* Track = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		SliderTrack = Solid(WidgetTree, FLinearColor(1, 1, 1, 0.14f));
		UOverlaySlot* TS = Track->AddChildToOverlay(SliderTrack);
		TS->SetHorizontalAlignment(HAlign_Fill);
		TS->SetVerticalAlignment(VAlign_Fill);
		SliderFill = Solid(WidgetTree, Orange);
		USizeBox* FillBox = Sized(WidgetTree, SliderFill, 1.0f, 0.0f);
		UOverlaySlot* FS = Track->AddChildToOverlay(FillBox);
		FS->SetHorizontalAlignment(HAlign_Left);
		FS->SetVerticalAlignment(VAlign_Fill);
		UHorizontalBoxSlot* TrackSlot = SliderRow->AddChildToHorizontalBox(Sized(WidgetTree, Track, 150.0f, 3.0f));
		TrackSlot->SetVerticalAlignment(VAlign_Center);
		ValueText = Text(WidgetTree, TEXT(""), Font(16.0f, TEXT("Regular"), 40), TextBright);
		ValueText->SetJustification(ETextJustify::Right);
		UHorizontalBoxSlot* VS = SliderRow->AddChildToHorizontalBox(Sized(WidgetTree, ValueText, ValueWidth - 150.0f, 0.0f));
		VS->SetVerticalAlignment(VAlign_Center);
		UHorizontalBoxSlot* RS = Row->AddChildToHorizontalBox(Sized(WidgetTree, SliderRow, ValueWidth, 0.0f));
		RS->SetVerticalAlignment(VAlign_Center);
	}

	WidgetTree->RootWidget = Sized(WidgetTree, Back, 500.0f, 0.0f);
	SetVisibility(ESlateVisibility::Visible);
	TickVisual(0.0f);
}

void UGrifinikMenuEntry::SetValueText(const FString& InValue)
{
	Value = InValue;
	if (ValueText)
	{
		ValueText->SetText(FText::FromString(FString::Printf(TEXT("\u2039   %s   \u203A"), *InValue)));
	}
}

void UGrifinikMenuEntry::SetSliderValue(float Fraction, const FString& InValue)
{
	Value = InValue;
	SliderFraction = FMath::Clamp(Fraction, 0.0f, 1.0f);
	if (ValueText)
	{
		ValueText->SetText(FText::FromString(InValue));
	}
	if (SliderFill)
	{
		if (USizeBox* Box = Cast<USizeBox>(SliderFill->GetParent()))
		{
			Box->SetWidthOverride(FMath::Max(1.0f, 150.0f * SliderFraction));
		}
	}
}

void UGrifinikMenuEntry::TickVisual(float DeltaSeconds)
{
	Hover = DeltaSeconds <= 0.0f ? (bIsSelected ? 1.0f : 0.0f) : FMath::FInterpConstantTo(Hover, bIsSelected ? 1.0f : 0.0f, DeltaSeconds, 7.0f);
	const float E = Ease(Hover);
	if (Back)
	{
		Back->SetBrushColor(FLinearColor(1, 1, 1, 0.05f * E));
		if (UWidget* Row = Back->GetContent())
		{
			Row->SetRenderTranslation(FVector2D(8.0f * E, 0.0f));
		}
	}
	if (Bar)
	{
		Bar->SetRenderOpacity(E);
		Bar->SetRenderScale(FVector2D(1.0f, 0.4f + 0.6f * E));
	}
	if (LabelText)
	{
		LabelText->SetColorAndOpacity(FSlateColor(FMath::Lerp(TextDim, TextBright, E)));
	}
	if (SubText)
	{
		SubText->SetColorAndOpacity(FSlateColor(FMath::Lerp(TextFaint, TextDim, E)));
	}
	if (ValueText)
	{
		ValueText->SetColorAndOpacity(FSlateColor(FMath::Lerp(TextDim, TextBright, E)));
	}
}

void UGrifinikMenuEntry::NativeOnMouseEnter(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	Super::NativeOnMouseEnter(InGeometry, InMouseEvent);
	// Only a real mouse move selects: when the menu slides in under a mouse that is not moving, Slate sends
	// "enter" events too, and those must not take the highlight away from the keyboard (Enter would then pick
	// whatever happens to be under the pointer).
	if (Owner.IsValid() && !InMouseEvent.GetCursorDelta().IsNearlyZero())
	{
		Owner->EntryHovered(Index);
	}
}

void UGrifinikMenuEntry::ClickAt(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent, bool bDrag)
{
	if (!Owner.IsValid())
	{
		return;
	}
	const FVector2D Local = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
	const float W = InGeometry.GetLocalSize().X;
	const float ValueStart = W - 12.0f - ValueWidth;
	if (Kind == EGrifinikEntryKind::Slider && Local.X >= ValueStart - 10.0f && Local.X <= ValueStart + 160.0f)
	{
		Owner->EntrySliderSet(Index, FMath::Clamp((Local.X - ValueStart) / 150.0f, 0.0f, 1.0f));
		return;
	}
	if (bDrag)
	{
		return;
	}
	int32 Dir = 1;
	if (Local.X >= ValueStart && Local.X < ValueStart + ValueWidth * 0.45f)
	{
		Dir = -1;
	}
	Owner->EntryClicked(Index, Dir);
}

FReply UGrifinikMenuEntry::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		ClickAt(InGeometry, InMouseEvent, false);
		return FReply::Handled();
	}
	if (InMouseEvent.GetEffectingButton() == EKeys::RightMouseButton && Owner.IsValid() && Kind != EGrifinikEntryKind::Button)
	{
		Owner->EntryClicked(Index, -1);
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply UGrifinikMenuEntry::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (Kind == EGrifinikEntryKind::Slider && InMouseEvent.IsMouseButtonDown(EKeys::LeftMouseButton))
	{
		ClickAt(InGeometry, InMouseEvent, true);
		return FReply::Handled();
	}
	if (Owner.IsValid() && !bIsSelected && !InMouseEvent.GetCursorDelta().IsNearlyZero())
	{
		Owner->EntryHovered(Index);   // the mouse moved on this line (it may have been here already)
	}
	return Super::NativeOnMouseMove(InGeometry, InMouseEvent);
}

// ---------------------------------------------------------------------------------------------------------------
// The menu
// ---------------------------------------------------------------------------------------------------------------

UTexture2D* UGrifinikMenuWidget::MakeGradientTexture()
{
	// A soft dark gradient from the left edge, made in memory (no texture asset).
	const int32 W = 256;
	UTexture2D* T = UTexture2D::CreateTransient(W, 1, PF_B8G8R8A8);
	if (!T)
	{
		return nullptr;
	}
	T->SRGB = true;
	T->Filter = TF_Bilinear;
	T->AddressX = TA_Clamp;
	T->AddressY = TA_Clamp;
	FTexture2DMipMap& Mip = T->GetPlatformData()->Mips[0];
	FColor* Data = static_cast<FColor*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
	for (int32 x = 0; x < W; ++x)
	{
		const float U = (float)x / (W - 1);
		const float A = FMath::Pow(1.0f - Ease(U), 1.35f) * 0.93f;
		Data[x] = FColor(6, 7, 10, (uint8)FMath::RoundToInt(A * 255.0f));
	}
	Mip.BulkData.Unlock();
	T->UpdateResource();
	return T;
}

void UGrifinikMenuWidget::Build(EGrifinikMenuMode InMode)
{
	Mode = InMode;
	SetIsFocusable(true);
	SetVisibility(ESlateVisibility::Visible);

	RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = RootCanvas;

	auto Place = [this](UWidget* W, FAnchors Anchors, FVector2D Alignment, FMargin Offsets, bool bAutoSize, int32 Z)
	{
		UCanvasPanelSlot* S = RootCanvas->AddChildToCanvas(W);
		S->SetAnchors(Anchors);
		S->SetAlignment(Alignment);
		S->SetOffsets(Offsets);
		S->SetAutoSize(bAutoSize);
		S->SetZOrder(Z);
		return S;
	};

	// map labels (under the panel)
	LabelLayer = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	LabelLayer->SetVisibility(ESlateVisibility::HitTestInvisible);
	Place(LabelLayer, FAnchors(0, 0, 1, 1), FVector2D::ZeroVector, FMargin(0), false, 1);

	// in the pause menu the game behind is dimmed
	if (Mode == EGrifinikMenuMode::Pause)
	{
		UImage* Dim = Solid(WidgetTree, FLinearColor(0.0f, 0.0f, 0.0f, 0.45f));
		Dim->SetVisibility(ESlateVisibility::HitTestInvisible);
		Place(Dim, FAnchors(0, 0, 1, 1), FVector2D::ZeroVector, FMargin(0), false, 0);
	}

	// the dark gradient behind the panel
	GradientTexture = MakeGradientTexture();
	Shade = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
	if (GradientTexture)
	{
		Shade->SetBrushFromTexture(GradientTexture, false);
	}
	Shade->SetVisibility(ESlateVisibility::HitTestInvisible);
	Place(Shade, FAnchors(0, 0, 0, 1), FVector2D::ZeroVector, FMargin(0, 0, 1050.0f, 0), false, 2);

	// the panel: title, heading, question, entries
	Panel = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Panel->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	TitleSmall = Text(WidgetTree, TEXT("THE SECRET OF"), Font(16.0f, TEXT("Regular"), 760), FLinearColor(0.74f, 0.75f, 0.78f, 0.9f));
	Panel->AddChildToVerticalBox(TitleSmall)->SetPadding(FMargin(4.0f, 0, 0, 0));
	TitleBig = Text(WidgetTree, Mode == EGrifinikMenuMode::Pause ? TEXT("PAUSED") : TEXT("GRIFINIK"), Font(64.0f, TEXT("Light"), 240), TextBright);
	Panel->AddChildToVerticalBox(TitleBig)->SetPadding(FMargin(0, -4.0f, 0, 0));
	if (Mode == EGrifinikMenuMode::Pause)
	{
		TitleSmall->SetText(FText::FromString(TEXT("THE SECRET OF GRIFINIK")));
	}
	UImage* Accent = Solid(WidgetTree, Orange);
	TitleAccent = Sized(WidgetTree, Accent, 64.0f, 2.0f);
	Panel->AddChildToVerticalBox(TitleAccent)->SetPadding(FMargin(4.0f, 14.0f, 0, 0));
	Heading = Text(WidgetTree, TEXT(""), Font(13.0f, TEXT("Regular"), 600), TextFaint);
	Panel->AddChildToVerticalBox(Heading)->SetPadding(FMargin(4.0f, 34.0f, 0, 0));
	Question = Text(WidgetTree, TEXT(""), Font(17.0f, TEXT("Regular"), 20), FLinearColor(0.85f, 0.86f, 0.88f, 1.0f));
	Question->SetAutoWrapText(false);
	Panel->AddChildToVerticalBox(Question)->SetPadding(FMargin(4.0f, 22.0f, 0, 4.0f));
	EntryBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	EntryBox->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Panel->AddChildToVerticalBox(EntryBox)->SetPadding(FMargin(-21.0f, 26.0f, 0, 0));
	Place(Panel, FAnchors(0, 0.5f, 0, 0.5f), FVector2D(0, 0.5f), FMargin(130.0f, -10.0f, 0, 0), true, 3);

	// the location card
	Card = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Card->SetVisibility(ESlateVisibility::HitTestInvisible);
	UImage* CardAccent = Solid(WidgetTree, Orange);
	Card->AddChildToVerticalBox(Sized(WidgetTree, CardAccent, 56.0f, 2.0f))->SetPadding(FMargin(4.0f, 0, 0, 18.0f));
	CardTitle = Text(WidgetTree, TEXT(""), Font(58.0f, TEXT("Light"), 300), TextBright);
	Card->AddChildToVerticalBox(CardTitle);
	CardLine1 = Text(WidgetTree, TEXT(""), Font(22.0f, TEXT("Regular"), 30), FLinearColor(0.86f, 0.86f, 0.88f, 1.0f));
	Card->AddChildToVerticalBox(CardLine1)->SetPadding(FMargin(3.0f, 6.0f, 0, 0));
	CardLine2 = Text(WidgetTree, TEXT(""), Font(13.0f, TEXT("Regular"), 560), TextDim);
	Card->AddChildToVerticalBox(CardLine2)->SetPadding(FMargin(4.0f, 16.0f, 0, 0));
	Card->SetRenderOpacity(0.0f);
	Place(Card, FAnchors(0, 0.5f, 0, 0.5f), FVector2D(0, 0.5f), FMargin(130.0f, 150.0f, 0, 0), true, 4);

	// hints and the build note
	Hint = Text(WidgetTree, TEXT(""), Font(11.5f, TEXT("Regular"), 140), TextFaint);
	Hint->SetVisibility(ESlateVisibility::HitTestInvisible);
	Place(Hint, FAnchors(0, 1, 0, 1), FVector2D(0, 1), FMargin(134.0f, -46.0f, 0, 0), true, 5);
	SkipHintText = Text(WidgetTree, TEXT(""), Font(11.5f, TEXT("Regular"), 140), TextFaint);
	SkipHintText->SetVisibility(ESlateVisibility::HitTestInvisible);
	SkipHintText->SetRenderOpacity(0.0f);
	Place(SkipHintText, FAnchors(0, 1, 0, 1), FVector2D(0, 1), FMargin(134.0f, -46.0f, 0, 0), true, 5);
	BuildNote = Text(WidgetTree, TEXT("early build"), Font(10.5f, TEXT("Regular"), 200), FLinearColor(0.40f, 0.41f, 0.44f, 0.75f));
	BuildNote->SetVisibility(ESlateVisibility::HitTestInvisible);
	Place(BuildNote, FAnchors(1, 1, 1, 1), FVector2D(1, 1), FMargin(-34.0f, -26.0f, 0, 0), true, 5);

	// the fade to black, over everything
	Black = Solid(WidgetTree, FLinearColor(0, 0, 0, 1));
	Black->SetVisibility(ESlateVisibility::HitTestInvisible);
	Black->SetRenderOpacity(0.0f);
	Place(Black, FAnchors(0, 0, 1, 1), FVector2D::ZeroVector, FMargin(0), false, 20);

	ShowMainPage();
	SetPanelShown(false, true);
}

void UGrifinikMenuWidget::NativeConstruct()
{
	Super::NativeConstruct();
	SetKeyboardFocus();
}

void UGrifinikMenuWidget::SetContinueInfo(bool bHasSave, const FString& InSub)
{
	bHasContinue = bHasSave;
	ContinueSub = InSub;
	if (Page == TEXT("Main"))
	{
		ShowMainPage();
	}
}

void UGrifinikMenuWidget::SetEntries(const TArray<FEntryDef>& Defs, int32 SelectIndex)
{
	EntryBox->ClearChildren();
	Entries.Reset();
	for (int32 i = 0; i < Defs.Num(); ++i)
	{
		UGrifinikMenuEntry* E = CreateWidget<UGrifinikMenuEntry>(this, UGrifinikMenuEntry::StaticClass());
		E->Build(this, i, Defs[i].Id, Defs[i].Kind, Defs[i].Label, Defs[i].Sub);
		UVerticalBoxSlot* S = EntryBox->AddChildToVerticalBox(E);
		const bool bGapBefore = Defs[i].Id == TEXT("Back") || Defs[i].Id == TEXT("Cancel");
		S->SetPadding(FMargin(0, bGapBefore ? 14.0f : 1.0f, 0, 1.0f));
		Entries.Add(E);
	}
	Selected = FMath::Clamp(SelectIndex, 0, FMath::Max(0, Entries.Num() - 1));
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		Entries[i]->SetSelected(i == Selected);
		Entries[i]->TickVisual(0.0f);
	}
	RefreshValues();
	EntriesAmount = 0.0f;
}

void UGrifinikMenuWidget::ShowMainPage()
{
	const FName Prev = Page;
	Page = TEXT("Main");
	SetPanelSmall(false);
	Heading->SetText(FText::GetEmpty());
	Heading->SetVisibility(ESlateVisibility::Collapsed);
	Question->SetVisibility(ESlateVisibility::Collapsed);
	TArray<FEntryDef> Defs;
	if (Mode == EGrifinikMenuMode::MainMenu)
	{
		if (bHasContinue)
		{
			Defs.Add({TEXT("Continue"), EGrifinikEntryKind::Button, TEXT("CONTINUE"), ContinueSub});
		}
		Defs.Add({TEXT("NewGame"), EGrifinikEntryKind::Button, TEXT("NEW GAME"), TEXT("")});
		Defs.Add({TEXT("Settings"), EGrifinikEntryKind::Button, TEXT("SETTINGS"), TEXT("")});
		Defs.Add({TEXT("Quit"), EGrifinikEntryKind::Button, TEXT("QUIT"), TEXT("")});
		Hint->SetText(FText::FromString(TEXT("W / S   choose        ENTER   select")));
	}
	else
	{
		Defs.Add({TEXT("Resume"), EGrifinikEntryKind::Button, TEXT("RESUME"), TEXT("")});
		Defs.Add({TEXT("Settings"), EGrifinikEntryKind::Button, TEXT("SETTINGS"), TEXT("")});
		Defs.Add({TEXT("BackToMap"), EGrifinikEntryKind::Button, TEXT("BACK TO THE MAP"), TEXT("")});
		Defs.Add({TEXT("Quit"), EGrifinikEntryKind::Button, TEXT("QUIT"), TEXT("")});
		Hint->SetText(FText::FromString(TEXT("W / S   choose        ENTER   select        P   resume")));
	}
	int32 Sel = 0;
	if (Prev == TEXT("Settings"))
	{
		Sel = Defs.IndexOfByPredicate([](const FEntryDef& D) { return D.Id == TEXT("Settings"); });
	}
	else if (Prev == TEXT("Confirm"))
	{
		Sel = MainSelected;
	}
	SetEntries(Defs, Sel);
}

void UGrifinikMenuWidget::SetPanelSmall(bool bSmall)
{
	const ESlateVisibility V = bSmall ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible;
	for (UWidget* W : {static_cast<UWidget*>(TitleSmall.Get()), static_cast<UWidget*>(TitleBig.Get()), TitleAccent.Get()})
	{
		if (W)
		{
			W->SetVisibility(V);
		}
	}
	if (UCanvasPanelSlot* S = Panel ? Cast<UCanvasPanelSlot>(Panel->Slot) : nullptr)
	{
		S->SetPosition(FVector2D(130.0f, bSmall ? 320.0f : -10.0f));
	}
}

void UGrifinikMenuWidget::ShowMapPage()
{
	Page = TEXT("Map");
	SetPanelSmall(true);
	Heading->SetVisibility(ESlateVisibility::Collapsed);
	Question->SetVisibility(ESlateVisibility::Collapsed);
	const TArray<FEntryDef> Defs = {
		{TEXT("Continue"), EGrifinikEntryKind::Button, TEXT("CONTINUE"), TEXT("")},
		{TEXT("MainMenu"), EGrifinikEntryKind::Button, TEXT("MAIN MENU"), TEXT("")},
	};
	Hint->SetText(FText::FromString(TEXT("W / S   choose        ENTER   select        ESC   main menu")));
	SetEntries(Defs, 0);
}

void UGrifinikMenuWidget::ShowSettingsPage()
{
	MainSelected = Selected;
	Page = TEXT("Settings");
	Heading->SetText(FText::FromString(TEXT("SETTINGS")));
	Heading->SetVisibility(ESlateVisibility::HitTestInvisible);
	Question->SetVisibility(ESlateVisibility::Collapsed);
	TArray<FEntryDef> Defs = {
		{TEXT("Quality"), EGrifinikEntryKind::Choice, TEXT("Graphics quality"), TEXT("")},
		{TEXT("WindowMode"), EGrifinikEntryKind::Choice, TEXT("Window mode"), TEXT("")},
		{TEXT("Resolution"), EGrifinikEntryKind::Choice, TEXT("Resolution"), TEXT("")},
		{TEXT("VSync"), EGrifinikEntryKind::Choice, TEXT("VSync"), TEXT("")},
		{TEXT("MotionBlur"), EGrifinikEntryKind::Choice, TEXT("Motion blur"), TEXT("")},
		{TEXT("Sensitivity"), EGrifinikEntryKind::Slider, TEXT("Mouse sensitivity"), TEXT("")},
		{TEXT("InvertY"), EGrifinikEntryKind::Choice, TEXT("Invert mouse Y"), TEXT("")},
		{TEXT("Volume"), EGrifinikEntryKind::Slider, TEXT("Master volume"), TEXT("")},
		{TEXT("Back"), EGrifinikEntryKind::Button, TEXT("BACK"), TEXT("")},
	};
	Hint->SetText(FText::FromString(TEXT("W / S   choose        A / D   change        ESC   back")));
	SetEntries(Defs, 0);
}

void UGrifinikMenuWidget::ShowConfirmPage(const FString& InQuestion, const FString& ConfirmLabel, FName InConfirmAction)
{
	if (Page == TEXT("Main"))
	{
		MainSelected = Selected;
	}
	Page = TEXT("Confirm");
	ConfirmAction = InConfirmAction;
	Heading->SetVisibility(ESlateVisibility::Collapsed);
	Question->SetText(FText::FromString(InQuestion));
	Question->SetVisibility(ESlateVisibility::HitTestInvisible);
	TArray<FEntryDef> Defs = {
		{InConfirmAction, EGrifinikEntryKind::Button, ConfirmLabel.ToUpper(), TEXT("")},
		{TEXT("Cancel"), EGrifinikEntryKind::Button, TEXT("CANCEL"), TEXT("")},
	};
	Hint->SetText(FText::FromString(TEXT("W / S   choose        ENTER   select        ESC   back")));
	SetEntries(Defs, 1);
}

void UGrifinikMenuWidget::RefreshValues()
{
	UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(this);
	if (!S)
	{
		return;
	}
	static const TCHAR* QualityNames[] = {TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic")};
	for (UGrifinikMenuEntry* E : Entries)
	{
		const FName Id = E->GetId();
		if (Id == TEXT("Quality"))
		{
			E->SetValueText(QualityNames[FMath::Clamp(S->GetGraphicsQuality(), 0, 3)]);
		}
		else if (Id == TEXT("WindowMode"))
		{
			const EWindowMode::Type M = S->GetWindowMode();
			E->SetValueText(M == EWindowMode::Fullscreen ? TEXT("Fullscreen") : M == EWindowMode::WindowedFullscreen ? TEXT("Borderless") : TEXT("Windowed"));
		}
		else if (Id == TEXT("Resolution"))
		{
			const FIntPoint R = S->GetResolution();
			E->SetValueText(FString::Printf(TEXT("%d x %d"), R.X, R.Y));
		}
		else if (Id == TEXT("VSync"))
		{
			E->SetValueText(S->GetVSync() ? TEXT("On") : TEXT("Off"));
		}
		else if (Id == TEXT("MotionBlur"))
		{
			E->SetValueText(S->GetMotionBlur() ? TEXT("On") : TEXT("Off"));
		}
		else if (Id == TEXT("InvertY"))
		{
			E->SetValueText(S->GetInvertMouseY() ? TEXT("On") : TEXT("Off"));
		}
		else if (Id == TEXT("Sensitivity"))
		{
			const float V = S->GetMouseSensitivity();
			E->SetSliderValue((V - 0.2f) / 2.8f, FString::Printf(TEXT("%.1f"), V));
		}
		else if (Id == TEXT("Volume"))
		{
			const float V = S->GetMasterVolume();
			E->SetSliderValue(V, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(V * 100.0f)));
		}
	}
}

void UGrifinikMenuWidget::ApplySetting(FName Id, int32 Delta, float Fraction)
{
	UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(this);
	if (!S)
	{
		return;
	}
	auto Wrap = [](int32 V, int32 N) { return ((V % N) + N) % N; };
	if (Id == TEXT("Quality"))
	{
		S->SetGraphicsQuality(Wrap(S->GetGraphicsQuality() + Delta, 4));
	}
	else if (Id == TEXT("WindowMode"))
	{
		const EWindowMode::Type Order[] = {EWindowMode::Fullscreen, EWindowMode::WindowedFullscreen, EWindowMode::Windowed};
		int32 Cur = 0;
		for (int32 i = 0; i < 3; ++i)
		{
			if (Order[i] == S->GetWindowMode())
			{
				Cur = i;
			}
		}
		S->SetWindowMode(Order[Wrap(Cur + Delta, 3)]);
	}
	else if (Id == TEXT("Resolution"))
	{
		const TArray<FIntPoint> Choices = S->GetResolutionChoices();
		if (Choices.Num() > 0)
		{
			const int32 Cur = FMath::Max(0, Choices.IndexOfByKey(S->GetResolution()));
			S->SetResolution(Choices[Wrap(Cur + Delta, Choices.Num())]);
		}
	}
	else if (Id == TEXT("VSync"))
	{
		S->SetVSync(!S->GetVSync());
	}
	else if (Id == TEXT("MotionBlur"))
	{
		S->SetMotionBlur(!S->GetMotionBlur());
	}
	else if (Id == TEXT("InvertY"))
	{
		S->SetInvertMouseY(!S->GetInvertMouseY());
	}
	else if (Id == TEXT("Sensitivity"))
	{
		float V = Fraction >= 0.0f ? 0.2f + Fraction * 2.8f : S->GetMouseSensitivity() + 0.1f * Delta;
		V = FMath::RoundToFloat(FMath::Clamp(V, 0.2f, 3.0f) * 10.0f) / 10.0f;
		S->SetMouseSensitivity(V);
	}
	else if (Id == TEXT("Volume"))
	{
		float V = Fraction >= 0.0f ? Fraction : S->GetMasterVolume() + 0.05f * Delta;
		V = FMath::RoundToFloat(FMath::Clamp(V, 0.0f, 1.0f) * 20.0f) / 20.0f;
		S->SetMasterVolume(V);
	}
	RefreshValues();
}

void UGrifinikMenuWidget::SendAction(FName Action)
{
	if (OnAction)
	{
		OnAction(Action);
	}
}

void UGrifinikMenuWidget::SetPanelShown(bool bShown, bool bInstant)
{
	bPanelShown = bShown;
	if (bInstant)
	{
		PanelAmount = bShown ? 1.0f : 0.0f;
	}
}

void UGrifinikMenuWidget::ShowCard(const FString& Title, const FString& Line1, const FString& Line2)
{
	CardTitle->SetText(FText::FromString(Title.ToUpper()));
	CardLine1->SetText(FText::FromString(Line1));
	CardLine2->SetText(FText::FromString(Line2.ToUpper()));
	CardLine1->SetVisibility(Line1.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	CardLine2->SetVisibility(Line2.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	CardTarget = 1.0f;
	CardSpeed = 1.0f / 0.9f;
}

void UGrifinikMenuWidget::HideCard(float Seconds)
{
	CardTarget = 0.0f;
	CardSpeed = 1.0f / FMath::Max(Seconds, 0.01f);
}

TArray<FString> UGrifinikMenuWidget::GetCardLines() const
{
	TArray<FString> Out;
	if (CardAmount > 0.01f || CardTarget > 0.5f)
	{
		for (const UTextBlock* T : {CardTitle.Get(), CardLine1.Get(), CardLine2.Get()})
		{
			if (T && T->GetVisibility() != ESlateVisibility::Collapsed && !T->GetText().IsEmpty())
			{
				Out.Add(T->GetText().ToString());
			}
		}
	}
	return Out;
}

void UGrifinikMenuWidget::SetSkipHint(bool bShown, const FString& Text)
{
	bSkipHint = bShown;
	if (bShown && SkipHintText)
	{
		SkipHintText->SetText(FText::FromString(Text.IsEmpty() ? TEXT("ENTER   continue        ESC   back to the menu") : *Text));
	}
}

void UGrifinikMenuWidget::FadeTo(float Alpha, float Seconds)
{
	FadeTarget = FMath::Clamp(Alpha, 0.0f, 1.0f);
	FadeSpeed = Seconds <= 0.0f ? 1000.0f : 1.0f / Seconds;
	if (Seconds <= 0.0f)
	{
		FadeAlpha = FadeTarget;
	}
}

void UGrifinikMenuWidget::SetLabels(const TArray<FString>& Names, const TArray<FVector2D>& ViewportPixels, const TArray<bool>& Visible, float Opacity)
{
	if (!LabelLayer)
	{
		return;
	}
	LabelOpacity = Opacity;
	const float Scale = FMath::Max(UWidgetLayoutLibrary::GetViewportScale(this), 0.01f);
	while (Labels.Num() < Names.Num())
	{
		UTextBlock* T = Text(WidgetTree, TEXT(""), Font(12.5f, TEXT("Regular"), 420), FLinearColor(1.0f, 0.93f, 0.86f, 1.0f));
		T->SetShadowOffset(FVector2D(0.0f, 1.0f));
		T->SetShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.9f));
		UCanvasPanelSlot* S = LabelLayer->AddChildToCanvas(T);
		S->SetAutoSize(true);
		S->SetAlignment(FVector2D(0.0f, 0.5f));   // to the right of the marker, clear of its beam
		Labels.Add(T);
	}
	for (int32 i = 0; i < Labels.Num(); ++i)
	{
		UTextBlock* T = Labels[i];
		const bool bShow = i < Names.Num() && Visible.IsValidIndex(i) && Visible[i] && Opacity > 0.001f;
		T->SetVisibility(bShow ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		if (!bShow)
		{
			continue;
		}
		T->SetText(FText::FromString(Names[i].ToUpper()));
		T->SetRenderOpacity(Opacity);
		if (UCanvasPanelSlot* S = Cast<UCanvasPanelSlot>(T->Slot))
		{
			S->SetPosition(ViewportPixels[i] / Scale + FVector2D(24.0f, 0.0f));
		}
	}
}

// --- input -------------------------------------------------------------------------------------------------------

bool UGrifinikMenuWidget::HandleKey(const FKey& Key)
{
	const bool bUp = IsAny(Key, {EKeys::W, EKeys::Up, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_LeftStick_Up});
	const bool bDown = IsAny(Key, {EKeys::S, EKeys::Down, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_LeftStick_Down});
	const bool bLeft = IsAny(Key, {EKeys::A, EKeys::Left, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_LeftStick_Left});
	const bool bRight = IsAny(Key, {EKeys::D, EKeys::Right, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_LeftStick_Right});
	const bool bAccept = IsAny(Key, {EKeys::Enter, EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom});
	const bool bBack = IsAny(Key, {EKeys::Escape, EKeys::BackSpace, EKeys::Gamepad_FaceButton_Right});
	const bool bResume = Mode == EGrifinikMenuMode::Pause && IsAny(Key, {EKeys::P, EKeys::Gamepad_Special_Right});

	if (!bIsInteractive)
	{
		if (bAccept)
		{
			SendAction(TEXT("Skip"));
			return true;
		}
		if (bBack)
		{
			SendAction(TEXT("Back"));
			return true;
		}
		return false;
	}
	if (bResume)
	{
		SendAction(TEXT("Resume"));
		return true;
	}
	if (bUp)
	{
		MoveSelection(-1);
	}
	else if (bDown)
	{
		MoveSelection(1);
	}
	else if (bLeft)
	{
		AdjustSelected(-1);
	}
	else if (bRight)
	{
		AdjustSelected(1);
	}
	else if (bAccept)
	{
		ActivateSelected();
	}
	else if (bBack)
	{
		GoBack();
	}
	else
	{
		return false;
	}
	return true;
}

void UGrifinikMenuWidget::MoveSelection(int32 Delta)
{
	if (Entries.Num() == 0)
	{
		return;
	}
	Selected = ((Selected + Delta) % Entries.Num() + Entries.Num()) % Entries.Num();
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		Entries[i]->SetSelected(i == Selected);
	}
}

void UGrifinikMenuWidget::AdjustSelected(int32 Delta)
{
	if (Entries.IsValidIndex(Selected) && Entries[Selected]->GetKind() != EGrifinikEntryKind::Button)
	{
		ApplySetting(Entries[Selected]->GetId(), Delta);
	}
}

void UGrifinikMenuWidget::ActivateSelected()
{
	if (!Entries.IsValidIndex(Selected))
	{
		return;
	}
	UGrifinikMenuEntry* E = Entries[Selected];
	const FName Id = E->GetId();
	if (E->GetKind() != EGrifinikEntryKind::Button)
	{
		ApplySetting(Id, 1);
		return;
	}
	if (Id == TEXT("Settings"))
	{
		ShowSettingsPage();
	}
	else if (Id == TEXT("Back") || Id == TEXT("Cancel"))
	{
		GoBack();
	}
	else if (Id == TEXT("BackToMap"))
	{
		ShowConfirmPage(TEXT("Go back to the map?\nYou will continue from the last checkpoint."), TEXT("Back to the map"), TEXT("ConfirmBackToMap"));
	}
	else if (Id == TEXT("Quit") && Mode == EGrifinikMenuMode::Pause)
	{
		ShowConfirmPage(TEXT("Quit the game?\nYou will continue from the last checkpoint."), TEXT("Quit"), TEXT("ConfirmQuit"));
	}
	else
	{
		SendAction(Id);
	}
}

void UGrifinikMenuWidget::GoBack()
{
	if (Page == TEXT("Settings"))
	{
		if (UGrifinikSettingsSubsystem* S = UGrifinikSettingsSubsystem::Get(this))
		{
			S->FlushDisplaySettings();
		}
		ShowMainPage();
	}
	else if (Page == TEXT("Confirm"))
	{
		ShowMainPage();
	}
	else if (Page == TEXT("Map"))
	{
		SendAction(TEXT("MainMenu"));
	}
	else if (Mode == EGrifinikMenuMode::Pause)
	{
		SendAction(TEXT("Resume"));
	}
}

void UGrifinikMenuWidget::EntryHovered(int32 InIndex)
{
	if (!bIsInteractive || PanelAmount < 0.5f || !Entries.IsValidIndex(InIndex))
	{
		return;
	}
	Selected = InIndex;
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		Entries[i]->SetSelected(i == Selected);
	}
}

void UGrifinikMenuWidget::EntryClicked(int32 InIndex, int32 Direction)
{
	if (!bIsInteractive || PanelAmount < 0.5f || !Entries.IsValidIndex(InIndex))
	{
		return;
	}
	EntryHovered(InIndex);
	if (Entries[InIndex]->GetKind() == EGrifinikEntryKind::Button)
	{
		ActivateSelected();
	}
	else
	{
		ApplySetting(Entries[InIndex]->GetId(), Direction);
	}
}

void UGrifinikMenuWidget::EntrySliderSet(int32 InIndex, float Fraction)
{
	if (!bIsInteractive || PanelAmount < 0.5f || !Entries.IsValidIndex(InIndex))
	{
		return;
	}
	EntryHovered(InIndex);
	ApplySetting(Entries[InIndex]->GetId(), 0, Fraction);
}

FReply UGrifinikMenuWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	// (Enter, Space and Esc count once each time you press them: held down they must not run on into the next page)
	if (InKeyEvent.IsRepeat() && IsAny(InKeyEvent.GetKey(), {EKeys::Enter, EKeys::SpaceBar, EKeys::Escape, EKeys::BackSpace, EKeys::P}))
	{
		return FReply::Handled();
	}
	if (HandleKey(InKeyEvent.GetKey()))
	{
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

FReply UGrifinikMenuWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (!bIsInteractive && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		SendAction(TEXT("Skip"));
	}
	return FReply::Handled().SetUserFocus(TakeWidget(), EFocusCause::Mouse);
}

void UGrifinikMenuWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	const float Dt = FMath::Min(InDeltaTime, 0.1f);
	Clock += Dt;

	PanelAmount = FMath::FInterpConstantTo(PanelAmount, bPanelShown ? 1.0f : 0.0f, Dt, 1.0f / 0.4f);
	const float P = Ease(PanelAmount);
	if (Panel)
	{
		Panel->SetRenderOpacity(P);
		Panel->SetRenderTranslation(FVector2D(-70.0f * (1.0f - P), 0.0f));
		Panel->SetVisibility(PanelAmount > 0.01f ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
	}
	const float CardE = Ease(CardAmount);
	if (Shade)
	{
		Shade->SetRenderOpacity(FMath::Max(Page == TEXT("Map") ? 0.0f : P, CardE * 0.85f));
	}
	if (Hint)
	{
		Hint->SetRenderOpacity(P);
	}
	EntriesAmount = FMath::FInterpConstantTo(EntriesAmount, 1.0f, Dt, 1.0f / 0.22f);
	if (EntryBox)
	{
		const float E = Ease(EntriesAmount);
		EntryBox->SetRenderOpacity(E);
		EntryBox->SetRenderTranslation(FVector2D(0.0f, 10.0f * (1.0f - E)));
	}
	for (UGrifinikMenuEntry* E : Entries)
	{
		E->TickVisual(Dt);
	}

	CardAmount = FMath::FInterpConstantTo(CardAmount, CardTarget, Dt, CardSpeed);
	if (Card)
	{
		Card->SetRenderOpacity(CardE);
		Card->SetRenderTranslation(FVector2D(0.0f, 14.0f * (1.0f - CardE)));
	}
	HintAmount = FMath::FInterpConstantTo(HintAmount, bSkipHint ? 1.0f : 0.0f, Dt, 2.0f);
	if (SkipHintText)
	{
		SkipHintText->SetRenderOpacity(Ease(HintAmount) * 0.9f);
	}

	FadeAlpha = FMath::FInterpConstantTo(FadeAlpha, FadeTarget, Dt, FadeSpeed);
	if (Black)
	{
		Black->SetRenderOpacity(FadeAlpha);
		Black->SetVisibility(FadeAlpha > 0.001f ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}

	// keep the keyboard on the menu (clicking the map must not take it away)
	if (bIsInteractive && PanelAmount > 0.5f && !HasAnyUserFocus() && FSlateApplication::IsInitialized())
	{
		SetKeyboardFocus();
	}
}

// --- for the play test ----------------------------------------------------------------------------------------

TArray<FString> UGrifinikMenuWidget::GetEntryLabels() const
{
	TArray<FString> Out;
	if (PanelAmount > 0.01f || bPanelShown)
	{
		for (const UGrifinikMenuEntry* E : Entries)
		{
			Out.Add(E->GetLabel());
		}
	}
	return Out;
}

FString UGrifinikMenuWidget::GetEntryValue(const FString& InLabel) const
{
	for (const UGrifinikMenuEntry* E : Entries)
	{
		if (E->GetLabel().Equals(InLabel, ESearchCase::IgnoreCase))
		{
			return E->GetValue();
		}
	}
	return FString();
}

bool UGrifinikMenuWidget::HoverEntryByLabel(const FString& InLabel)
{
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		if (Entries[i]->GetLabel().Equals(InLabel, ESearchCase::IgnoreCase))
		{
			EntryHovered(i);
			return Selected == i;
		}
	}
	return false;
}

bool UGrifinikMenuWidget::ClickEntryByLabel(const FString& InLabel)
{
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		if (Entries[i]->GetLabel().Equals(InLabel, ESearchCase::IgnoreCase))
		{
			if (!bIsInteractive || PanelAmount < 0.5f)
			{
				return false;
			}
			EntryClicked(i, 1);
			return true;
		}
	}
	return false;
}

TArray<FString> UGrifinikMenuWidget::GetVisibleTexts() const
{
	TArray<FString> Out;
	auto Add = [&Out](const UTextBlock* T, float Opacity)
	{
		if (T && Opacity > 0.01f && T->GetVisibility() != ESlateVisibility::Collapsed && T->GetVisibility() != ESlateVisibility::Hidden)
		{
			const FString S = T->GetText().ToString();
			if (!S.IsEmpty())
			{
				Out.Add(S);
			}
		}
	};
	const float P = PanelAmount;
	Add(TitleSmall, P);
	Add(TitleBig, P);
	Add(Heading, P);
	Add(Question, P);
	if (P > 0.01f)
	{
		for (const UGrifinikMenuEntry* E : Entries)
		{
			Out.Add(E->GetLabel());
			if (!E->GetSub().IsEmpty())
			{
				Out.Add(E->GetSub());
			}
			if (!E->GetValue().IsEmpty())
			{
				Out.Add(E->GetValue());
			}
		}
	}
	Add(CardTitle, CardAmount);
	Add(CardLine1, CardAmount);
	Add(CardLine2, CardAmount);
	Add(Hint, P);
	Add(SkipHintText, HintAmount);
	Add(BuildNote, 1.0f);
	for (const UTextBlock* L : Labels)
	{
		Add(L, L ? L->GetRenderOpacity() : 0.0f);
	}
	return Out;
}
