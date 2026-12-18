# PlaytestFeedback

An Unreal Engine 5 runtime plugin for in-game feedback reports. A tester presses a key, a controller chord or a pause-menu button. The plugin then captures two screenshots: one with the HUD and game UI, and one without them. It pauses the game and opens a controller-first dialog for category, severity, quick tags and an optional message. The report is written as one zip with:

- the screenshots;
- a scrubbed tail of the engine log;
- the last seconds of selected log lines;
- recent key and button presses;
- a performance summary;
- the game's own context.

Reports stay on the machine. Nothing is uploaded.

The plugin knows no game types. Games add context, pause handling and menu hiding through delegates.

## Enable it

1. Copy the `PlaytestFeedback` folder into your project's `Plugins/` folder.
2. Add it to your `.uproject`:

   ```json
   "Plugins": [
       { "Name": "PlaytestFeedback", "Enabled": true }
   ]
   ```

3. Only if your C++ binds the hooks below, add `"PlaytestFeedback"` to your game module's `PrivateDependencyModuleNames` in its `Build.cs`.
4. Build. By default, F8 opens the dialog in Development builds. The subsystem is not created in Shipping unless `bEnableInShipping=True`.

The build stamp (`build.sha`, `branch`, `date`) is read from the project's git `HEAD` at build time. It is written to `Intermediate/PlaytestFeedbackStamp/`. Without git it reads `unknown`.

## Settings

The settings are in **Project Settings → Plugins → Playtest Feedback**, or in `Config/DefaultGame.ini`:

```ini
[/Script/PlaytestFeedback.PlaytestFeedbackSettings]
OpenChord=(Key=F6,bCtrl=True)
BookmarkChord=(Key=F6)
OpenGamepadChord=(Hold=Gamepad_Special_Left,Press=Gamepad_FaceButton_Top)
+Categories=(Id="bug",Label=NSLOCTEXT("MyGame","Bug","Bug"))
+Categories=(Id="feel",Label=NSLOCTEXT("MyGame","Feel","Feel"))
+Categories=(Id="other",Label=NSLOCTEXT("MyGame","Other","Other"))
CaptureSettleFrames=4
+RingCategories=LogTemp
+RingCategories=LogMyGame
+RingPrefixes=Combat
+RingPrefixes=Save
ReportSubdir=Playtest/Feedback
```

Listing any element of an array setting, such as `+Categories=`, replaces the whole default list, so list every entry you want to keep.

| Setting | Default | Meaning |
|---|---|---|
| `bEnabled` | true | Master switch. The console variable `PlaytestFeedback.Enabled 0` turns everything off at runtime. |
| `bEnableInShipping` | false | Create the subsystem in Shipping builds. |
| `OpenChord` | F8 | Opens the full dialog. |
| `BookmarkChord` | none | Opens the one-line quick note. |
| `OpenGamepadChord` | none | Optional two-button chord (`Hold` + `Press`). Empty means the dialog is reachable only from a pause-menu entry. |
| `Categories` | bug, balance, ux, other | Segmented row in the dialog. Unknown ids become `other`. |
| `Severities` | blocker, major, minor, note | Segmented row. Unknown ids become `note`. |
| `QuickTags` | Hard to read, Felt unresponsive, Unclear goal, Visual glitch, Slow / hitch | Toggle chips. Their ids go to `tags`. |
| `HintSelectLabel` / `HintBackLabel` / `HintSendLabel` | "A Select" / "B Back" / "Menu Send" | Footer labels, so you can map them to your own glyph names. |
| `MaxMessageChars` | 4000 | |
| `LogTailLines` | 1500 | Lines in `log.txt` (at most 4 MiB are read). |
| `RingSeconds` | 30 | Seconds of the log ring written to `recent.log`. |
| `RingCapacity` | 4000 | Lines kept in the ring. |
| `RingCategories` | empty | Log categories kept in the ring. Warnings and errors of every category are always kept. |
| `RingPrefixes` | empty | When set, lines from those categories are kept only when they start with one of these prefixes. |
| `InputRingSize` | 32 | Recent presses recorded. |
| `MaxLocalReports` | 50 | The oldest zips and their `.png` copies are deleted beyond this. |
| `ReportSubdir` | `Playtest/Feedback` | Relative to `Saved/`. `-PlaytestFeedbackDir=<absolute dir>` on the command line overrides it, for example for automated tests. |
| `bPauseWhileOpen` | true | |
| `bCaptureCleanShot` | true | Also capture `screenshot_clean.png`. |
| `CaptureSettleFrames` | 2 | Frames to wait after hiding menus or HUDs before each capture. Raise it for UI that repaints late, such as web views. |
| `CaptureTimeoutSeconds` | 2.0 | After this, the dialog opens without the missing shot, and the log reads `PlaytestFeedback capture timeout`. |
| `DialogZOrder` | 220 | Z order in the game viewport. |

## Controls

**Dialog**

- Initial focus is on the Category row. The d-pad or arrow keys move between elements. Left and right change the choice on the Category and Severity rows.
- A (or Enter or Space) activates the focused element.
- On the message box, A opens your on-screen keyboard if you bound `VirtualKeyboard`. Otherwise it opens the text box.
- B or Escape cancels. While you type in the message box, the first B only leaves the box.
- Menu (Start) or Ctrl+Enter sends.
- The mouse works everywhere. Clicks outside the panel go nowhere.

**Quick note**

- Enter saves with the typed note.
- Escape or B saves without a note.
- If the note loses focus, it saves with the text typed so far.

**Console**

| Command | Effect |
|---|---|
| `PlaytestFeedback.Open` | Capture, then open the dialog. |
| `PlaytestFeedback.Bookmark [note]` | Capture, then open the quick note. With a note, it is saved at once. |
| `PlaytestFeedback.Send <category> <severity> <text>` | Write a report now, without a dialog or a new capture. |
| `PlaytestFeedback.Showcase [quit]` | Open the dialog and the quick note and save `Feedback_Dialog.png` and `Feedback_Note.png` to the screenshot folder. The two reports go to a separate `...Showcase` folder. |
| `PlaytestFeedback.Enabled 0\|1` | Console variable. At 0 there are no hotkeys, dialog, log ring, input recording or performance samples. |

## Hooks

Get the subsystem with `UPlaytestFeedbackSubsystem::Get(WorldContextObject)`. Every hook runs on the game thread. Bind the hooks once per game instance, for example from your game instance's `Init` or your player controller's `BeginPlay`.

**Context section and attachments** (`OnCollectContext`, multicast). The plugin fills `state.map` (without the PIE prefix) and `state.match_time_s` (`UWorld::GetTimeSeconds`), and sets `state.map_seed` to null. Providers may overwrite these and add their own namespaced sections.

```cpp
#include "PlaytestFeedbackSubsystem.h"

if (UPlaytestFeedbackSubsystem* Feedback = UPlaytestFeedbackSubsystem::Get(this))
{
    Feedback->OnCollectContext.AddWeakLambda(this, [this](FPlaytestContext& Context)
    {
        TSharedRef<FJsonObject> Section = MakeShared<FJsonObject>();
        Section->SetNumberField(TEXT("version"), 1);
        Section->SetStringField(TEXT("difficulty"), CurrentDifficultyName());
        Context.SetSection(TEXT("mygame"), Section);            // -> state.mygame
        Context.State->SetNumberField(TEXT("map_seed"), MapSeed);
        Context.AddTextAttachment(TEXT("options.json"), OptionsAsJson()); // scrubbed, deflated
    });
}
```

Attachment names must match `[a-z0-9_.-]{1,64}`. They must not repeat or use one of the plugin's own names (`report.json`, `screenshot.png`, `screenshot_clean.png`, `log.txt`, `recent.log`). Refused names are logged as warnings.

**Pause handler** (`PauseHandler`, single-cast). It replaces `UGameplayStatics::SetGamePaused`. Return whether this call changed the pause state. The plugin calls `PauseHandler(false)` on close only when the call on open returned true, so it never undoes a pause that another system owns.

```cpp
Feedback->PauseHandler.BindWeakLambda(this, [this](bool bPause)
{
    if (bPause)
    {
        if (IsPausedBySomethingElse()) { return false; }  // not ours to undo later
        SetMyGamePaused(true);
        return true;
    }
    SetMyGamePaused(false);
    return true;
});
```

**Menus hidden for the captures** (`SetGameMenusHidden`, single-cast). Hide your pause menu and other menus, but not the HUD, while the shots are taken. The plugin calls it with `true` before the first shot and with `false` afterwards.

```cpp
Feedback->SetGameMenusHidden.BindWeakLambda(this, [this](bool bHide)
{
    if (PauseMenuWidget)
    {
        PauseMenuWidget->SetVisibility(bHide ? ESlateVisibility::Hidden : ESlateVisibility::Visible);
    }
});
```

**Other hooks**

- `SetHudHidden(bool)`: hides your HUD for the clean shot. When unbound, the plugin toggles `AHUD::bShowHUD` on every local player controller and restores the previous values. Slate and UMG are already left out of the clean shot.
- `VirtualKeyboard(Hint, OnDone)`: shows an on-screen keyboard and calls `OnDone(Text)`. For example, on Steam it can call `ISteamUtils::ShowFloatingGamepadTextInput`. Return false when no keyboard was shown. The plugin has no Steam dependency.
- `OnReportWritten(const FPlaytestReportResult&)`: use it for toasts and uploaders. `bOk`, `ZipPath`, `PngPath`, `Id` and `Error` are filled in.
- `OnDialogOpened` and `OnDialogClosed`: these fire for the dialog and the quick note. Use them, for example, to show your pause menu again after a pause-menu report.

**Pause-menu entry.** Add a button to your pause menu that calls `Feedback->RequestFeedback(EPlaytestFeedbackSource::PauseMenu)`. Put it on a controller face button too. The pause handler should return false when your menu already pauses the game.

**Calling it from code and tests.**

- `RequestFeedback(Source)` and `RequestBookmark(Source)` start a capture.
- `Submit(Choice, Source)` writes a report and returns its id.
- `Cancel()` closes without writing.
- `SendDialog()` and `CommitQuickNote(Note)` act like Send and Enter.

Read-only state for checks:

- `IsOpen()`, `IsDialogOpen()`, `IsQuickNoteOpen()`, `IsCapturing()`
- `GetDialogFocusedRow()` (`category`, `severity`, `tags`, `message`, `shot`, `clean`, `log`, `context`, `send`, `cancel`)
- `GetDialogCategoryIndex()`, `GetDialogCategory()`, `GetDialogSeverity()`, `GetDialogChoice()`
- `GetPendingShotSize(bClean)`, `DidPauseGame()`
- `GetLastReportPath()`, `GetLastReportId()`, `GetReportsInFlight()`

**Style.** Colours, brushes and text styles come from `FPlaytestFeedbackStyle`. To override any subset, call `FPlaytestFeedbackStyle::Set(MyStyleSet)`. The keys are listed in `PlaytestFeedbackStyle.h`. Body text is at least 18 pt at the 1080p reference and scales with the game's DPI curve.

## Report format `playtest-feedback/1`

Each report is one zip at `Saved/<ReportSubdir>/<yyyyMMdd-HHmmss>_<id8>.zip`, with a copy of the with-HUD shot beside it as `<stem>.png`. The zip is written as `<stem>.zip.tmp` and then renamed, so a reader never sees a partial file.

| Entry | Always | Notes |
|---|---|---|
| `report.json` | yes | See below. Deflated. |
| `screenshot.png` | when captured | Frame with HUD and game UI. |
| `screenshot_clean.png` | when captured and `bCaptureCleanShot` | No Slate, HUDs hidden. |
| `log.txt` | when Log is on | Scrubbed tail of the engine log: at most `LogTailLines` lines and 4 MiB. |
| `recent.log` | when the ring has lines | The last `RingSeconds` seconds: `%+.3f f<frame> <Category>: <text>`. Scrubbed. |
| provider files | per game | Added by `OnCollectContext`. Text files are deflated. |

Fields in `report.json`:

- `schema`: `"playtest-feedback/1"`.
- `id`: lower-case UUID with hyphens.
- `created_utc`: ISO 8601 with milliseconds and `Z`.
- `category`, `severity`, `tags` (array), `message` (scrubbed, at most `MaxMessageChars` characters).
- `source`: `hotkey`, `pause_menu`, `bookmark`, `console` or `automation`.
- `build`: `{sha, branch, date, version, config}`.
- `install_id`: a random GUID kept in `GameUserSettings.ini`.
- `session_id`: one per process.
- `platform`: `{os, cpu, gpu, rhi, ram_gb, resolution, window_mode}`.
- `state`: `map`, `match_time_s`, `map_seed`, and provider sections under `state.<namespace>`.
- `perf`: `{fps:[..], frame_ms:[..], game_ms, render_ms, gpu_ms, hitches_50, worst_frame_ms}` over the last 60 one-second samples.
- `inputs`: `[{key, ago_s}]`, newest last.
- `attachments`: `[{name, bytes}]` for every other entry in the zip.
- `privacy`: `{scrubbed: true, consent_version}`.

Readers must ignore unknown fields.

## Privacy

- **Local first.** Nothing leaves the machine. The plugin ships no uploader.
- **No personal data is collected.**
  - The install id is a random GUID.
  - No platform account id, machine name, user name, IP address or MAC address is recorded.
  - Every text field is scrubbed: the message, tags, log tail, log ring, provider text attachments and string values in `state`. Scrubbing replaces:
    - user-profile paths (`<drive>:/Users/<name>/` with either slash, `/home/<name>/`, `/Users/<name>/`);
    - e-mail addresses;
    - IPv4 addresses;
    - this machine's user and computer names;
    - URL options that identify people (`?Name=`, `?Password=`, `?Token=` and similar).
- **No typed text in the input ring.** Recording stops while a text field has keyboard focus.
- **Shipping is off by default.** A game opts in with `bEnableInShipping`.
- **Retention.** At most `MaxLocalReports` reports are kept. The oldest are deleted.

## Reading reports

- **Studio Desk.** Its Reports page lists `Saved/Playtest/Feedback/*.zip`.
- **playtest-triage skill.** Run `py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py --latest 10`.

Before drawing conclusions from a report, check that its `build.sha` matches the build you are looking at. Compare `screenshot.png` with `screenshot_clean.png` to separate UI problems from world problems.

## Uploading (planned)

`OnReportWritten` is the seam for an uploader. A later, separate module (`PlaytestFeedbackUpload`) is planned. It would queue the zips and send them to a project's own backend only after a consent notice. It is not part of this version.

## Tests

The plugin ships 12 automation tests (`PlaytestFeedback.*`). Run them headless:

```powershell
UnrealEditor-Cmd.exe <Project>.uproject -ExecCmds="Automation RunTests PlaytestFeedback;Quit" -unattended -nullrhi -NoSound -nosplash -nop4 -NoLiveCoding -NoCrashDialog -multiprocess
```

Expect `12 tests performed` and no failures. The tests write only under `Saved/Automation/` and delete what they write.

## Not verified

- Console platforms.
- Steam on-screen keyboard behaviour (the `VirtualKeyboard` hook).
- Packaged Shipping builds with `bEnableInShipping`.

Original code written for this starter. Contains no Unreal Engine source.
