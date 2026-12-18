#include "PlaytestInputProcessor.h"
#include "PlaytestFeedbackSettings.h"
#include "PlaytestFeedbackSubsystem.h"

#include "Engine/Console.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Framework/Commands/InputChord.h"
#include "Input/Events.h"
#include "Widgets/SViewport.h"
#include "Widgets/SWidget.h"

FPlaytestInputProcessor::FPlaytestInputProcessor(UPlaytestFeedbackSubsystem* InOwner)
	: Owner(InOwner)
{
}

bool FPlaytestInputProcessor::IsTextField(const TSharedPtr<SWidget>& Widget)
{
	return Widget.IsValid() && Widget->GetType().ToString().Contains(TEXT("EditableText"));
}

bool FPlaytestInputProcessor::MatchesChord(const FInputChord& Chord, const FKeyEvent& InKeyEvent)
{
	return Chord.Key.IsValid()
		&& InKeyEvent.GetKey() == Chord.Key
		&& (Chord.bCtrl != 0) == InKeyEvent.IsControlDown()
		&& (Chord.bShift != 0) == InKeyEvent.IsShiftDown()
		&& (Chord.bAlt != 0) == InKeyEvent.IsAltDown()
		&& (Chord.bCmd != 0) == InKeyEvent.IsCommandDown();
}

bool FPlaytestInputProcessor::IsConsoleOpen() const
{
	const UPlaytestFeedbackSubsystem* Feedback = Owner.Get();
	const UGameInstance* GI = Feedback ? Feedback->GetGameInstance() : nullptr;
	const UGameViewportClient* VC = GI ? GI->GetGameViewportClient() : nullptr;
	return VC && VC->ViewportConsole && VC->ViewportConsole->ConsoleState != NAME_None;
}

bool FPlaytestInputProcessor::IsGameFocused(FSlateApplication& SlateApp) const
{
	// In the editor (PIE) only when the game viewport (or a widget on it) has the keyboard, not another editor panel.
	if (!GIsEditor)
	{
		return true;
	}
	const UPlaytestFeedbackSubsystem* Feedback = Owner.Get();
	const UGameInstance* GI = Feedback ? Feedback->GetGameInstance() : nullptr;
	const UGameViewportClient* VC = GI ? GI->GetGameViewportClient() : nullptr;
	const TSharedPtr<SViewport> Viewport = VC ? VC->GetGameViewportWidget() : nullptr;
	if (!Viewport.IsValid())
	{
		return false;
	}
	for (TSharedPtr<SWidget> W = SlateApp.GetKeyboardFocusedWidget(); W.IsValid(); W = W->GetParentWidget())
	{
		if (W == Viewport)
		{
			return true;
		}
	}
	return false;
}

bool FPlaytestInputProcessor::HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent)
{
	UPlaytestFeedbackSubsystem* Feedback = Owner.Get();
	if (!Feedback || !UPlaytestFeedbackSubsystem::IsEnabled())
	{
		return false;
	}
	const FKey Key = InKeyEvent.GetKey();
	const bool bTextField = IsTextField(SlateApp.GetKeyboardFocusedWidget());
	if (Key.IsGamepadKey())
	{
		HeldGamepadKeys.Add(Key);
	}
	if (!InKeyEvent.IsRepeat() && !Feedback->IsOpen() && !Feedback->IsCapturing())
	{
		Feedback->RecordPress(Key, bTextField);
	}

	if (Feedback->IsDialogOpen())
	{
		if (IsConsoleOpen())
		{
			return false;
		}
		if (Key == EKeys::Escape)
		{
			Feedback->Cancel();
			return true;
		}
		if (Key == EKeys::Gamepad_FaceButton_Right)
		{
			Feedback->HandleDialogBack();
			return true;
		}
		if ((Key == EKeys::Enter && InKeyEvent.IsControlDown()) || Key == EKeys::Gamepad_Special_Right)
		{
			Feedback->SendDialog();
			return true;
		}
		return false; // Slate navigation and the focused widget
	}
	if (Feedback->IsQuickNoteOpen())
	{
		if (!IsConsoleOpen() && (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right))
		{
			Feedback->CommitQuickNote(FString());
			return true;
		}
		return false;
	}

	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();
	const bool bOpenKey = MatchesChord(Settings->OpenChord, InKeyEvent);
	const bool bNoteKey = MatchesChord(Settings->BookmarkChord, InKeyEvent);
	const bool bPadChord = Settings->OpenGamepadChord.IsSet() && Key == Settings->OpenGamepadChord.Press
		&& HeldGamepadKeys.Contains(Settings->OpenGamepadChord.Hold);
	if (!bOpenKey && !bNoteKey && !bPadChord)
	{
		return false;
	}
	if (Feedback->IsCapturing())
	{
		return true; // the dialog is about to open
	}
	if (InKeyEvent.IsRepeat() || bTextField || IsConsoleOpen() || !IsGameFocused(SlateApp))
	{
		return false;
	}
	if (bNoteKey && !bOpenKey)
	{
		return Feedback->RequestBookmark(EPlaytestFeedbackSource::Bookmark);
	}
	return Feedback->RequestFeedback(EPlaytestFeedbackSource::Hotkey);
}

bool FPlaytestInputProcessor::HandleKeyUpEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent)
{
	HeldGamepadKeys.Remove(InKeyEvent.GetKey());
	return false;
}

bool FPlaytestInputProcessor::HandleMouseButtonDownEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent)
{
	UPlaytestFeedbackSubsystem* Feedback = Owner.Get();
	if (Feedback && UPlaytestFeedbackSubsystem::IsEnabled() && !Feedback->IsOpen() && !Feedback->IsCapturing())
	{
		Feedback->RecordPress(MouseEvent.GetEffectingButton(), IsTextField(SlateApp.GetKeyboardFocusedWidget()));
	}
	return false;
}
