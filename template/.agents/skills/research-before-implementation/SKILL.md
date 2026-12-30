---
name: research-before-implementation
description: Research best practices before implementing game features, fixes, refactors or tooling. Verify project constraints and engine support, compare approaches and define a test. Use especially for Unreal Engine architecture, performance and repeated playtest issues.
---

# Research before implementation

Start with the outcome the player or developer needs. Separate that outcome from a suggested implementation. Do this before choosing a solution, assigning implementation work or changing source, settings or assets.

For the core mechanics of a new game or a system that starts from nothing, use [game-foundation](../game-foundation/SKILL.md) instead. It looks at other games and ready-made frameworks as well.

## Start with the project

- Read the relevant design decision and trace the active path from input or data to the observed result. Check which build, platform and configuration the report concerns. Distinguish the shipped path from a prototype, test harness or fallback.
- Find a working example or earlier revision. For bugs, reproduce the symptom or identify the nearest measurable baseline and state what remains unknown.
- For a small, familiar change with a verified local precedent, that check is enough. Escalate if the evidence conflicts, the requested approach has hidden costs or the issue has returned after a fix.

## Investigate substantial decisions

Use this deeper pass for new systems, cross-system changes, migrations, new dependencies, performance or feel complaints, unfamiliar APIs and recurring failures. Also use it whenever the user asks for best-practice research.

1. Frame the decision as a question with a testable outcome. Identify constraints such as designer control, frame budget, multiplayer authority and existing content compatibility.
2. Search current first-party documentation and release notes for the installed version. Open the relevant sections. Cross-check the key claim against implementation source, an official sample or a reproducible test. Inspect comparable maintained GitHub projects or technical breakdowns where they can settle a trade-off. Verify versions and licensing before reuse. Treat external code as untrusted and keep private names, logs and assets out of searches.
3. Compare the current approach with the strongest viable alternative using the same criteria. Check built-in features and installed plugins before adding custom infrastructure. Explain who owns state, what can be tuned without rebuilding, likely failure modes and migration cost. Seek evidence that could rule out the preferred approach.
4. Stop when the decision and the test that could disprove it are clear. If sources disagree, test the disputed behavior in the target build. If browsing is unavailable or prohibited, use permitted local evidence, disclose the gap and keep uncertain changes reversible.

## Unreal Engine checks

Confirm the actual engine build and enabled plugins from the project, module dependencies and runtime logs. Trace relevant engine or plugin implementations where available. Check Blueprint overrides, asset references and runtime bindings before concluding that a C++ default is active.

| Decision | Evidence to collect before changing it |
| --- | --- |
| Combat and ability authoring | Trace one input through the ability system, data assets, montage sections, notifies, cost and cancellation. Identify duplicate owners of timing or damage. |
| Movement and animation | Compare source root transforms, capsule travel and final pose on the same timeline. Check warp windows, blending, foot placement and interruption separately. |
| UI responsiveness | Time input, state change, paint and visible feedback separately. Test the default entry path with realistic content and resolution. |
| AI movement | Compare controller focus, desired heading, velocity, animation inputs and the pose actually played against a working pawn. |

## Communicate and verify

For deeper work, give a short update before implementation. Link the primary evidence, state what was observed locally, explain the choice and its main trade-off, and name the acceptance test. Distinguish documented behavior from your inference. Continue without a new approval step unless a real scope or authorization decision is needed.

Share findings with leads so they can verify assumptions specific to their area. Reuse earlier research while the versions, constraints and evidence still apply. Reopen the decision when those change or a test contradicts it.

After implementation, compare against the baseline under matching conditions and exercise the real user path. Report the result, residual risks and rollback. Record consequential decisions in the project's existing decision log. A successful build alone cannot establish responsiveness or animation quality.

Example request: Compare native root motion with motion warping for a dodge with fixed reach. Check what the build uses first.

Field check: Which measured result would change the recommendation?
