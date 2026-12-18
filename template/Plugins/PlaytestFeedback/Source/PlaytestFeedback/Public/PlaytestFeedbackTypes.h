#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

/** Where a report came from (report.json "source"). */
enum class EPlaytestFeedbackSource : uint8
{
	Hotkey,
	PauseMenu,
	Bookmark,
	Console,
	Automation,
};

namespace PlaytestFeedback
{
	/** "hotkey", "pause_menu", "bookmark", "console" or "automation". */
	PLAYTESTFEEDBACK_API const TCHAR* SourceToString(EPlaytestFeedbackSource Source);
}

struct FPlaytestContext;
struct FPlaytestReportResult;

/** Providers add state sections and attachments (game thread). */
using FPlaytestOnCollectContext = TMulticastDelegate<void(FPlaytestContext&)>;
/** A report was written (or failed): toasts, uploaders. */
using FPlaytestOnReportWritten = TMulticastDelegate<void(const FPlaytestReportResult&)>;
/** bPause true on open, false on close. Returns whether this call changed the pause state. */
using FPlaytestPauseHandler = TDelegate<bool(bool bPause)>;
/** bHide true before a capture, false after. */
using FPlaytestHideHandler = TDelegate<void(bool bHide)>;
/**
 * Shows an on-screen keyboard (for example Steam's floating gamepad text input) with Hint as its prompt and calls OnDone
 * with the entered text on the game thread. Returns false when no keyboard was shown.
 */
using FPlaytestVirtualKeyboard = TDelegate<bool(const FString& Hint, TFunction<void(const FString&)> OnDone)>;

/** What the player chose (the dialog, the quick note or a direct Submit call). */
struct PLAYTESTFEEDBACK_API FPlaytestFeedbackChoice
{
	FName Category;
	FName Severity;
	TArray<FName> Tags;
	FString Message;
	/** Include the frame with HUD and game UI (screenshot.png), when one was captured. */
	bool bScreenshot = true;
	/** Include the frame without Slate and HUDs (screenshot_clean.png), when one was captured. */
	bool bCleanShot = true;
	/** Include log.txt (engine log tail) and recent.log (the filtered log ring). */
	bool bLog = true;
	/** Include game context: provider state sections and provider attachments. */
	bool bContext = true;
};

/** The outcome of one report write (OnReportWritten). */
struct PLAYTESTFEEDBACK_API FPlaytestReportResult
{
	bool bOk = false;
	/** <dir>/<stem>.zip */
	FString ZipPath;
	/** <dir>/<stem>.png, a copy of screenshot.png; empty without one. */
	FString PngPath;
	FString Id;
	FString Error;
};

/** A file a game adds to the report zip. */
struct PLAYTESTFEEDBACK_API FPlaytestAttachment
{
	/** [a-z0-9_.-]{1,64}, not one of the plugin's own entry names. */
	FString Name;
	TArray<uint8> Bytes;
	/** Deflated in the zip (text compresses; images and archives are stored). */
	bool bText = false;
};

/**
 * Builder handed to OnCollectContext providers on the game thread. Providers write into State (report.json "state"):
 * they may overwrite "map", "match_time_s" and "map_seed", and should put everything else under their own namespace
 * with SetSection. Attachments go into the zip beside report.json.
 */
struct PLAYTESTFEEDBACK_API FPlaytestContext
{
	FPlaytestContext();

	TSharedRef<FJsonObject> State;
	TArray<FPlaytestAttachment> Attachments;
	/** Rejected attachment or section names, with the reason (logged as warnings when the report is written). */
	TArray<FString> Problems;

	/** state.<Namespace> = Section. A namespace set twice keeps the last section (and notes the clash in Problems). */
	void SetSection(const FString& Namespace, TSharedRef<FJsonObject> Section);
	/** Adds a file. Returns false (and notes why in Problems) for an invalid, reserved or duplicate name. */
	bool AddAttachment(const FString& Name, TArray<uint8>&& Bytes, bool bText);
	/** Adds UTF-8 text after PlaytestPrivacy::ScrubText. */
	bool AddTextAttachment(const FString& Name, const FString& Text);

	/** [a-z0-9_.-]{1,64}, not starting with '.', not a name the plugin writes itself. */
	static bool IsValidAttachmentName(const FString& Name);
	/** report.json, screenshot.png, screenshot_clean.png, log.txt, recent.log. */
	static bool IsReservedName(const FString& Name);
};
