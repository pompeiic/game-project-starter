#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Framework/Commands/InputChord.h"
#include "InputCoreTypes.h"
#include "PlaytestFeedbackSettings.generated.h"

/** One choice in a segmented row or a quick-tag chip: a stable id written to the report and the label shown. */
USTRUCT(BlueprintType)
struct PLAYTESTFEEDBACK_API FPlaytestChoiceDef
{
	GENERATED_BODY()

	/** Written to report.json (lower-cased). Keep it short and stable; Studio Desk truncates category ids at 50 characters. */
	UPROPERTY(EditAnywhere, Config, Category = "Choice")
	FName Id;

	/** Shown in the dialog. */
	UPROPERTY(EditAnywhere, Config, Category = "Choice")
	FText Label;

	FPlaytestChoiceDef() = default;
	FPlaytestChoiceDef(FName InId, FText InLabel) : Id(InId), Label(MoveTemp(InLabel)) {}
};

/** Optional two-button controller chord: Press while Hold is held. Either key None disables it. */
USTRUCT(BlueprintType)
struct PLAYTESTFEEDBACK_API FPlaytestGamepadChord
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Config, Category = "Chord")
	FKey Hold;

	UPROPERTY(EditAnywhere, Config, Category = "Chord")
	FKey Press;

	bool IsSet() const { return Hold.IsValid() && Press.IsValid(); }
};

/**
 * Project settings for the in-game feedback tool ([/Script/PlaytestFeedback.PlaytestFeedbackSettings] in DefaultGame.ini).
 * Note: listing any element of an array setting in an ini (for example +Categories=...) replaces the whole default array,
 * so list every entry you want to keep.
 */
UCLASS(config = Game, defaultconfig, meta = (DisplayName = "Playtest Feedback"))
class PLAYTESTFEEDBACK_API UPlaytestFeedbackSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UPlaytestFeedbackSettings();

	/** Sets every field to the plugin default (the constructor calls this; tests use it on a fresh object). */
	void ResetToDefaults();

	virtual FName GetCategoryName() const override { return FName(TEXT("Plugins")); }

	/** Master switch (also the console variable PlaytestFeedback.Enabled). Off: no hotkey, dialog, rings or input recorder. */
	UPROPERTY(EditAnywhere, Config, Category = "General")
	bool bEnabled = true;

	/** Shipping builds create the subsystem (dialog, rings, hotkeys) only when this is true. */
	UPROPERTY(EditAnywhere, Config, Category = "General")
	bool bEnableInShipping = false;

	/** Opens the full dialog. */
	UPROPERTY(EditAnywhere, Config, Category = "Input")
	FInputChord OpenChord;

	/** Opens the quick note (one line, Enter saves). None = no key. */
	UPROPERTY(EditAnywhere, Config, Category = "Input")
	FInputChord BookmarkChord;

	/** Optional controller chord for the full dialog. Empty = reachable through the game's pause menu only. */
	UPROPERTY(EditAnywhere, Config, Category = "Input")
	FPlaytestGamepadChord OpenGamepadChord;

	UPROPERTY(EditAnywhere, Config, Category = "Choices")
	TArray<FPlaytestChoiceDef> Categories;

	UPROPERTY(EditAnywhere, Config, Category = "Choices")
	TArray<FPlaytestChoiceDef> Severities;

	/** Toggle chips in the dialog; their ids go to report.json "tags". */
	UPROPERTY(EditAnywhere, Config, Category = "Choices")
	TArray<FPlaytestChoiceDef> QuickTags;

	/** Key-hint footer labels, so a game can map them to its own glyph names. */
	UPROPERTY(EditAnywhere, Config, Category = "Choices")
	FText HintSelectLabel;

	UPROPERTY(EditAnywhere, Config, Category = "Choices")
	FText HintBackLabel;

	UPROPERTY(EditAnywhere, Config, Category = "Choices")
	FText HintSendLabel;

	UPROPERTY(EditAnywhere, Config, Category = "Report", meta = (ClampMin = "1"))
	int32 MaxMessageChars = 4000;

	UPROPERTY(EditAnywhere, Config, Category = "Report", meta = (ClampMin = "0"))
	int32 LogTailLines = 1500;

	/** Seconds of the log ring written to recent.log. */
	UPROPERTY(EditAnywhere, Config, Category = "Report", meta = (ClampMin = "0"))
	float RingSeconds = 30.f;

	UPROPERTY(EditAnywhere, Config, Category = "Report", meta = (ClampMin = "16"))
	int32 RingCapacity = 4000;

	/** Log categories kept in the ring. Warnings and errors of every category are always kept. */
	UPROPERTY(EditAnywhere, Config, Category = "Report")
	TArray<FName> RingCategories;

	/** When not empty, a line of a listed category is kept only when its text starts with one of these (case-insensitive). */
	UPROPERTY(EditAnywhere, Config, Category = "Report")
	TArray<FString> RingPrefixes;

	UPROPERTY(EditAnywhere, Config, Category = "Report", meta = (ClampMin = "0"))
	int32 InputRingSize = 32;

	/** Oldest zips (and their .png) beyond this are deleted after each report. */
	UPROPERTY(EditAnywhere, Config, Category = "Report", meta = (ClampMin = "1"))
	int32 MaxLocalReports = 50;

	/** Relative to the project's Saved folder. -PlaytestFeedbackDir=<absolute dir> on the command line overrides it. */
	UPROPERTY(EditAnywhere, Config, Category = "Report")
	FString ReportSubdir;

	UPROPERTY(EditAnywhere, Config, Category = "Capture")
	bool bPauseWhileOpen = true;

	/** Also capture a frame without Slate and with HUDs hidden (screenshot_clean.png). */
	UPROPERTY(EditAnywhere, Config, Category = "Capture")
	bool bCaptureCleanShot = true;

	/** Frames to wait after hiding game menus or HUDs before each capture. */
	UPROPERTY(EditAnywhere, Config, Category = "Capture", meta = (ClampMin = "0", ClampMax = "60"))
	int32 CaptureSettleFrames = 2;

	/** Real seconds before the capture gives up and opens the dialog without the missing shot. */
	UPROPERTY(EditAnywhere, Config, Category = "Capture", meta = (ClampMin = "0.1"))
	float CaptureTimeoutSeconds = 2.f;

	/** Z order of the dialog and the quick note in the game viewport. */
	UPROPERTY(EditAnywhere, Config, Category = "Capture")
	int32 DialogZOrder = 220;
};
