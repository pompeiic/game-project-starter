---
name: playtest-triage
description: Investigate a player report, intermittent bug, performance complaint or discrepancy between a capture and telemetry.
---

# Playtest Triage

Preserve original evidence privately. Make one entry per symptom with build ID, platform, save or seed, options, event time, recording start, expected behaviour, observed behaviour and confidence. Redact personal data from shared excerpts.

- Check capture settings and alternate logs if an attachment is missing. Rebuild the smallest reproducible state from the save or action sequence.
- Align recording and simulation clocks at a visible event. With a recording starting at 314.5 simulation seconds, a clip at 8 s corresponds to 322.5 s only at uninterrupted 1×. Split the timeline at pauses and speed changes.
- Separate intended rules, tuning and defects. Predict a distinguishing observation for each explanation and vary one input at a time.
- For motion, compare displacement and facing per rendered frame, phase resets, frame-time distribution and abrupt reversals over equal intervals. Replay the same route at uneven frame times.
- Record a before/after result, disposition, regression fixture and remaining manual checks. Reopen if the original symptom survives a narrower fix.

## In-game feedback reports

- Reports from the PlaytestFeedback plugin are zips in `Saved/Playtest/Feedback/*.zip` under the project root. Studio Desk lists the same files on its Reports page. The format is in [report-format.md](references/report-format.md).
- Start with `py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py --latest 10`. Add `--json` for machine-readable output.
- Read `build.sha` in `report.json` first. If it differs from the revision you are examining, do not draw a conclusion against that revision without saying so.
- Compare `screenshot.png` (with HUD and menus) with `screenshot_clean.png` (without them) to separate UI problems from world problems. A missing clean shot is tolerated; say that the comparison was not possible.
- Align `recent.log` offsets (seconds relative to the report) with `created_utc` and `state.match_time_s` before matching lines to what the screenshot shows.
- Group reports by `category` and `tags`, then by cause. Open one task per cause, not one per report, and list the report ids it covers.
- Never paste `log.txt` lines into public places such as issues, pull requests or chat without redacting them first.

## Field exercise for a suspected drop-off

Example request: Players seem to leave after the tutorial bridge. Check whether they actually failed the jump.

Field check: Of the players observed reaching the bridge on this build, how many completed it, took another route, retried or have an unknown outcome?

For a pattern across reports, compare sessions with similar opportunities and observation time. Separate repeat attempts from individual players. Mark truncated recordings and interrupted sessions as uncertain. Without comparable data, describe the observed cases and avoid estimating prevalence. Reproduce the earliest shared symptom in a disposable local state, then verify the ordinary entry path without shortcuts. Keep private data and test progress out of live services.
