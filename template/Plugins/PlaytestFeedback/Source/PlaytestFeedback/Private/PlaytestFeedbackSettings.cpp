#include "PlaytestFeedbackSettings.h"

#define LOCTEXT_NAMESPACE "PlaytestFeedback"

UPlaytestFeedbackSettings::UPlaytestFeedbackSettings()
{
	ResetToDefaults();
}

void UPlaytestFeedbackSettings::ResetToDefaults()
{
	bEnabled = true;
	bEnableInShipping = false;
	OpenChord = FInputChord(EKeys::F8);
	BookmarkChord = FInputChord();
	OpenGamepadChord = FPlaytestGamepadChord();

	Categories = {
		FPlaytestChoiceDef(TEXT("bug"), LOCTEXT("CategoryBug", "Bug")),
		FPlaytestChoiceDef(TEXT("balance"), LOCTEXT("CategoryBalance", "Balance")),
		FPlaytestChoiceDef(TEXT("ux"), LOCTEXT("CategoryUx", "UX")),
		FPlaytestChoiceDef(TEXT("other"), LOCTEXT("CategoryOther", "Other")),
	};
	Severities = {
		FPlaytestChoiceDef(TEXT("blocker"), LOCTEXT("SeverityBlocker", "Blocker")),
		FPlaytestChoiceDef(TEXT("major"), LOCTEXT("SeverityMajor", "Major")),
		FPlaytestChoiceDef(TEXT("minor"), LOCTEXT("SeverityMinor", "Minor")),
		FPlaytestChoiceDef(TEXT("note"), LOCTEXT("SeverityNote", "Note")),
	};
	QuickTags = {
		FPlaytestChoiceDef(TEXT("hard_to_read"), LOCTEXT("TagRead", "Hard to read")),
		FPlaytestChoiceDef(TEXT("felt_unresponsive"), LOCTEXT("TagUnresponsive", "Felt unresponsive")),
		FPlaytestChoiceDef(TEXT("unclear_goal"), LOCTEXT("TagGoal", "Unclear goal")),
		FPlaytestChoiceDef(TEXT("visual_glitch"), LOCTEXT("TagGlitch", "Visual glitch")),
		FPlaytestChoiceDef(TEXT("slow_hitch"), LOCTEXT("TagHitch", "Slow / hitch")),
	};
	HintSelectLabel = LOCTEXT("HintSelect", "A Select");
	HintBackLabel = LOCTEXT("HintBack", "B Back");
	HintSendLabel = LOCTEXT("HintSend", "Menu Send");

	MaxMessageChars = 4000;
	LogTailLines = 1500;
	RingSeconds = 30.f;
	RingCapacity = 4000;
	RingCategories.Reset();
	RingPrefixes.Reset();
	InputRingSize = 32;
	MaxLocalReports = 50;
	ReportSubdir = TEXT("Playtest/Feedback");
	bPauseWhileOpen = true;
	bCaptureCleanShot = true;
	CaptureSettleFrames = 2;
	CaptureTimeoutSeconds = 2.f;
	DialogZOrder = 220;
}

#undef LOCTEXT_NAMESPACE
