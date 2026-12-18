# Report format `playtest-feedback/1`

The PlaytestFeedback plugin writes one zip per report at `<ProjectSavedDir>/Playtest/Feedback/<yyyyMMdd-HHmmss>_<id8>.zip`. The time in the name is local time. A copy of the with-HUD screenshot sits beside the zip as `<stem>.png`. The zip is written as `<stem>.zip.tmp` and then renamed, so a reader never sees a partial file.

## Entries

| Entry | Always | Notes |
|---|---|---|
| `report.json` | yes | See below. Deflated. |
| `screenshot.png` | when captured | Frame with HUD and game UI. Studio Desk shows this one. |
| `screenshot_clean.png` | when captured and `bCaptureCleanShot` | No Slate, HUDs hidden. Missing when the clean capture is off, timed out or was excluded in the dialog. |
| `log.txt` | when the Log toggle is on | Scrubbed tail of the engine log: at most `LogTailLines` lines and 4 MiB. |
| `recent.log` | when the log ring has lines | The last `RingSeconds` seconds of selected log lines, one per line as `%+.3f f<frame> <Category>: <text>`. The first number is seconds relative to the moment the report was taken (negative is earlier). Scrubbed. |
| provider files | per game | Added by the game's context provider. Names match `[a-z0-9_.-]{1,64}`. Text files are deflated and scrubbed. |

## `report.json` fields

Fields Studio Desk requires are marked **D**.

| Field | Content |
|---|---|
| `schema` | `"playtest-feedback/1"`. Readers reject other values. |
| `id` **D** | Lower-case UUID with hyphens. |
| `created_utc` **D** | ISO 8601 UTC with milliseconds, for example `2026-01-31T12:00:00.250Z`. |
| `category` **D** | One of the game's category ids, `bookmark` or `other`. Unknown ids become `other`. |
| `severity` | One of the game's severity ids or `note`. Unknown ids become `note`. |
| `tags` | Array of quick-tag ids. |
| `message` **D** | Free text, scrubbed, at most `MaxMessageChars` characters. May be empty. |
| `source` | `hotkey`, `pause_menu`, `bookmark`, `console` or `automation`. |
| `build` **D** (`sha`) | `{sha, branch, date, version, config}` from the project's git `HEAD` at build time, or `unknown`. |
| `install_id` | A random GUID kept in `GameUserSettings.ini`. Never a platform account id. |
| `session_id` | A GUID per game process. |
| `platform` | `{os, cpu, gpu, rhi, ram_gb, resolution, window_mode}`. |
| `state` **D** (`map`) | `map` (without the PIE prefix), `match_time_s` (world time unless the game overrides it), `map_seed` when known, and game sections under `state.<namespace>`, for example `state.mygame`. |
| `perf` | `{fps:[..], frame_ms:[..], game_ms, render_ms, gpu_ms, hitches_50, worst_frame_ms}` over the last 60 one-second samples. |
| `inputs` | `[{key, ago_s}]`, newest last. Key and button presses only; nothing is recorded while a text field has focus. |
| `attachments` | `[{name, bytes}]` for every other entry in the zip. |
| `privacy` | `{scrubbed: true, consent_version}`. |

Readers must ignore unknown fields.

## Privacy

- Reports stay on the machine unless a separate uploader is installed and the player consented.
- Text is scrubbed at write time: user-profile paths become `<drive>:/Users/<user>/` (or `/home/<user>/`), e-mail addresses `<email>`, IPv4 addresses `<ip>`, and the machine's user and computer names `<user>` and `<machine>`. URL options such as `?Name=` and `?Password=` are removed.
- Scrubbing is pattern-based. Treat `log.txt` and provider files as private evidence and redact before quoting them anywhere public.

## Reading safely

Treat a report zip as untrusted input. `scripts/feedback_digest.py` reads members in memory without extracting, refuses JSON above 8 MiB, caps text members, ignores member names with path separators and rejects any other schema version for that zip only.
