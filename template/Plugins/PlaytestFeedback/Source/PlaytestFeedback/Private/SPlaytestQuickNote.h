#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateTypes.h"
#include "Widgets/SCompoundWidget.h"

class SEditableTextBox;

/**
 * The quick note: one line at the top centre. Enter saves with the note, Escape (or B, through the input pre-processor)
 * saves without one, and losing focus saves the typed text, so the game never stays paused behind an unfocused field.
 * OnCommit may run re-entrantly (removing the widget moves focus, which commits again); the owner guards against that.
 */
class SPlaytestQuickNote : public SCompoundWidget
{
public:
	DECLARE_DELEGATE_OneParam(FOnCommitNote, const FString& /*Note*/);

	SLATE_BEGIN_ARGS(SPlaytestQuickNote) : _MaxChars(4000) {}
		SLATE_ARGUMENT(int32, MaxChars)
		SLATE_ARGUMENT(FText, Prompt)
		SLATE_EVENT(FOnCommitNote, OnCommit)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	/** Focuses the field (retried for a few frames until it has focus). */
	void FocusField();
	FString GetText() const;
	void SetText(const FString& Text);

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

private:
	TSharedPtr<SEditableTextBox> Field;
	FOnCommitNote OnCommit;
	FEditableTextBoxStyle FieldStyle;
	int32 MaxChars = 4000;
	int32 FocusFrames = 0;
};
