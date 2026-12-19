---
name: loading-recovery
description: Diagnose slow startup, stalled transitions, checkpoint errors, retries and stale state after reload. Use for time to control and reliable recovery from failure.
---

# Loading and recovery

Define the start event and the first meaningful accepted action. Record the expected checkpoint state. Work from a disposable profile or a private copy. Preserve the original save and distinguish initial startup, ordinary reload and warm retry.

## Find the boundary

1. Timestamp request, storage read, world or scene load, required asset readiness, spawn, state restore, camera, input enable and visible response. Identify the longest dependency blocking control. Keep optional background work separate.
2. In Unreal align load and game-thread activity in Insights where available. Inspect state retained by GameInstance or subsystems across travel. Check that pending callbacks refer to the current world, profile and request.
3. Distinguish an operation being scheduled from successful completion. For an asynchronous save, verify completion and read back a disposable copy. Track committed rewards separately from transient encounter state. A late completion from an earlier attempt must not overwrite newer progress.
4. Prefer progress based on known work. For an unknown wait, communicate the stage and a safe exit when possible. Keep input transitions explicit so a dismissal press cannot trigger gameplay underneath.

Replay the slow or failed route against a successful control. Choose one relevant interruption, such as a second retry during a pending load. Check for duplicate actors, lost items, stale effects or disabled input. Report elapsed time and state integrity separately, including whether the test ever left the editor.

Example request: After retry the HUD appears immediately but movement is blocked for several seconds. Find the wait and check for duplicate state.

Field check: From Retry, when does the first legal movement change the player position, and is the restored inventory correct exactly once?
