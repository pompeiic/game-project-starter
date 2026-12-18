#include "SPlaytestFeedbackDialog.h"
#include "PlaytestFeedbackStyle.h"
#include "PlaytestReport.h"

#include "Brushes/SlateDynamicImageBrush.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/NavigationReply.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateBrush.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SCheckBox.h"
#include "Widgets/Input/SMultiLineEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "PlaytestFeedback"

namespace
{
	constexpr float DialogPanelWidth = 1060.f;
	constexpr float ThumbWidth = 420.f;
	constexpr float ThumbHeight = 236.f;
	constexpr float MessageHeight = 112.f;

	bool IsAccept(const FKeyEvent& InKeyEvent)
	{
		return FSlateApplication::IsInitialized()
			&& FSlateApplication::Get().GetNavigationActionFromKey(InKeyEvent) == EUINavigationAction::Accept;
	}

	void FocusWidget(const TSharedPtr<SWidget>& Widget, EFocusCause Cause = EFocusCause::Navigation)
	{
		if (Widget.IsValid() && FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().SetAllUserFocus(Widget, Cause);
		}
	}

	bool HasFocus(const TSharedPtr<SWidget>& Widget)
	{
		return Widget.IsValid() && (Widget->HasAnyUserFocus().IsSet() || Widget->HasFocusedDescendants());
	}
}

// --- Segmented row: one focus stop, d-pad left / right (or a click) picks the choice ------------------------------------

class SPlaytestSegmentRow : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPlaytestSegmentRow) : _InitialIndex(0) {}
		SLATE_ARGUMENT(TArray<FPlaytestChoiceDef>, Choices)
		SLATE_ARGUMENT(int32, InitialIndex)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs)
	{
		Choices = InArgs._Choices;
		Index = Choices.IsEmpty() ? INDEX_NONE : FMath::Clamp(InArgs._InitialIndex, 0, Choices.Num() - 1);
		TSharedRef<SHorizontalBox> Box = SNew(SHorizontalBox);
		for (int32 I = 0; I < Choices.Num(); ++I)
		{
			Box->AddSlot().AutoWidth().Padding(0.f, 0.f, 8.f, 0.f)
			[
				SNew(SBorder)
				.Padding(FMargin(18.f, 8.f))
				.BorderImage_Lambda([this, I]()
				{
					return I == Index ? FPlaytestFeedbackStyle::Brush("PF.Chip.Selected") : FPlaytestFeedbackStyle::Brush("PF.Chip");
				})
				.OnMouseButtonDown_Lambda([this, I](const FGeometry&, const FPointerEvent&)
				{
					Select(I);
					FocusWidget(AsShared(), EFocusCause::Mouse);
					return FReply::Handled();
				})
				[
					SNew(STextBlock)
					.Text(Choices[I].Label.IsEmpty() ? FText::FromName(Choices[I].Id) : Choices[I].Label)
					.Font(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
					.ColorAndOpacity_Lambda([this, I]()
					{
						return FSlateColor(I == Index ? FPlaytestFeedbackStyle::Color("PF.Text.OnAccent") : FPlaytestFeedbackStyle::Color("PF.Text"));
					})
				]
			];
		}
		ChildSlot
		[
			SNew(SBorder)
			.Padding(FMargin(6.f))
			.BorderImage_Lambda([this]()
			{
				return HasAnyUserFocus().IsSet() ? FPlaytestFeedbackStyle::Brush("PF.Row.Focused") : FPlaytestFeedbackStyle::Brush("PF.Row");
			})
			[
				Box
			]
		];
	}

	virtual bool SupportsKeyboardFocus() const override { return true; }

	virtual FNavigationReply OnNavigation(const FGeometry& MyGeometry, const FNavigationEvent& InNavigationEvent) override
	{
		const EUINavigation Nav = InNavigationEvent.GetNavigationType();
		if (Nav == EUINavigation::Left || Nav == EUINavigation::Right)
		{
			if (Choices.Num() > 0)
			{
				Select(FMath::Clamp(Index + (Nav == EUINavigation::Right ? 1 : -1), 0, Choices.Num() - 1));
			}
			return FNavigationReply::Stop();
		}
		return SCompoundWidget::OnNavigation(MyGeometry, InNavigationEvent);
	}

	void Select(int32 NewIndex)
	{
		if (Choices.IsValidIndex(NewIndex))
		{
			Index = NewIndex;
		}
	}

	int32 GetIndex() const { return Index; }
	FName GetId() const { return Choices.IsValidIndex(Index) ? Choices[Index].Id : NAME_None; }

private:
	TArray<FPlaytestChoiceDef> Choices;
	int32 Index = INDEX_NONE;
};

// --- Message box: one focus stop; A opens the on-screen keyboard (when the game binds one) or the text box -------------

class SPlaytestMessageField : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPlaytestMessageField) : _MaxChars(4000) {}
		SLATE_ARGUMENT(int32, MaxChars)
		SLATE_ARGUMENT(FText, Hint)
		SLATE_ARGUMENT(FPlaytestVirtualKeyboard, VirtualKeyboard)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs)
	{
		MaxChars = FMath::Max(1, InArgs._MaxChars);
		Hint = InArgs._Hint;
		VirtualKeyboard = InArgs._VirtualKeyboard;

		TextStyle = FCoreStyle::Get().GetWidgetStyle<FEditableTextBoxStyle>("NormalEditableTextBox");
		TextStyle.SetBackgroundImageNormal(*FPlaytestFeedbackStyle::Brush("PF.Field"))
			.SetBackgroundImageHovered(*FPlaytestFeedbackStyle::Brush("PF.Field"))
			.SetBackgroundImageFocused(*FPlaytestFeedbackStyle::Brush("PF.Field.Focused"))
			.SetBackgroundImageReadOnly(*FPlaytestFeedbackStyle::Brush("PF.Field"))
			.SetPadding(FMargin(12.f, 8.f))
			.SetFont(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
			.SetForegroundColor(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text")))
			.SetFocusedForegroundColor(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text")))
			.SetBackgroundColor(FSlateColor(FLinearColor::White));

		ChildSlot
		[
			SNew(SBox)
			.HeightOverride(MessageHeight)
			[
				SAssignNew(Switcher, SWidgetSwitcher)
				.WidgetIndex(0)
				+ SWidgetSwitcher::Slot()
				[
					SNew(SBorder)
					.Padding(FMargin(12.f, 8.f))
					.BorderImage_Lambda([this]()
					{
						return HasAnyUserFocus().IsSet() ? FPlaytestFeedbackStyle::Brush("PF.Field.Focused") : FPlaytestFeedbackStyle::Brush("PF.Field");
					})
					[
						SNew(STextBlock)
						.AutoWrapText(true)
						.Font(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
						.Text_Lambda([this]()
						{
							const FText Current = Box.IsValid() ? Box->GetText() : FText::GetEmpty();
							return Current.IsEmpty() ? Hint : Current;
						})
						.ColorAndOpacity_Lambda([this]()
						{
							const bool bEmpty = !Box.IsValid() || Box->GetText().IsEmpty();
							return FSlateColor(bEmpty ? FPlaytestFeedbackStyle::Color("PF.Text.Muted") : FPlaytestFeedbackStyle::Color("PF.Text"));
						})
					]
				]
				+ SWidgetSwitcher::Slot()
				[
					SAssignNew(Box, SMultiLineEditableTextBox)
					.Style(&TextStyle)
					.HintText(Hint)
					.AutoWrapText(true)
					.MaximumLength(MaxChars)
					.AllowContextMenu(true)
					.OnTextCommitted_Lambda([this](const FText&, ETextCommit::Type How)
					{
						if (How == ETextCommit::OnUserMovedFocus)
						{
							bLeaveBox = true; // switched back on the next tick (not inside the focus change)
						}
					})
				]
			]
		];
	}

	virtual bool SupportsKeyboardFocus() const override { return true; }

	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override
	{
		if (!IsEditing() && IsAccept(InKeyEvent))
		{
			Activate();
			return FReply::Handled();
		}
		return SCompoundWidget::OnKeyDown(MyGeometry, InKeyEvent);
	}

	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override
	{
		if (!IsEditing())
		{
			Activate();
			return FReply::Handled();
		}
		return SCompoundWidget::OnMouseButtonDown(MyGeometry, MouseEvent);
	}

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override
	{
		SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
		if (bLeaveBox)
		{
			bLeaveBox = false;
			if (IsEditing() && Box.IsValid() && !Box->HasAnyUserFocus().IsSet())
			{
				Switcher->SetActiveWidgetIndex(0);
			}
		}
		if (FocusBoxFrames > 0 && Box.IsValid())
		{
			--FocusBoxFrames;
			if (!Box->HasAnyUserFocus().IsSet())
			{
				FocusWidget(Box, EFocusCause::SetDirectly);
			}
			else
			{
				FocusBoxFrames = 0;
			}
		}
	}

	void Activate()
	{
		if (VirtualKeyboard.IsBound())
		{
			TWeakPtr<SPlaytestMessageField> Weak = StaticCastSharedRef<SPlaytestMessageField>(AsShared());
			const bool bShown = VirtualKeyboard.Execute(Hint.ToString(), [Weak](const FString& Text)
			{
				if (TSharedPtr<SPlaytestMessageField> Self = Weak.Pin())
				{
					Self->SetText(Text);
				}
			});
			if (bShown)
			{
				return;
			}
		}
		Switcher->SetActiveWidgetIndex(1);
		FocusBoxFrames = 5; // the box becomes visible this frame; focus it once it can take focus
		FocusWidget(Box, EFocusCause::SetDirectly);
	}

	bool IsEditing() const { return Switcher.IsValid() && Switcher->GetActiveWidgetIndex() == 1; }

	void StopEditing()
	{
		FocusBoxFrames = 0;
		if (Switcher.IsValid())
		{
			Switcher->SetActiveWidgetIndex(0);
		}
		FocusWidget(AsShared());
	}

	void SetText(const FString& Text)
	{
		if (Box.IsValid())
		{
			Box->SetText(FText::FromString(PlaytestReport::ClampMessage(Text, MaxChars)));
		}
	}

	FString GetText() const
	{
		return Box.IsValid() ? PlaytestReport::ClampMessage(Box->GetText().ToString(), MaxChars) : FString();
	}

	bool OwnsFocus() const
	{
		return HasAnyUserFocus().IsSet() || HasFocusedDescendants();
	}

private:
	int32 MaxChars = 4000;
	FText Hint;
	FPlaytestVirtualKeyboard VirtualKeyboard;
	FEditableTextBoxStyle TextStyle;
	TSharedPtr<SWidgetSwitcher> Switcher;
	TSharedPtr<SMultiLineEditableTextBox> Box;
	bool bLeaveBox = false;
	int32 FocusBoxFrames = 0;
};

// --- Dialog -------------------------------------------------------------------------------------------------------------

namespace
{
	/** Nearest-neighbour thumbnail as BGRA bytes (FSlateDynamicImageBrush::CreateWithImageData). */
	TSharedPtr<FSlateDynamicImageBrush> MakeThumbnailBrush(const TArray<FColor>& Pixels, FIntPoint Size)
	{
		if (Size.X <= 0 || Size.Y <= 0 || Pixels.Num() != Size.X * Size.Y)
		{
			return nullptr;
		}
		const int32 W = FMath::Min(Size.X, 480);
		const int32 H = FMath::Max(1, FMath::Min(Size.Y, (int32)((int64)W * Size.Y / Size.X)));
		TArray<uint8> Bytes;
		Bytes.SetNumUninitialized(W * H * 4);
		for (int32 Y = 0; Y < H; ++Y)
		{
			const int32 SrcY = FMath::Min(Size.Y - 1, (int32)((int64)Y * Size.Y / H));
			for (int32 X = 0; X < W; ++X)
			{
				const int32 SrcX = FMath::Min(Size.X - 1, (int32)((int64)X * Size.X / W));
				const FColor& C = Pixels[SrcY * Size.X + SrcX];
				uint8* Out = &Bytes[(Y * W + X) * 4];
				Out[0] = C.B;
				Out[1] = C.G;
				Out[2] = C.R;
				Out[3] = 255;
			}
		}
		static int32 Counter = 0;
		const FName Name(*FString::Printf(TEXT("PlaytestFeedbackThumb_%d"), ++Counter));
		return FSlateDynamicImageBrush::CreateWithImageData(Name, FVector2f((float)W, (float)H), Bytes);
	}
}

void SPlaytestFeedbackDialog::Construct(const FArguments& InArgs)
{
	Categories = InArgs._Categories;
	Severities = InArgs._Severities;
	QuickTags = InArgs._QuickTags;
	TagOn.Init(false, QuickTags.Num());
	MaxMessageChars = FMath::Max(1, InArgs._MaxMessageChars);
	OnSend = InArgs._OnSend;
	OnCancel = InArgs._OnCancel;

	int32 SeverityIndex = Severities.Num() - 1;
	for (int32 I = 0; I < Severities.Num(); ++I)
	{
		if (Severities[I].Id == InArgs._InitialSeverity)
		{
			SeverityIndex = I;
		}
	}

	const FSlateBrush& Chip = *FPlaytestFeedbackStyle::Brush("PF.Chip");
	const FSlateBrush& ChipHovered = *FPlaytestFeedbackStyle::Brush("PF.Chip.Hovered");
	const FSlateBrush& ChipSelected = *FPlaytestFeedbackStyle::Brush("PF.Chip.Selected");
	ChipStyle = FCheckBoxStyle()
		.SetCheckBoxType(ESlateCheckBoxType::ToggleButton)
		.SetUncheckedImage(Chip).SetUncheckedHoveredImage(ChipHovered).SetUncheckedPressedImage(ChipHovered)
		.SetCheckedImage(ChipSelected).SetCheckedHoveredImage(ChipSelected).SetCheckedPressedImage(ChipSelected)
		.SetPadding(FMargin(16.f, 8.f));
	ButtonStyle = FButtonStyle()
		.SetNormal(*FPlaytestFeedbackStyle::Brush("PF.Button"))
		.SetHovered(*FPlaytestFeedbackStyle::Brush("PF.Button.Hovered"))
		.SetPressed(*FPlaytestFeedbackStyle::Brush("PF.Button.Pressed"))
		.SetDisabled(*FPlaytestFeedbackStyle::Brush("PF.Button"))
		.SetNormalPadding(FMargin(28.f, 10.f))
		.SetPressedPadding(FMargin(28.f, 11.f, 28.f, 9.f));
	PrimaryStyle = FButtonStyle(ButtonStyle)
		.SetNormal(*FPlaytestFeedbackStyle::Brush("PF.Button.Primary"))
		.SetHovered(*FPlaytestFeedbackStyle::Brush("PF.Button.Primary.Hovered"))
		.SetPressed(*FPlaytestFeedbackStyle::Brush("PF.Button.Pressed"));

	bHasShot = InArgs._ShotPixels && InArgs._ShotSize.X > 0;
	bHasClean = InArgs._CleanPixels && InArgs._CleanSize.X > 0;
	bIncludeShot = bHasShot;
	bIncludeClean = bHasClean;

	TSharedRef<SWrapBox> Tags = SNew(SWrapBox).UseAllottedSize(true).InnerSlotPadding(FVector2D(8.f, 8.f));
	for (int32 I = 0; I < QuickTags.Num(); ++I)
	{
		const FText Label = QuickTags[I].Label.IsEmpty() ? FText::FromName(QuickTags[I].Id) : QuickTags[I].Label;
		TSharedRef<SCheckBox> Check = SNew(SCheckBox)
			.Style(&ChipStyle)
			.IsChecked_Lambda([this, I]() { return TagOn[I] ? ECheckBoxState::Checked : ECheckBoxState::Unchecked; })
			.OnCheckStateChanged_Lambda([this, I](ECheckBoxState State) { TagOn[I] = State == ECheckBoxState::Checked; })
			[
				SNew(STextBlock)
				.Text(Label)
				.Font(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
				.ColorAndOpacity_Lambda([this, I]()
				{
					return FSlateColor(TagOn[I] ? FPlaytestFeedbackStyle::Color("PF.Text.OnAccent") : FPlaytestFeedbackStyle::Color("PF.Text"));
				})
			];
		Focusables.Add({ Check, FName(TEXT("tags")) });
		Tags->AddSlot()[MakeFocusRing(Check)];
	}

	const FText MessageHint = LOCTEXT("MessageHint", "Optional. What happened, what did you expect?");
	SAssignNew(MessageField, SPlaytestMessageField)
		.MaxChars(MaxMessageChars)
		.Hint(MessageHint)
		.VirtualKeyboard(InArgs._VirtualKeyboard);
	SAssignNew(CategoryRow, SPlaytestSegmentRow).Choices(Categories).InitialIndex(0);
	SAssignNew(SeverityRow, SPlaytestSegmentRow).Choices(Severities).InitialIndex(SeverityIndex);
	Focusables.Add({ CategoryRow, FName(TEXT("category")) });
	Focusables.Add({ SeverityRow, FName(TEXT("severity")) });
	Focusables.Add({ MessageField, FName(TEXT("message")) });

	TSharedRef<SWidget> ShotThumb = MakeThumbnail(false, InArgs._ShotPixels, InArgs._ShotSize);
	TSharedRef<SWidget> CleanThumb = MakeThumbnail(true, InArgs._CleanPixels, InArgs._CleanSize);
	TSharedRef<SWidget> LogToggle = MakeToggle(bLog, LOCTEXT("AttachLog", "Log"), true, TEXT("log"));
	TSharedRef<SWidget> ContextToggle = MakeToggle(bContext, LOCTEXT("AttachContext", "Game context"), true, TEXT("context"));
	TSharedRef<SWidget> CancelButton = MakeButton(LOCTEXT("Cancel", "Cancel"), false,
		FSimpleDelegate::CreateLambda([this]() { OnCancel.ExecuteIfBound(); }), TEXT("cancel"));
	TSharedRef<SWidget> SendButton = MakeButton(LOCTEXT("Send", "Send"), true,
		FSimpleDelegate::CreateLambda([this]() { OnSend.ExecuteIfBound(); }), TEXT("send"));

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FPlaytestFeedbackStyle::Brush("PF.Backdrop"))
		.Padding(0.f)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SBox)
			.WidthOverride(DialogPanelWidth)
			[
				SNew(SBorder)
				.BorderImage(FPlaytestFeedbackStyle::Brush("PF.Panel"))
				.Padding(FMargin(32.f, 24.f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 14.f)
					[
						SNew(STextBlock)
						.Text(LOCTEXT("Title", "Send feedback"))
						.Font(FPlaytestFeedbackStyle::Font("PF.Text.Title"))
						.ColorAndOpacity(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text")))
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 12.f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f).Padding(0.f, 0.f, 12.f, 0.f)[ShotThumb]
						+ SHorizontalBox::Slot().FillWidth(1.f)[CleanThumb]
					]
					+ SVerticalBox::Slot().AutoHeight()[MakeLabel(LOCTEXT("Category", "Category"))]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 8.f)[CategoryRow.ToSharedRef()]
					+ SVerticalBox::Slot().AutoHeight()[MakeLabel(LOCTEXT("Severity", "Severity"))]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 8.f)[SeverityRow.ToSharedRef()]
					+ SVerticalBox::Slot().AutoHeight()[MakeLabel(LOCTEXT("Tags", "Quick tags"))]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 8.f)[Tags]
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f)[MakeLabel(LOCTEXT("Message", "Message"))]
						+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)
						[
							SNew(STextBlock)
							.Font(FPlaytestFeedbackStyle::Font("PF.Text.Small"))
							.ColorAndOpacity(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text.Muted")))
							.Text_Lambda([this]()
							{
								const int32 Len = MessageField.IsValid() ? MessageField->GetText().Len() : 0;
								return FText::FromString(FString::Printf(TEXT("%d / %d"), Len, MaxMessageChars));
							})
						]
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 10.f)[MakeFocusRing(MessageField.ToSharedRef())]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 10.f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().AutoWidth().Padding(0.f, 0.f, 12.f, 0.f)[LogToggle]
						+ SHorizontalBox::Slot().AutoWidth()[ContextToggle]
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 14.f)
					[
						SNew(STextBlock)
						.Text(InArgs._DestinationText)
						.Font(FPlaytestFeedbackStyle::Font("PF.Text.Small"))
						.ColorAndOpacity(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text.Muted")))
						.AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
						[
							SNew(STextBlock)
							.Text(InArgs._FooterText)
							.Font(FPlaytestFeedbackStyle::Font("PF.Text.Small"))
							.ColorAndOpacity(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text.Muted")))
							.AutoWrapText(true)
						]
						+ SHorizontalBox::Slot().AutoWidth().Padding(12.f, 0.f, 12.f, 0.f)[CancelButton]
						+ SHorizontalBox::Slot().AutoWidth()[SendButton]
					]
				]
			]
		]
	];
}

SPlaytestFeedbackDialog::~SPlaytestFeedbackDialog()
{
	if (ShotBrush.IsValid())
	{
		ShotBrush->ReleaseResource();
	}
	if (CleanBrush.IsValid())
	{
		CleanBrush->ReleaseResource();
	}
}

TSharedRef<SWidget> SPlaytestFeedbackDialog::MakeLabel(const FText& Text)
{
	return SNew(STextBlock)
		.Text(Text)
		.Font(FPlaytestFeedbackStyle::Font("PF.Text.Label"))
		.ColorAndOpacity(FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text.Muted")));
}

TSharedRef<SWidget> SPlaytestFeedbackDialog::MakeFocusRing(const TSharedRef<SWidget>& Inner)
{
	TWeakPtr<SWidget> Weak = Inner;
	return SNew(SBorder)
		.Padding(FMargin(4.f))
		.BorderImage_Lambda([Weak]()
		{
			const TSharedPtr<SWidget> Pinned = Weak.Pin();
			return Pinned.IsValid() && Pinned->HasAnyUserFocus().IsSet()
				? FPlaytestFeedbackStyle::Brush("PF.Row.Focused") : FPlaytestFeedbackStyle::Brush("PF.Row");
		})
		[
			Inner
		];
}

TSharedRef<SWidget> SPlaytestFeedbackDialog::MakeThumbnail(bool bClean, const TArray<FColor>* Pixels, FIntPoint Size)
{
	TSharedPtr<FSlateDynamicImageBrush>& Brush = bClean ? CleanBrush : ShotBrush;
	if (Pixels)
	{
		Brush = MakeThumbnailBrush(*Pixels, Size);
	}
	const bool bHas = bClean ? bHasClean : bHasShot;
	bool& bInclude = bClean ? bIncludeClean : bIncludeShot;
	const FSlateBrush* Image = Brush.IsValid() ? static_cast<const FSlateBrush*>(Brush.Get()) : FPlaytestFeedbackStyle::Brush("PF.Thumb.Empty");
	const FText Caption = bClean ? LOCTEXT("CleanShot", "Without HUD") : LOCTEXT("Shot", "With HUD");

	TSharedRef<SWidget> Picture = SNew(SBox)
		.WidthOverride(ThumbWidth)
		.HeightOverride(ThumbHeight)
		[
			SNew(SImage)
			.Image(Image)
			.ColorAndOpacity_Lambda([&bInclude]() { return FSlateColor(FLinearColor(1.f, 1.f, 1.f, bInclude ? 1.f : 0.35f)); })
		];

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Picture]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 6.f, 0.f, 0.f)
		[
			MakeToggle(bInclude, bHas
				? FText::Format(LOCTEXT("IncludeShot", "Include: {0}"), Caption)
				: FText::Format(LOCTEXT("NoShot", "{0}: not captured"), Caption),
				bHas, bClean ? FName(TEXT("clean")) : FName(TEXT("shot")))
		];
}

TSharedRef<SWidget> SPlaytestFeedbackDialog::MakeToggle(bool& bValue, const FText& Label, bool bEnabled, FName RowName)
{
	bool* Value = &bValue;
	TSharedRef<SCheckBox> Check = SNew(SCheckBox)
		.Style(&ChipStyle)
		.IsEnabled(bEnabled)
		.IsFocusable(bEnabled)
		.IsChecked_Lambda([Value, bEnabled]() { return bEnabled && *Value ? ECheckBoxState::Checked : ECheckBoxState::Unchecked; })
		.OnCheckStateChanged_Lambda([Value](ECheckBoxState State) { *Value = State == ECheckBoxState::Checked; })
		[
			SNew(STextBlock)
			.Text(Label)
			.Font(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
			.ColorAndOpacity_Lambda([Value, bEnabled]()
			{
				if (!bEnabled)
				{
					return FSlateColor(FPlaytestFeedbackStyle::Color("PF.Text.Muted"));
				}
				return FSlateColor(*Value ? FPlaytestFeedbackStyle::Color("PF.Text.OnAccent") : FPlaytestFeedbackStyle::Color("PF.Text"));
			})
		];
	Focusables.Add({ Check, RowName });
	return MakeFocusRing(Check);
}

TSharedRef<SWidget> SPlaytestFeedbackDialog::MakeButton(const FText& Label, bool bPrimary, FSimpleDelegate OnClick, FName RowName)
{
	TSharedRef<SButton> Button = SNew(SButton)
		.ButtonStyle(bPrimary ? &PrimaryStyle : &ButtonStyle)
		.OnClicked_Lambda([OnClick]() { OnClick.ExecuteIfBound(); return FReply::Handled(); })
		[
			SNew(STextBlock)
			.Text(Label)
			.Font(FPlaytestFeedbackStyle::Font("PF.Text.Body"))
			.ColorAndOpacity(FSlateColor(bPrimary ? FPlaytestFeedbackStyle::Color("PF.Text.OnAccent") : FPlaytestFeedbackStyle::Color("PF.Text")))
		];
	Focusables.Add({ Button, RowName });
	return MakeFocusRing(Button);
}

FPlaytestFeedbackChoice SPlaytestFeedbackDialog::GetChoice() const
{
	FPlaytestFeedbackChoice Choice;
	Choice.Category = GetCategoryId();
	Choice.Severity = GetSeverityId();
	for (int32 I = 0; I < QuickTags.Num(); ++I)
	{
		if (TagOn[I])
		{
			Choice.Tags.Add(QuickTags[I].Id);
		}
	}
	Choice.Message = MessageField.IsValid() ? MessageField->GetText() : FString();
	Choice.bScreenshot = bHasShot && bIncludeShot;
	Choice.bCleanShot = bHasClean && bIncludeClean;
	Choice.bLog = bLog;
	Choice.bContext = bContext;
	return Choice;
}

void SPlaytestFeedbackDialog::SetMessage(const FString& Text)
{
	if (MessageField.IsValid())
	{
		MessageField->SetText(Text);
	}
}

FName SPlaytestFeedbackDialog::GetFocusedRow() const
{
	if (MessageField.IsValid() && MessageField->OwnsFocus())
	{
		return FName(TEXT("message"));
	}
	for (const TPair<TWeakPtr<SWidget>, FName>& Entry : Focusables)
	{
		if (HasFocus(Entry.Key.Pin()))
		{
			return Entry.Value;
		}
	}
	return NAME_None;
}

int32 SPlaytestFeedbackDialog::GetCategoryIndex() const
{
	return CategoryRow.IsValid() ? CategoryRow->GetIndex() : INDEX_NONE;
}

int32 SPlaytestFeedbackDialog::GetSeverityIndex() const
{
	return SeverityRow.IsValid() ? SeverityRow->GetIndex() : INDEX_NONE;
}

FName SPlaytestFeedbackDialog::GetCategoryId() const
{
	return CategoryRow.IsValid() ? CategoryRow->GetId() : NAME_None;
}

FName SPlaytestFeedbackDialog::GetSeverityId() const
{
	return SeverityRow.IsValid() ? SeverityRow->GetId() : NAME_None;
}

bool SPlaytestFeedbackDialog::IsEditingMessage() const
{
	return MessageField.IsValid() && MessageField->IsEditing();
}

void SPlaytestFeedbackDialog::StopEditingMessage()
{
	if (MessageField.IsValid())
	{
		MessageField->StopEditing();
	}
}

void SPlaytestFeedbackDialog::FocusInitial()
{
	InitialFocusFrames = 10;
	FocusWidget(CategoryRow);
}

void SPlaytestFeedbackDialog::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	// Added and focused in the same frame, before layout: keep asking for a few frames until the row has it.
	if (InitialFocusFrames > 0 && CategoryRow.IsValid())
	{
		--InitialFocusFrames;
		if (GetFocusedRow().IsNone())
		{
			FocusWidget(CategoryRow);
		}
		else
		{
			InitialFocusFrames = 0;
		}
	}
}

#undef LOCTEXT_NAMESPACE
