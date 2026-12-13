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
