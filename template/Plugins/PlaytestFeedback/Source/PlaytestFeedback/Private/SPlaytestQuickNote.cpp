#include "SPlaytestQuickNote.h"
#include "PlaytestFeedbackStyle.h"
#include "PlaytestReport.h"

#include "Framework/Application/SlateApplication.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "PlaytestFeedback"

void SPlaytestQuickNote::Construct(const FArguments& InArgs)
{
	OnCommit = InArgs._OnCommit;
	MaxChars = FMath::Max(1, InArgs._MaxChars);
	const FText Prompt = InArgs._Prompt.IsEmpty()
		? LOCTEXT("NotePrompt", "Feedback note. Enter saves, Esc saves without a note.")
		: InArgs._Prompt;

	FieldStyle = FCoreStyle::Get().GetWidgetStyle<FEditableTextBoxStyle>("NormalEditableTextBox");
	FieldStyle.SetBackgroundImageNormal(*FPlaytestFeedbackStyle::Brush("PF.Field"))
		.SetBackgroundImageHovered(*FPlaytestFeedbackStyle::Brush("PF.Field"))
		.SetBackgroundImageFocused(*FPlaytestFeedbackStyle::Brush("PF.Field.Focused"))
		.SetBackgroundImageReadOnly(*FPlaytestFeedbackStyle::Brush("PF.Field"))
		.SetPadding(FMargin(12.f, 8.f))
		.SetFont(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
		.SetForegroundColor(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text")))
		.SetFocusedForegroundColor(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text")))
		.SetBackgroundColor(FSlateColor(FLinearColor::White));

	// Only the note itself takes the mouse; the rest of the screen stays the game's.
	SetVisibility(EVisibility::SelfHitTestInvisible);
	ChildSlot
	.HAlign(HAlign_Center)
	.VAlign(VAlign_Top)
	.Padding(FMargin(0.f, 64.f, 0.f, 0.f))
	[
		SNew(SBorder)
		.BorderImage(FPlaytestFeedbackStyle::Brush("PF.Panel"))
		.Padding(FMargin(16.f, 12.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 8.f)
			[
				SNew(STextBlock)
				.Text(Prompt)
				.Font(FPlaytestFeedbackStyle::Font("PF.Text.Small"))
				.ColorAndOpacity(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text.Muted")))
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SBox)
				.WidthOverride(760.f)
				[
					SAssignNew(Field, SEditableTextBox)
					.Style(&FieldStyle)
					.HintText(LOCTEXT("NoteHint", "What felt wrong or right?"))
					.MaximumLength(MaxChars)
					.SelectAllTextWhenFocused(false)
					.ClearKeyboardFocusOnCommit(false)
					.OnTextCommitted_Lambda([this](const FText& Text, ETextCommit::Type How)
					{
						// Enter keeps the note, Escape (OnCleared) saves without it, a lost focus keeps the typed text.
						const FString Note = How == ETextCommit::OnCleared ? FString() : PlaytestReport::ClampMessage(Text.ToString(), MaxChars);
						OnCommit.ExecuteIfBound(Note);
					})
				]
			]
		]
	];
}

void SPlaytestQuickNote::FocusField()
{
	FocusFrames = 10;
	if (Field.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocus(Field, EFocusCause::SetDirectly);
	}
}

FString SPlaytestQuickNote::GetText() const
{
	return Field.IsValid() ? Field->GetText().ToString() : FString();
}

void SPlaytestQuickNote::SetText(const FString& Text)
{
	if (Field.IsValid())
	{
		Field->SetText(FText::FromString(PlaytestReport::ClampMessage(Text, MaxChars)));
	}
}

void SPlaytestQuickNote::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	if (FocusFrames > 0 && Field.IsValid())
	{
		--FocusFrames;
		if (Field->HasKeyboardFocus() || Field->HasFocusedDescendants())
		{
			FocusFrames = 0;
		}
		else if (FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().SetAllUserFocus(Field, EFocusCause::SetDirectly);
		}
	}
}

#undef LOCTEXT_NAMESPACE
