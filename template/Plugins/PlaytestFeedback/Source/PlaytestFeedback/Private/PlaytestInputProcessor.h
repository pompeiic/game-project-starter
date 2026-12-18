#pragma once

#include "CoreMinimal.h"
#include "Framework/Application/IInputProcessor.h"
#include "InputCoreTypes.h"

class UPlaytestFeedbackSubsystem;
class SWidget;
struct FInputChord;

/**
 * Slate input pre-processor (above every game and UI layer):
 *  - records key and button presses into the subsystem's input ring, not while a text field has keyboard focus;
 *  - opens the dialog / quick note on the configured chords, unless a text field has focus, the console is open, or the
 *    dialog is open or a capture runs;
 *  - while the dialog is open: Escape and B cancel (in the message box the first B only leaves the box), Ctrl+Enter and
 *    Menu send; everything else goes on to Slate navigation. While the quick note is open: Escape and B save without text.
 */
class FPlaytestInputProcessor : public IInputProcessor
{
public:
	explicit FPlaytestInputProcessor(UPlaytestFeedbackSubsystem* InOwner);

	virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override;
	virtual bool HandleKeyUpEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override;
	virtual bool HandleMouseButtonDownEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override;
	virtual const TCHAR* GetDebugName() const override { return TEXT("PlaytestFeedback"); }

	/** SEditableText, SMultiLineEditableText and their boxes (UMG text boxes wrap them too). */
	static bool IsTextField(const TSharedPtr<SWidget>& Widget);
	/** Key equals the chord's key and the modifier state matches exactly. */
	static bool MatchesChord(const FInputChord& Chord, const FKeyEvent& InKeyEvent);

private:
	bool IsConsoleOpen() const;
	bool IsGameFocused(FSlateApplication& SlateApp) const;

	TWeakObjectPtr<UPlaytestFeedbackSubsystem> Owner;
	/** Controller buttons held now (for the two-button chord). */
	TSet<FKey> HeldGamepadKeys;
};
