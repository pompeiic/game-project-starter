#include "PlaytestFeedbackSubsystem.h"
#include "PlaytestFeedbackSettings.h"
#include "PlaytestInputProcessor.h"
#include "PlaytestPerf.h"
#include "PlaytestPrivacy.h"
#include "PlaytestReport.h"
#include "SPlaytestFeedbackDialog.h"
#include "SPlaytestQuickNote.h"

#include "Async/Async.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Guid.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/Paths.h"
#include "UObject/UObjectGlobals.h"
#include "UnrealClient.h"

#define LOCTEXT_NAMESPACE "PlaytestFeedback"

DEFINE_LOG_CATEGORY_STATIC(LogPlaytestFeedback, Log, All);

using PlaytestFeedbackPrivate::ECaptureStep;
using PlaytestFeedbackPrivate::EPendingUi;

namespace
{
	TAutoConsoleVariable<int32> CVarPlaytestFeedbackEnabled(
		TEXT("PlaytestFeedback.Enabled"),
		1,
		TEXT("1: in-game feedback (hotkeys, dialog, quick note, log ring, input recorder, perf samples). 0: all off."),
		ECVF_Default);

	/** A random GUID kept in GameUserSettings.ini; never a platform or account id. */
	FString PlaytestInstallId()
	{
		static FString Cached;
		if (!Cached.IsEmpty())
		{
			return Cached;
		}
		FString Stored;
		if (GConfig)
		{
			GConfig->GetString(TEXT("PlaytestFeedback"), TEXT("InstallId"), Stored, GGameUserSettingsIni);
		}
		FGuid Guid;
		if (!FGuid::Parse(Stored, Guid) || !Guid.IsValid())
		{
			Guid = FGuid::NewGuid();
			if (GConfig)
			{
				GConfig->SetString(TEXT("PlaytestFeedback"), TEXT("InstallId"), *Guid.ToString(EGuidFormats::DigitsWithHyphensLower), GGameUserSettingsIni);
				GConfig->Flush(false, GGameUserSettingsIni);
			}
		}
		Cached = Guid.ToString(EGuidFormats::DigitsWithHyphensLower);
		return Cached;
	}

	/** One GUID per process. */
	const FString& PlaytestSessionId()
	{
		static const FString Id = FGuid::NewGuid().ToString(EGuidFormats::DigitsWithHyphensLower);
		return Id;
	}

	void AfterSeconds(float Seconds, TFunction<void()> Step)
	{
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Step = MoveTemp(Step)](float)
		{
			Step();
			return false;
		}), Seconds);
	}

	/** "Saved/Playtest/Feedback" when the folder is inside the project, else the scrubbed full path. */
	FString DisplayDir(const FString& Dir)
	{
		FString Project = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
		FPaths::NormalizeDirectoryName(Project);
		FString Full = Dir;
		FPaths::NormalizeDirectoryName(Full);
		if (Full.StartsWith(Project + TEXT("/"), ESearchCase::IgnoreCase))
		{
			return Full.RightChop(Project.Len() + 1);
		}
		return PlaytestPrivacy::ScrubText(Full);
	}

	TArray<FName> ChoiceIds(const TArray<FPlaytestChoiceDef>& Choices)
	{
		TArray<FName> Ids;
		for (const FPlaytestChoiceDef& Choice : Choices)
		{
			Ids.Add(Choice.Id);
		}
		return Ids;
	}
}

// --- Console ----------------------------------------------------------------------------------------------------------------

static FAutoConsoleCommandWithWorldAndArgs GPlaytestFeedbackOpenCmd(
	TEXT("PlaytestFeedback.Open"),
	TEXT("Opens the feedback dialog (captures the viewport first)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UPlaytestFeedbackSubsystem* Feedback = UPlaytestFeedbackSubsystem::Get(World);
		if (!Feedback)
		{
			UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback.Open: no feedback subsystem (disabled, or no game instance)"));
			return;
		}
		// Next tick: typed into the console, which hands focus back to the viewport when it closes.
		TWeakObjectPtr<UPlaytestFeedbackSubsystem> Weak(Feedback);
		AfterSeconds(0.05f, [Weak]()
		{
			if (UPlaytestFeedbackSubsystem* F = Weak.Get())
			{
				F->RequestFeedback(EPlaytestFeedbackSource::Console);
			}
		});
	}));

static FAutoConsoleCommandWithWorldAndArgs GPlaytestFeedbackBookmarkCmd(
	TEXT("PlaytestFeedback.Bookmark"),
	TEXT("PlaytestFeedback.Bookmark [note]: captures the viewport and opens the quick note; with a note it is saved at once."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UPlaytestFeedbackSubsystem* Feedback = UPlaytestFeedbackSubsystem::Get(World);
		if (!Feedback)
		{
			UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback.Bookmark: no feedback subsystem (disabled, or no game instance)"));
			return;
		}
		const FString Note = FString::Join(Args, TEXT(" "));
		TWeakObjectPtr<UPlaytestFeedbackSubsystem> Weak(Feedback);
		AfterSeconds(0.05f, [Weak, Note]()
		{
			UPlaytestFeedbackSubsystem* F = Weak.Get();
			if (!F || !F->RequestBookmark(EPlaytestFeedbackSource::Console) || Note.IsEmpty())
			{
				return;
			}
			// Save as soon as the note is open (after the capture, or its timeout).
			const double Deadline = FPlatformTime::Seconds() + GetDefault<UPlaytestFeedbackSettings>()->CaptureTimeoutSeconds + 2.0;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Weak, Note, Deadline](float)
			{
				UPlaytestFeedbackSubsystem* Self = Weak.Get();
				if (!Self || FPlatformTime::Seconds() > Deadline)
				{
					return false;
				}
				if (Self->IsQuickNoteOpen())
				{
					Self->CommitQuickNote(Note);
					return false;
				}
				return true;
			}));
		});
	}));

static FAutoConsoleCommandWithWorldAndArgs GPlaytestFeedbackSendCmd(
	TEXT("PlaytestFeedback.Send"),
	TEXT("PlaytestFeedback.Send <category> <severity> <text>: writes a report now, without the dialog or a new capture."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UPlaytestFeedbackSubsystem* Feedback = UPlaytestFeedbackSubsystem::Get(World);
		if (!Feedback)
		{
			UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback.Send: no feedback subsystem (disabled, or no game instance)"));
			return;
		}
		FPlaytestFeedbackChoice Choice;
		Choice.Category = Args.Num() > 0 ? FName(*Args[0]) : FName(TEXT("other"));
		Choice.Severity = Args.Num() > 1 ? FName(*Args[1]) : FName(TEXT("note"));
		Choice.Message = FString::Join(TArrayView<const FString>(Args).RightChop(2), TEXT(" "));
		const FString Id = Feedback->Submit(Choice, EPlaytestFeedbackSource::Console);
		UE_LOG(LogPlaytestFeedback, Display, TEXT("PlaytestFeedback.Send: report %s is being written to %s"), *Id,
			*PlaytestPrivacy::ScrubText(UPlaytestFeedbackSubsystem::GetReportDir()));
	}));

static FAutoConsoleCommandWithWorldAndArgs GPlaytestFeedbackShowcaseCmd(
	TEXT("PlaytestFeedback.Showcase"),
	TEXT("PlaytestFeedback.Showcase [quit]: opens the dialog and the quick note and saves Feedback_Dialog.png and Feedback_Note.png to the screenshot folder."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UPlaytestFeedbackSubsystem* Feedback = UPlaytestFeedbackSubsystem::Get(World);
		if (!Feedback)
		{
			UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback.Showcase: no feedback subsystem (disabled, or no game instance)"));
			if (Args.Contains(TEXT("quit")))
			{
				FPlatformMisc::RequestExit(false, TEXT("PlaytestFeedback.Showcase"));
			}
			return;
		}
		Feedback->RunShowcase(Args.Contains(TEXT("quit")));
	}));

// --- Lifecycle --------------------------------------------------------------------------------------------------------------

bool UPlaytestFeedbackSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return false;
	}
	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();
	if (!Settings->bEnabled)
	{
		return false;
	}
#if UE_BUILD_SHIPPING
	if (!Settings->bEnableInShipping)
	{
		return false;
	}
#endif
	return Super::ShouldCreateSubsystem(Outer);
}

UPlaytestFeedbackSubsystem* UPlaytestFeedbackSubsystem::Get(const UObject* WorldContext)
{
	if (!WorldContext)
	{
		return nullptr;
	}
	const UGameInstance* GI = Cast<UGameInstance>(WorldContext);
	if (!GI)
	{
		const UWorld* World = WorldContext->GetWorld();
		GI = World ? World->GetGameInstance() : nullptr;
	}
	return GI ? GI->GetSubsystem<UPlaytestFeedbackSubsystem>() : nullptr;
}

bool UPlaytestFeedbackSubsystem::IsEnabled()
{
	return GetDefault<UPlaytestFeedbackSettings>()->bEnabled && CVarPlaytestFeedbackEnabled.GetValueOnGameThread() != 0;
}

FString UPlaytestFeedbackSubsystem::GetReportDir()
{
	return PlaytestReport::ResolveReportDir(GetDefault<UPlaytestFeedbackSettings>()->ReportSubdir);
}

void UPlaytestFeedbackSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();

	InputRing.Configure(Settings->InputRingSize);
	FPlaytestLogRing& Ring = FPlaytestLogRing::Get();
	Ring.Configure(Settings->RingCategories, Settings->RingPrefixes, Settings->RingCapacity);
	Ring.SetEnabled(IsEnabled());
	Ring.AddUser();
	bRingUser = true;

	Perf = MakeShared<FPlaytestPerfSampler>();
	FrameTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UPlaytestFeedbackSubsystem::TickFrame));

	if (FSlateApplication::IsInitialized() && FApp::CanEverRender())
	{
		InputProcessor = MakeShared<FPlaytestInputProcessor>(this);
		FSlateApplication::Get().RegisterInputPreProcessor(InputProcessor);
	}
	PreLoadMapHandle = FCoreUObjectDelegates::PreLoadMap.AddUObject(this, &UPlaytestFeedbackSubsystem::HandlePreLoadMap);
}

void UPlaytestFeedbackSubsystem::Deinitialize()
{
	FCoreUObjectDelegates::PreLoadMap.Remove(PreLoadMapHandle);
	PreLoadMapHandle.Reset();
	Cancel();
	if (FrameTicker.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(FrameTicker);
		FrameTicker.Reset();
	}
	if (InputProcessor && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(InputProcessor);
	}
	InputProcessor.Reset();
	if (bRingUser)
	{
		FPlaytestLogRing::Get().RemoveUser();
		bRingUser = false;
	}
	Perf.Reset();
	Super::Deinitialize();
}

bool UPlaytestFeedbackSubsystem::TickFrame(float DeltaTime)
{
	const bool bOn = IsEnabled();
	FPlaytestLogRing::Get().SetEnabled(bOn);
	if (bOn && Perf)
	{
		Perf->Sample();
	}
	return true;
}

UGameViewportClient* UPlaytestFeedbackSubsystem::GetViewportClient() const
{
	const UGameInstance* GI = GetGameInstance();
	return GI ? GI->GetGameViewportClient() : nullptr;
}

UWorld* UPlaytestFeedbackSubsystem::GetCurrentWorld() const
{
	const UGameInstance* GI = GetGameInstance();
	return GI ? GI->GetWorld() : nullptr;
}

void UPlaytestFeedbackSubsystem::RecordPress(const FKey& Key, bool bTextFieldFocused)
{
	InputRing.RecordPress(Key.GetFName(), FPlatformTime::Seconds(), bTextFieldFocused);
}

void UPlaytestFeedbackSubsystem::HandlePreLoadMap(const FString& MapName)
{
	// LoadMap removes every viewport widget: close cleanly first.
	Cancel();
}

// --- Capture ----------------------------------------------------------------------------------------------------------------

bool UPlaytestFeedbackSubsystem::RequestFeedback(EPlaytestFeedbackSource Source)
{
	return BeginCapture(EPendingUi::Dialog, Source);
}

bool UPlaytestFeedbackSubsystem::RequestBookmark(EPlaytestFeedbackSource Source)
{
	return BeginCapture(EPendingUi::QuickNote, Source);
}

bool UPlaytestFeedbackSubsystem::BeginCapture(EPendingUi Ui, EPlaytestFeedbackSource Source)
{
	if (!IsEnabled() || IsOpen() || bCapturing)
	{
		return false;
	}
	UGameViewportClient* VC = GetViewportClient();
	if (!VC || !FSlateApplication::IsInitialized())
	{
		return false;
	}
	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();
	PendingUi = Ui;
	PendingSource = Source;
	ShotPixels.Reset();
	ShotSize = FIntPoint::ZeroValue;
	CleanPixels.Reset();
	CleanSize = FIntPoint::ZeroValue;
	bCapturing = true;
	CaptureStart = FPlatformTime::Seconds();

	// Bound only while we wait: with the delegate bound the engine hands the pixels over instead of writing a file, which
	// other screenshot users must keep getting.
	ShotHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &UPlaytestFeedbackSubsystem::HandleScreenshot);
	HdrShotHandle = UGameViewportClient::OnHDRScreenshotCaptured().AddUObject(this, &UPlaytestFeedbackSubsystem::HandleHdrScreenshot);
	if (SetGameMenusHidden.IsBound())
	{
		SetGameMenusHidden.Execute(true);
		bMenusHidden = true;
	}
	Step = ECaptureStep::SettleWithUi;
	SettleLeft = FMath::Max(0, Settings->CaptureSettleFrames);
	CaptureTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UPlaytestFeedbackSubsystem::TickCapture));
	return true;
}

bool UPlaytestFeedbackSubsystem::TickCapture(float DeltaTime)
{
	if (!bCapturing)
	{
		CaptureTicker.Reset();
		return false;
	}
	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();
	if (FPlatformTime::Seconds() - CaptureStart > FMath::Max(0.1f, Settings->CaptureTimeoutSeconds) && Step != ECaptureStep::Done)
	{
		UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback capture timeout (with UI %s, clean %s); opening without the missing shot"),
			ShotSize.X > 0 ? TEXT("captured") : TEXT("missing"), CleanSize.X > 0 ? TEXT("captured") : TEXT("missing"));
		CaptureTicker.Reset();
		FinishCapture();
		return false;
	}
	switch (Step)
	{
	case ECaptureStep::SettleWithUi:
		if (SettleLeft-- <= 0)
		{
			Step = ECaptureStep::WaitWithUi;
			FScreenshotRequest::RequestScreenshot(/*bInShowUI*/ true, /*bInRestrictToGameViewport*/ true);
		}
		break;
	case ECaptureStep::SettleClean:
		if (!bHudsHidden)
		{
			SetHudsHidden(true);
			SettleLeft = FMath::Max(0, Settings->CaptureSettleFrames);
		}
		else if (SettleLeft-- <= 0)
		{
			Step = ECaptureStep::WaitClean;
			FScreenshotRequest::RequestScreenshot(/*bInShowUI*/ false, /*bInRestrictToGameViewport*/ true);
		}
		break;
	case ECaptureStep::Done:
		CaptureTicker.Reset();
		FinishCapture();
		return false;
	default:
		break; // waiting for HandleScreenshot
	}
	return true;
}

void UPlaytestFeedbackSubsystem::HandleScreenshot(int32 Width, int32 Height, const TArray<FColor>& Colors)
{
	// Called while the viewport draws: only take the pixels; the ticker moves on.
	if (!bCapturing)
	{
		return;
	}
	const bool bValid = Width > 0 && Height > 0 && Colors.Num() == Width * Height;
	if (Step == ECaptureStep::WaitWithUi)
	{
		if (bValid)
		{
			ShotPixels = Colors;
			ShotSize = FIntPoint(Width, Height);
		}
		Step = GetDefault<UPlaytestFeedbackSettings>()->bCaptureCleanShot ? ECaptureStep::SettleClean : ECaptureStep::Done;
	}
	else if (Step == ECaptureStep::WaitClean)
	{
		if (bValid)
		{
			CleanPixels = Colors;
			CleanSize = FIntPoint(Width, Height);
		}
		Step = ECaptureStep::Done;
	}
}

void UPlaytestFeedbackSubsystem::HandleHdrScreenshot(int32 Width, int32 Height, const TArray<FLinearColor>& Colors)
{
	TArray<FColor> Converted;
	Converted.Reserve(Colors.Num());
	for (const FLinearColor& C : Colors)
	{
		Converted.Add(C.ToFColorSRGB());
	}
	HandleScreenshot(Width, Height, Converted);
}

void UPlaytestFeedbackSubsystem::SetHudsHidden(bool bHide)
{
	if (bHide == bHudsHidden)
	{
		return;
	}
	bHudsHidden = bHide;
	if (SetHudHidden.IsBound())
	{
		SetHudHidden.Execute(bHide);
		return;
	}
	if (bHide)
	{
		HudStates.Reset();
		if (UWorld* World = GetCurrentWorld())
		{
			for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
			{
				APlayerController* PC = It->Get();
				AHUD* HUD = PC && PC->IsLocalController() ? PC->GetHUD() : nullptr;
				if (HUD)
				{
					HudStates.Add({ HUD, HUD->bShowHUD != 0 });
					HUD->bShowHUD = false;
				}
			}
		}
	}
	else
	{
		for (const TPair<TWeakObjectPtr<AHUD>, bool>& State : HudStates)
		{
			if (AHUD* HUD = State.Key.Get())
			{
				HUD->bShowHUD = State.Value;
			}
		}
		HudStates.Reset();
	}
}

void UPlaytestFeedbackSubsystem::StopCapture(bool bResetRequest)
{
	if (ShotHandle.IsValid())
	{
		UGameViewportClient::OnScreenshotCaptured().Remove(ShotHandle);
		ShotHandle.Reset();
	}
	if (HdrShotHandle.IsValid())
	{
		UGameViewportClient::OnHDRScreenshotCaptured().Remove(HdrShotHandle);
		HdrShotHandle.Reset();
	}
	if (bResetRequest && FScreenshotRequest::IsScreenshotRequested())
	{
		FScreenshotRequest::Reset();
	}
	if (CaptureTicker.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(CaptureTicker);
		CaptureTicker.Reset();
	}
	SetHudsHidden(false);
	if (bMenusHidden)
	{
		bMenusHidden = false;
		SetGameMenusHidden.ExecuteIfBound(false);
	}
	bCapturing = false;
	Step = ECaptureStep::Idle;
}

void UPlaytestFeedbackSubsystem::FinishCapture()
{
	const bool bWaiting = Step == ECaptureStep::WaitWithUi || Step == ECaptureStep::WaitClean;
	StopCapture(bWaiting);
	OpenUi();
}

// --- Dialog and quick note --------------------------------------------------------------------------------------------------

void UPlaytestFeedbackSubsystem::OpenUi()
{
	const EPendingUi Ui = PendingUi;
	PendingUi = EPendingUi::None;
	UGameViewportClient* VC = GetViewportClient();
	if (Ui == EPendingUi::None || !VC || IsOpen())
	{
		return;
	}
	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();
	OpenSource = PendingSource;
	PauseForUi();
	UWorld* World = GetCurrentWorld();
	SaveInputState(World ? World->GetFirstPlayerController() : nullptr, VC, Ui == EPendingUi::Dialog);

	TWeakObjectPtr<UPlaytestFeedbackSubsystem> Weak(this);
	if (Ui == EPendingUi::Dialog)
	{
		const FText Footer = FText::Format(LOCTEXT("Footer", "{0}  |  {1}  |  {2}        Esc cancels  |  Ctrl+Enter sends"),
			Settings->HintSelectLabel, Settings->HintBackLabel, Settings->HintSendLabel);
		const FText Destination = FText::Format(LOCTEXT("Destination", "Saved locally: {0}"), FText::FromString(DisplayDir(GetReportDir())));
		FName InitialSeverity = Settings->Severities.Num() > 0 ? Settings->Severities.Last().Id : NAME_None;
		for (const FPlaytestChoiceDef& Severity : Settings->Severities)
		{
			if (Severity.Id == FName(TEXT("minor")))
			{
				InitialSeverity = Severity.Id;
			}
		}
		Dialog = SNew(SPlaytestFeedbackDialog)
			.Categories(Settings->Categories)
			.Severities(Settings->Severities)
			.QuickTags(Settings->QuickTags)
			.InitialSeverity(InitialSeverity)
			.ShotPixels(&ShotPixels)
			.ShotSize(ShotSize)
			.CleanPixels(&CleanPixels)
			.CleanSize(CleanSize)
			.DestinationText(Destination)
			.FooterText(Footer)
			.MaxMessageChars(Settings->MaxMessageChars)
			.VirtualKeyboard(VirtualKeyboard)
			.OnSend(FSimpleDelegate::CreateLambda([Weak]() { if (UPlaytestFeedbackSubsystem* S = Weak.Get()) { S->SendDialog(); } }))
			.OnCancel(FSimpleDelegate::CreateLambda([Weak]() { if (UPlaytestFeedbackSubsystem* S = Weak.Get()) { S->Cancel(); } }));
		VC->AddViewportWidgetContent(Dialog.ToSharedRef(), Settings->DialogZOrder);
		Dialog->FocusInitial();
	}
	else
	{
		QuickNote = SNew(SPlaytestQuickNote)
			.MaxChars(Settings->MaxMessageChars)
			.OnCommit(SPlaytestQuickNote::FOnCommitNote::CreateLambda([Weak](const FString& Note)
			{
				if (UPlaytestFeedbackSubsystem* S = Weak.Get())
				{
					S->CommitQuickNote(Note);
				}
			}));
		VC->AddViewportWidgetContent(QuickNote.ToSharedRef(), Settings->DialogZOrder);
		QuickNote->FocusField();
	}
	UE_LOG(LogPlaytestFeedback, Log, TEXT("PlaytestFeedback %s open (shot %dx%d, clean %dx%d, paused %d)"),
		Ui == EPendingUi::Dialog ? TEXT("dialog") : TEXT("quick note"), ShotSize.X, ShotSize.Y, CleanSize.X, CleanSize.Y, bPausedByUs ? 1 : 0);
	OnDialogOpened.Broadcast();
}

void UPlaytestFeedbackSubsystem::CloseUi()
{
	const bool bWasOpen = IsOpen();
	UGameViewportClient* VC = GetViewportClient();
	// Reset the members before removing the widgets: removal moves focus, which can commit the quick note again.
	const TSharedPtr<SPlaytestFeedbackDialog> OldDialog = MoveTemp(Dialog);
	const TSharedPtr<SPlaytestQuickNote> OldNote = MoveTemp(QuickNote);
	Dialog.Reset();
	QuickNote.Reset();
	if (VC && OldDialog.IsValid())
	{
		VC->RemoveViewportWidgetContent(OldDialog.ToSharedRef());
	}
	if (VC && OldNote.IsValid())
	{
		VC->RemoveViewportWidgetContent(OldNote.ToSharedRef());
	}
	if (!bWasOpen)
	{
		return;
	}
	RestoreInputState();
	UnpauseAfterUi();
	OnDialogClosed.Broadcast();
}

void UPlaytestFeedbackSubsystem::PauseForUi()
{
	bPausedByUs = false;
	bPausedByHandler = false;
	PausedWorld.Reset();
	if (!GetDefault<UPlaytestFeedbackSettings>()->bPauseWhileOpen)
	{
		return;
	}
	if (PauseHandler.IsBound())
	{
		bPausedByHandler = true;
		bPausedByUs = PauseHandler.Execute(true);
		return;
	}
	UWorld* World = GetCurrentWorld();
	if (World && !UGameplayStatics::IsGamePaused(World))
	{
		UGameplayStatics::SetGamePaused(World, true);
		bPausedByUs = UGameplayStatics::IsGamePaused(World);
		PausedWorld = World;
	}
}

void UPlaytestFeedbackSubsystem::UnpauseAfterUi()
{
	if (bPausedByUs)
	{
		if (bPausedByHandler)
		{
			if (PauseHandler.IsBound())
			{
				PauseHandler.Execute(false); // only when open returned true
			}
		}
		else if (UWorld* World = PausedWorld.Get(); World && World == GetCurrentWorld())
		{
			UGameplayStatics::SetGamePaused(World, false);
		}
	}
	bPausedByUs = false;
	bPausedByHandler = false;
	PausedWorld.Reset();
}

void UPlaytestFeedbackSubsystem::SaveInputState(APlayerController* PC, UGameViewportClient* VC, bool bShowCursor)
{
	if (bInputSaved || !VC)
	{
		return;
	}
	bInputSaved = true;
	InputViewport = VC;
	bSavedIgnoreInput = VC->IgnoreInput();
	SavedCaptureMode = VC->GetMouseCaptureMode();
	SavedLockMode = VC->GetMouseLockMode();
	// The game gets no input while the dialog or note is open; Slate (focus, navigation) still does.
	VC->SetIgnoreInput(true);
	if (bShowCursor)
	{
		VC->SetMouseCaptureMode(EMouseCaptureMode::NoCapture);
		VC->SetMouseLockMode(EMouseLockMode::DoNotLock);
		if (FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().ReleaseAllPointerCapture();
		}
	}
	CursorController = PC;
	if (PC)
	{
		bCursorWasShown = PC->bShowMouseCursor;
		if (bShowCursor)
		{
			PC->bShowMouseCursor = true;
		}
	}
}

void UPlaytestFeedbackSubsystem::RestoreInputState()
{
	if (!bInputSaved)
	{
		return;
	}
	bInputSaved = false;
	if (UGameViewportClient* VC = InputViewport.Get())
	{
		VC->SetIgnoreInput(bSavedIgnoreInput);
		VC->SetMouseCaptureMode(SavedCaptureMode);
		VC->SetMouseLockMode(SavedLockMode);
	}
	if (APlayerController* PC = CursorController.Get())
	{
		PC->bShowMouseCursor = bCursorWasShown;
	}
	InputViewport.Reset();
	CursorController.Reset();
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
}

void UPlaytestFeedbackSubsystem::Cancel()
{
	if (bCapturing)
	{
		StopCapture(true);
	}
	PendingUi = EPendingUi::None;
	CloseUi();
	ShotPixels.Empty();
	ShotSize = FIntPoint::ZeroValue;
	CleanPixels.Empty();
	CleanSize = FIntPoint::ZeroValue;
}

void UPlaytestFeedbackSubsystem::HandleDialogBack()
{
	if (Dialog.IsValid() && Dialog->IsEditingMessage())
	{
		Dialog->StopEditingMessage();
		return;
	}
	Cancel();
}

bool UPlaytestFeedbackSubsystem::SendDialog()
{
	if (!Dialog.IsValid())
	{
		return false;
	}
	const FPlaytestFeedbackChoice Choice = Dialog->GetChoice();
	Submit(Choice, OpenSource);
	return true;
}

bool UPlaytestFeedbackSubsystem::CommitQuickNote(const FString& Note)
{
	// Re-entrancy: removing the note moves focus, which commits again; that nested call finds nothing to do.
	if (!QuickNote.IsValid() || bClosingNote)
	{
		return false;
	}
	TGuardValue<bool> Guard(bClosingNote, true);
	FPlaytestFeedbackChoice Choice;
	Choice.Category = FName(TEXT("bookmark"));
	Choice.Severity = FName(TEXT("note"));
	Choice.Message = Note;
	Submit(Choice, EPlaytestFeedbackSource::Bookmark);
	return true;
}

FPlaytestFeedbackChoice UPlaytestFeedbackSubsystem::GetDialogChoice() const
{
	return Dialog.IsValid() ? Dialog->GetChoice() : FPlaytestFeedbackChoice();
}

FName UPlaytestFeedbackSubsystem::GetDialogFocusedRow() const
{
	return Dialog.IsValid() ? Dialog->GetFocusedRow() : NAME_None;
}

int32 UPlaytestFeedbackSubsystem::GetDialogCategoryIndex() const
{
	return Dialog.IsValid() ? Dialog->GetCategoryIndex() : INDEX_NONE;
}

FName UPlaytestFeedbackSubsystem::GetDialogCategory() const
{
	return Dialog.IsValid() ? Dialog->GetCategoryId() : NAME_None;
}

FName UPlaytestFeedbackSubsystem::GetDialogSeverity() const
{
	return Dialog.IsValid() ? Dialog->GetSeverityId() : NAME_None;
}

// --- Report -----------------------------------------------------------------------------------------------------------------

FString UPlaytestFeedbackSubsystem::Submit(const FPlaytestFeedbackChoice& Choice, EPlaytestFeedbackSource Source)
{
	return SubmitTo(Choice, Source, GetReportDir());
}

FString UPlaytestFeedbackSubsystem::SubmitTo(const FPlaytestFeedbackChoice& Choice, EPlaytestFeedbackSource Source, const FString& Dir)
{
	if (!IsEnabled())
	{
		return FString();
	}
	const UPlaytestFeedbackSettings* Settings = GetDefault<UPlaytestFeedbackSettings>();
	const double Now = FPlatformTime::Seconds();

	// Game thread: everything that touches the world, then the providers.
	FPlaytestContext Context;
	if (UWorld* World = GetCurrentWorld())
	{
		Context.State->SetStringField(TEXT("map"), UWorld::RemovePIEPrefix(World->GetMapName()));
		Context.State->SetNumberField(TEXT("match_time_s"), FMath::RoundToDouble(World->GetTimeSeconds() * 1000.0) / 1000.0);
	}
	else
	{
		Context.State->SetStringField(TEXT("map"), FString());
	}
	Context.State->SetField(TEXT("map_seed"), MakeShared<FJsonValueNull>());
	if (Choice.bContext)
	{
		OnCollectContext.Broadcast(Context);
	}
	for (const FString& Problem : Context.Problems)
	{
		UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback context: %s"), *Problem);
	}

	PlaytestReport::FReportHeader Header;
	Header.Id = FGuid::NewGuid().ToString(EGuidFormats::DigitsWithHyphensLower);
	Header.CreatedUtc = FDateTime::UtcNow();
	Header.Category = Choice.Category.ToString();
	Header.Severity = Choice.Severity.ToString();
	for (const FName& Tag : Choice.Tags)
	{
		Header.Tags.Add(Tag.ToString());
	}
	Header.Message = Choice.Message;
	Header.Source = Source;
	Header.InstallId = PlaytestInstallId();
	Header.SessionId = PlaytestSessionId();

	PlaytestReport::FReportRules Rules;
	Rules.Categories = ChoiceIds(Settings->Categories);
	Rules.Severities = ChoiceIds(Settings->Severities);
	Rules.MaxMessageChars = Settings->MaxMessageChars;

	const TArray<TSharedPtr<FJsonValue>> Inputs = InputRing.ToJson(Now);
	const TSharedRef<FJsonObject> Report = PlaytestReport::BuildReportJson(Header, Rules, Context.State,
		FPlaytestPerfSampler::MakePlatformJson(), Perf ? Perf->ToJson() : nullptr, &Inputs);

	PlaytestReport::FReportJob Job;
	Job.Id = Header.Id;
	Job.ReportJson = PlaytestReport::ToJsonString(Report);
	if (Choice.bLog)
	{
		if (GLog)
		{
			GLog->Flush();
		}
		Job.LogPath = PlaytestReport::CurrentLogPath();
		Job.LogTailLines = Settings->LogTailLines;
		Job.RecentLog = FPlaytestLogRing::Get().Recent(Now, Settings->RingSeconds);
	}
	if (Choice.bScreenshot && ShotSize.X > 0)
	{
		Job.ShotPixels = MoveTemp(ShotPixels);
		Job.ShotSize = ShotSize;
	}
	if (Choice.bCleanShot && CleanSize.X > 0)
	{
		Job.CleanPixels = MoveTemp(CleanPixels);
		Job.CleanSize = CleanSize;
	}
	if (Choice.bContext)
	{
		Job.Attachments = MoveTemp(Context.Attachments);
	}
	Job.Dir = Dir;
	Job.Stem = PlaytestReport::ReportFileStem(FDateTime::Now(), Header.Id);
	Job.MaxLocalReports = Settings->MaxLocalReports;
	ShotPixels.Empty();
	ShotSize = FIntPoint::ZeroValue;
	CleanPixels.Empty();
	CleanSize = FIntPoint::ZeroValue;

	CloseUi();

	++ReportsInFlight;
	TWeakObjectPtr<UPlaytestFeedbackSubsystem> Weak(this);
	Async(EAsyncExecution::ThreadPool, [Weak, Job = MoveTemp(Job)]() mutable
	{
		FPlaytestReportResult Result = PlaytestReport::WriteReport(MoveTemp(Job));
		AsyncTask(ENamedThreads::GameThread, [Weak, Result = MoveTemp(Result)]()
		{
			if (UPlaytestFeedbackSubsystem* Self = Weak.Get())
			{
				Self->HandleReportWritten(Result);
			}
		});
	});
	return Header.Id;
}

void UPlaytestFeedbackSubsystem::HandleReportWritten(const FPlaytestReportResult& Result)
{
	ReportsInFlight = FMath::Max(0, ReportsInFlight - 1);
	if (Result.bOk)
	{
		LastReportPath = Result.ZipPath;
		LastReportId = Result.Id;
		UE_LOG(LogPlaytestFeedback, Display, TEXT("PlaytestFeedback saved %s"), *PlaytestPrivacy::ScrubText(Result.ZipPath));
	}
	else
	{
		UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback could not save report %s: %s"), *Result.Id, *PlaytestPrivacy::ScrubText(Result.Error));
	}
	OnReportWritten.Broadcast(Result);
}

// --- Showcase -----------------------------------------------------------------------------------------------------------------

void UPlaytestFeedbackSubsystem::RunShowcase(bool bQuit)
{
	const auto Quit = [bQuit]()
	{
		if (bQuit)
		{
			FPlatformMisc::RequestExit(false, TEXT("PlaytestFeedback.Showcase"));
		}
	};
	if (!RequestFeedback(EPlaytestFeedbackSource::Automation))
	{
		UE_LOG(LogPlaytestFeedback, Warning, TEXT("PlaytestFeedback.Showcase: the dialog could not open (disabled, busy or no viewport)"));
		Quit();
		return;
	}
	const FString ShotDir = FPaths::ConvertRelativePathToFull(FPaths::ScreenShotDir());
	// Showcase reports never count against (or appear among) the real ones.
	const FString ReportDir = GetReportDir() + TEXT("Showcase");
	TWeakObjectPtr<UPlaytestFeedbackSubsystem> Weak(this);

	AfterSeconds(3.f, [Weak, ShotDir]()
	{
		UPlaytestFeedbackSubsystem* Self = Weak.Get();
		if (Self && Self->Dialog.IsValid())
		{
			Self->Dialog->SetMessage(TEXT("Showcase report: the jump after the second checkpoint lands short."));
		}
		FScreenshotRequest::RequestScreenshot(ShotDir / TEXT("Feedback_Dialog.png"), /*bShowUI*/ true, /*bAddFilenameSuffix*/ false);
		UE_LOG(LogPlaytestFeedback, Display, TEXT("PlaytestFeedback.Showcase: dialog shot Feedback_Dialog.png"));
	});
	AfterSeconds(4.5f, [Weak, ReportDir]()
	{
		UPlaytestFeedbackSubsystem* Self = Weak.Get();
		if (Self && Self->Dialog.IsValid())
		{
			Self->SubmitTo(Self->Dialog->GetChoice(), EPlaytestFeedbackSource::Automation, ReportDir);
		}
	});
	AfterSeconds(5.5f, [Weak]()
	{
		if (UPlaytestFeedbackSubsystem* Self = Weak.Get())
		{
			Self->RequestBookmark(EPlaytestFeedbackSource::Automation);
		}
	});
	AfterSeconds(8.5f, [Weak, ShotDir]()
	{
		UPlaytestFeedbackSubsystem* Self = Weak.Get();
		if (Self && Self->QuickNote.IsValid())
		{
			Self->QuickNote->SetText(TEXT("Camera clips the wall here"));
		}
		FScreenshotRequest::RequestScreenshot(ShotDir / TEXT("Feedback_Note.png"), /*bShowUI*/ true, /*bAddFilenameSuffix*/ false);
		UE_LOG(LogPlaytestFeedback, Display, TEXT("PlaytestFeedback.Showcase: note shot Feedback_Note.png"));
	});
	AfterSeconds(10.f, [Weak, ReportDir]()
	{
		UPlaytestFeedbackSubsystem* Self = Weak.Get();
		if (Self && Self->QuickNote.IsValid() && !Self->bClosingNote)
		{
			TGuardValue<bool> Guard(Self->bClosingNote, true);
			FPlaytestFeedbackChoice Choice;
			Choice.Category = FName(TEXT("bookmark"));
			Choice.Severity = FName(TEXT("note"));
			Choice.Message = Self->QuickNote->GetText();
			Self->SubmitTo(Choice, EPlaytestFeedbackSource::Automation, ReportDir);
		}
	});
	AfterSeconds(12.f, [Weak, Quit]()
	{
		if (const UPlaytestFeedbackSubsystem* Self = Weak.Get())
		{
			UE_LOG(LogPlaytestFeedback, Display, TEXT("PlaytestFeedback.Showcase: done, last report %s"), *PlaytestPrivacy::ScrubText(Self->GetLastReportPath()));
		}
		Quit();
	});
}

#undef LOCTEXT_NAMESPACE
