---
name: loading-recovery
description: Design loading screens and verify time to control. Use for Unreal map travel, same-world transitions, slow startup, retry, checkpoint errors and stale state after defeat.
---

# Loading and recovery

Define the start event and the first meaningful accepted action. Record the expected checkpoint state. Work from a disposable profile or a private copy. Preserve the original save and distinguish initial startup, ordinary reload and warm retry.

## Find the boundary

1. Timestamp request, storage read, world or scene load, required asset readiness, spawn, state restore, camera, input enable and visible response. Identify the longest dependency blocking control. Keep optional background work separate.
2. In Unreal align load and game-thread activity in Insights where available. Inspect state retained by GameInstance or subsystems across travel. Check that pending callbacks refer to the current world, profile and request.
3. Distinguish an operation being scheduled from successful completion. For an asynchronous save, verify completion and read back a disposable copy. Track committed rewards separately from transient encounter state. A late completion from an earlier attempt must not overwrite newer progress.
4. Prefer progress based on known work. For an unknown wait, communicate the stage and a safe exit when possible. Keep input transitions explicit so a dismissal press cannot trigger gameplay underneath.

Replay the slow or failed route against a successful control. Choose one relevant interruption, such as a second retry during a pending load. Check for duplicate actors, lost items, stale effects or disabled input. Report elapsed time and state integrity separately, including whether the test ever left the editor.

## Build an Unreal loading screen

Trace one real route first. Find the existing viewport owner, the call doing the expensive work and the moment input becomes useful. Check plugin versions against the installed engine. Keep licensed plugin source and project art out of public templates.

| Route | Implementation | Check |
| --- | --- | --- |
| Before a world exists | Use the engine preload screen or a compatible startup plugin. Use only assets available during that startup phase. | Cold launch outside PIE. Look for an uncovered black frame at handoff. |
| Blocking map travel | If the game thread stalls, prepare a standalone Slate widget with [MoviePlayer](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MoviePlayer/FLoadingScreenAttributes) before the load. Keep world objects out of loading-thread paint code. | Inspect the real game process. Check the transition to viewport UI after travel. |
| World readiness | Inspect the CommonLoadingScreen plugin in [Epic's Lyra sample](https://dev.epicgames.com/documentation/en-us/unreal-engine/lyra-sample-game-in-unreal-engine). Configure the project widget and let one manager own input and visibility. | Check local controller, possession, camera, critical assets and any required network state. |
| Room changes without map travel | Register a loading task before construction. Give Slate a frame to show the destination. Split or stream long work where possible. | Prove the screen was visible before the blocking step. A map delegate alone misses this route. |

Use the destination name, a short status and a high-contrast activity cue. Use measured progress only when the denominator is known. A game-thread animation freezes during synchronous work. Test with reduced motion and at the smallest supported resolution.

Keep the task alive for the current request. Release it once on success, error, cancellation or teardown. Reject late completions from a previous world or attempt. Make failed loads recoverable. Balance pause, input blockers and cursor ownership. A paused world may never tick a pending transition. Avoid waiting on a HUD draw that the loading screen itself suppresses.

## Prove the player regained control

1. Compare a clean entry, a retry and a return after lethal damage. Exercise the real results buttons. Preserve earned rewards and the selected loadout.
2. With a reused pawn, inspect health, downed tags, held reactions, physics, root motion, movement mode and queued input. Use the existing gameplay reset path. Leave unrelated input locks intact.
3. Record when the screen appeared, when the destination became ready and when control returned. Press move and turn, measure displacement and camera change, then activate a destination interaction. Look for a carried dismissal press or a duplicate reward.
4. Repeat with a missing dependency or cancelled request. Report cold and warm timings separately and identify which launch modes were actually tested.

Example request: Add a loading screen to map travel and room changes. Verify that returning after defeat restores movement and keeps earned rewards.

Field check: Did the screen appear before work blocked, and when did the first legal movement actually move the player after defeat?
