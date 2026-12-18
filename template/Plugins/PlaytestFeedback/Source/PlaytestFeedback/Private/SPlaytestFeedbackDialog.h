#pragma once

#include "CoreMinimal.h"
#include "PlaytestFeedbackSettings.h"
#include "PlaytestFeedbackTypes.h"
#include "Styling/SlateTypes.h"
#include "Widgets/SCompoundWidget.h"

class SPlaytestMessageField;
class SPlaytestSegmentRow;
struct FSlateDynamicImageBrush;

/**
 * The feedback dialog (plain Slate, added to the game viewport above HUD and menus). Controller first: every element is
 * reachable with the d-pad, A activates, the Category and Severity rows change with d-pad left / right while focused,
 * initial focus is the Category row. A full-screen dim behind it swallows the mouse. Escape / B / Menu / Ctrl+Enter are
 * handled by the subsystem's input pre-processor, so they work wherever focus is.
 */
class SPlaytestFeedbackDialog : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPlaytestFeedbackDialog)
		: _ShotPixels(nullptr)
		, _ShotSize(FIntPoint::ZeroValue)
		, _CleanPixels(nullptr)
		, _CleanSize(FIntPoint::ZeroValue)
		, _MaxMessageChars(4000)
	{}
		SLATE_ARGUMENT(TArray<FPlaytestChoiceDef>, Categories)
		SLATE_ARGUMENT(TArray<FPlaytestChoiceDef>, Severities)
		SLATE_ARGUMENT(TArray<FPlaytestChoiceDef>, QuickTags)
		SLATE_ARGUMENT(FName, InitialSeverity)
		/** The captures (only read during Construct, for the thumbnails). */
		SLATE_ARGUMENT(const TArray<FColor>*, ShotPixels)
		SLATE_ARGUMENT(FIntPoint, ShotSize)
		SLATE_ARGUMENT(const TArray<FColor>*, CleanPixels)
		SLATE_ARGUMENT(FIntPoint, CleanSize)
		SLATE_ARGUMENT(FText, DestinationText)
		SLATE_ARGUMENT(FText, FooterText)
		SLATE_ARGUMENT(int32, MaxMessageChars)
		SLATE_ARGUMENT(FPlaytestVirtualKeyboard, VirtualKeyboard)
		SLATE_EVENT(FSimpleDelegate, OnSend)
		SLATE_EVENT(FSimpleDelegate, OnCancel)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual ~SPlaytestFeedbackDialog() override;

	/** What the player picked and typed. */
	FPlaytestFeedbackChoice GetChoice() const;
	/** Pre-fills the message (showcase, tests). */
	void SetMessage(const FString& Text);

	/** category, severity, tags, message, shot, clean, log, context, send, cancel; None when nothing in the dialog has focus. */
	FName GetFocusedRow() const;
	int32 GetCategoryIndex() const;
	int32 GetSeverityIndex() const;
	FName GetCategoryId() const;
	FName GetSeverityId() const;

	bool IsEditingMessage() const;
	/** Leaves the message box and focuses its row (B while typing). */
	void StopEditingMessage();
	/** Puts focus on the Category row now. */
	void FocusInitial();

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	// Clicks and the wheel stop here (they would reach the game viewport behind the dialog).
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override { return FReply::Handled(); }
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override { return FReply::Handled(); }

private:
	TSharedRef<SWidget> MakeThumbnail(bool bClean, const TArray<FColor>* Pixels, FIntPoint Size);
	TSharedRef<SWidget> MakeToggle(bool& bValue, const FText& Label, bool bEnabled, FName RowName);
	TSharedRef<SWidget> MakeButton(const FText& Label, bool bPrimary, FSimpleDelegate OnClick, FName RowName);
	TSharedRef<SWidget> MakeFocusRing(const TSharedRef<SWidget>& Inner);
	TSharedRef<SWidget> MakeLabel(const FText& Text);

	TArray<FPlaytestChoiceDef> Categories;
	TArray<FPlaytestChoiceDef> Severities;
	TArray<FPlaytestChoiceDef> QuickTags;
	TArray<bool> TagOn;
	bool bHasShot = false;
	bool bHasClean = false;
	bool bIncludeShot = true;
	bool bIncludeClean = true;
	bool bLog = true;
	bool bContext = true;
	int32 MaxMessageChars = 4000;
	int32 InitialFocusFrames = 0;

	FSimpleDelegate OnSend;
	FSimpleDelegate OnCancel;
	TSharedPtr<SPlaytestSegmentRow> CategoryRow;
	TSharedPtr<SPlaytestSegmentRow> SeverityRow;
	TSharedPtr<SPlaytestMessageField> MessageField;
	/** Focusable elements and their names (GetFocusedRow). */
	TArray<TPair<TWeakPtr<SWidget>, FName>> Focusables;
	TSharedPtr<FSlateDynamicImageBrush> ShotBrush;
	TSharedPtr<FSlateDynamicImageBrush> CleanBrush;

	FCheckBoxStyle ChipStyle;
	FButtonStyle ButtonStyle;
	FButtonStyle PrimaryStyle;
};
