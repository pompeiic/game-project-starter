#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Engine/EngineBaseTypes.h"
#include "InputCoreTypes.h"
#include "PlaytestFeedbackTypes.h"
#include "PlaytestRings.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PlaytestFeedbackSubsystem.generated.h"

class AHUD;
class APlayerController;
class FPlaytestInputProcessor;
class FPlaytestPerfSampler;
class SPlaytestFeedbackDialog;
class SPlaytestQuickNote;
class UGameViewportClient;
class UWorld;

namespace PlaytestFeedbackPrivate
{
	enum class EPendingUi : uint8 { None, Dialog, QuickNote };
	enum class ECaptureStep : uint8 { Idle, SettleWithUi, WaitWithUi, SettleClean, WaitClean, Done };
}

/**
 * In-game feedback: a hotkey, a controller chord, a pause-menu entry (the game calls RequestFeedback) or the console
 * captures the game viewport twice (with game UI, then without Slate and with HUDs hidden), pauses, and opens a
 * controller-first dialog or a one-line quick note. Send collects state on the game thread and writes a zip on a worker
 * (see PlaytestReport.h). Games add context and control pause and menus through the delegates below; the plugin knows
 * no game types.
 *
 * Console: PlaytestFeedback.Open, PlaytestFeedback.Bookmark [note], PlaytestFeedback.Send <category> <severity> <text>,
 * PlaytestFeedback.Showcase [quit], and the variable PlaytestFeedback.Enabled 0|1.
 */
UCLASS()
class PLAYTESTFEEDBACK_API UPlaytestFeedbackSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	static UPlaytestFeedbackSubsystem* Get(const UObject* WorldContext);
	/** Settings bEnabled and the console variable PlaytestFeedback.Enabled. */
	static bool IsEnabled();
	/** Where reports are written (-PlaytestFeedbackDir=<abs dir> or <ProjectSavedDir>/<ReportSubdir>). */
	static FString GetReportDir();

	/** Captures, then opens the dialog. False when disabled, already open or capturing, or without a game viewport. */
	bool RequestFeedback(EPlaytestFeedbackSource Source = EPlaytestFeedbackSource::Hotkey);
	/** Captures, then opens the quick note (category bookmark, severity note). */
	bool RequestBookmark(EPlaytestFeedbackSource Source = EPlaytestFeedbackSource::Bookmark);
	/**
	 * Writes a report with Choice now, using the captured shots when there are any, and closes the dialog or note if one is
	 * open. Returns the report id (the zip is written on a worker; OnReportWritten says when). Empty when disabled.
	 */
	FString Submit(const FPlaytestFeedbackChoice& Choice, EPlaytestFeedbackSource Source);
	/** Closes the dialog or quick note (or stops a capture) without writing anything. */
	void Cancel();

	bool IsOpen() const { return IsDialogOpen() || IsQuickNoteOpen(); }
	bool IsDialogOpen() const { return Dialog.IsValid(); }
	bool IsQuickNoteOpen() const { return QuickNote.IsValid(); }
	bool IsCapturing() const { return bCapturing; }
	FString GetLastReportPath() const { return LastReportPath; }
	FString GetLastReportId() const { return LastReportId; }
	/** Reports collected but not yet written by the worker. */
	int32 GetReportsInFlight() const { return ReportsInFlight; }

	// --- Read-only state and programmatic control (for automated studies and game UI) -----------------------------------

	/** Sends the open dialog's current choices (the Send button). False when no dialog is open. */
	bool SendDialog();
	/** Saves the open quick note with Note (empty = without text). False when no note is open. */
	bool CommitQuickNote(const FString& Note);
	/** The dialog's current choices (default choice when closed). */
	FPlaytestFeedbackChoice GetDialogChoice() const;
	/** Focused element of the dialog: category, severity, tags, message, shot, clean, log, context, send, cancel; None. */
	FName GetDialogFocusedRow() const;
	/** Index of the selected category in the settings list; INDEX_NONE when closed. */
	int32 GetDialogCategoryIndex() const;
	FName GetDialogCategory() const;
	FName GetDialogSeverity() const;
	/** Size of the pending capture (with UI, or the clean one); zero when none. */
	FIntPoint GetPendingShotSize(bool bClean) const { return bClean ? CleanSize : ShotSize; }
	/** Whether opening the dialog paused the game (and closing will undo it). */
	bool DidPauseGame() const { return bPausedByUs; }

	/** Headless check: opens the dialog, shoots Feedback_Dialog.png, sends, opens the note, shoots Feedback_Note.png. */
	void RunShowcase(bool bQuit);

	// --- Extension points (called on the game thread) ---------------------------------------------------------------------

	/** Games add state (overwrite map / match_time_s / map_seed, SetSection) and attachments. */
	FPlaytestOnCollectContext OnCollectContext;
	/** Replaces UGameplayStatics::SetGamePaused. Returns whether this call changed the pause state; close undoes only that. */
	FPlaytestPauseHandler PauseHandler;
	/** Hide game menus (not the HUD) for the captures. */
	FPlaytestHideHandler SetGameMenusHidden;
	/** Hide HUDs for the clean capture. Unbound: toggles AHUD::bShowHUD on local player controllers and restores it. */
	FPlaytestHideHandler SetHudHidden;
	/** Optional on-screen keyboard for the message box. */
	FPlaytestVirtualKeyboard VirtualKeyboard;
	FPlaytestOnReportWritten OnReportWritten;
	/** The dialog or quick note opened / closed (sent, cancelled or saved). */
	FSimpleMulticastDelegate OnDialogOpened;
	FSimpleMulticastDelegate OnDialogClosed;

	// --- Used by the input pre-processor -------------------------------------------------------------------------------

	void RecordPress(const FKey& Key, bool bTextFieldFocused);
	/** B in the dialog: leaves the message box when editing, else cancels. */
	void HandleDialogBack();
	const FPlaytestInputRing& GetInputRing() const { return InputRing; }

private:
	UGameViewportClient* GetViewportClient() const;
	UWorld* GetCurrentWorld() const;

	bool TickFrame(float DeltaTime);
	bool BeginCapture(PlaytestFeedbackPrivate::EPendingUi Ui, EPlaytestFeedbackSource Source);
	bool TickCapture(float DeltaTime);
	void HandleScreenshot(int32 Width, int32 Height, const TArray<FColor>& Colors);
	void HandleHdrScreenshot(int32 Width, int32 Height, const TArray<FLinearColor>& Colors);
	void StopCapture(bool bResetRequest);
	void SetHudsHidden(bool bHide);
	void FinishCapture();

	void OpenUi();
	void CloseUi();
	void PauseForUi();
	void UnpauseAfterUi();
	void SaveInputState(APlayerController* PC, UGameViewportClient* VC, bool bShowCursor);
	void RestoreInputState();
	void HandleReportWritten(const FPlaytestReportResult& Result);
	void HandlePreLoadMap(const FString& MapName);
	FString SubmitTo(const FPlaytestFeedbackChoice& Choice, EPlaytestFeedbackSource Source, const FString& Dir);

	TSharedPtr<FPlaytestInputProcessor> InputProcessor;
	TSharedPtr<FPlaytestPerfSampler> Perf;
	TSharedPtr<SPlaytestFeedbackDialog> Dialog;
	TSharedPtr<SPlaytestQuickNote> QuickNote;
	FPlaytestInputRing InputRing;
	bool bRingUser = false;
	bool bClosingNote = false;

	// Capture -> UI.
	bool bCapturing = false;
	PlaytestFeedbackPrivate::ECaptureStep Step = PlaytestFeedbackPrivate::ECaptureStep::Idle;
	PlaytestFeedbackPrivate::EPendingUi PendingUi = PlaytestFeedbackPrivate::EPendingUi::None;
	EPlaytestFeedbackSource PendingSource = EPlaytestFeedbackSource::Hotkey;
	int32 SettleLeft = 0;
	double CaptureStart = 0.0;
	bool bMenusHidden = false;
	bool bHudsHidden = false;
	TArray<TPair<TWeakObjectPtr<AHUD>, bool>> HudStates;
	FDelegateHandle ShotHandle;
	FDelegateHandle HdrShotHandle;
	FTSTicker::FDelegateHandle CaptureTicker;
	FTSTicker::FDelegateHandle FrameTicker;
	TArray<FColor> ShotPixels;
	FIntPoint ShotSize = FIntPoint::ZeroValue;
	TArray<FColor> CleanPixels;
	FIntPoint CleanSize = FIntPoint::ZeroValue;

	// What opening changed (restored on close).
	EPlaytestFeedbackSource OpenSource = EPlaytestFeedbackSource::Hotkey;
	bool bPausedByUs = false;
	bool bPausedByHandler = false;
	TWeakObjectPtr<UWorld> PausedWorld;
	bool bInputSaved = false;
	TWeakObjectPtr<APlayerController> CursorController;
	bool bCursorWasShown = false;
	TWeakObjectPtr<UGameViewportClient> InputViewport;
	EMouseCaptureMode SavedCaptureMode = EMouseCaptureMode::CapturePermanently;
	EMouseLockMode SavedLockMode = EMouseLockMode::LockOnCapture;
	bool bSavedIgnoreInput = false;

	FDelegateHandle PreLoadMapHandle;
	FString LastReportPath;
	FString LastReportId;
	int32 ReportsInFlight = 0;
};
