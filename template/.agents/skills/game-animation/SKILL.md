---
name: game-animation
description: Author or diagnose character movement, attack timing, retargets, foot sliding, action blends and traversal transitions. Use when an animated pose, contact or direction disagrees with player input, AI or movement.
---

# Game animation

Example request: The roll lands before the character stops moving. Find the first frame where they disagree and test a fix against a wall.

Field check: Track the planted foot against one mark on the floor from contact through the return to steering. Does it stay on the mark while the body turns?

## Locate the first mismatch

Reproduce the move in the usual camera. Save an unchanged take with the actual rig, weapon, terrain, target and input sequence. Inspect the clip or sprite sheet separately at its authored speed. Identify what the runtime selected, including randomized variants and overrides. Save editable derivatives and leave the source intact.

Build one timeline for the faulty interval. Align the recording with a visible event and account for pauses, time dilation and skipped frames. Sample the following at the same instant.

- Input edge, action accepted, buffered command consumed, committed release, contact, cancel and control regained.
- Active sequence and section, source time, effective play rate, blend weights, bone masks and which foot carries weight.
- Desired heading, velocity, collision body, visual root, final hand or weapon socket, support transform and camera.

Compare two adjacent samples before editing. A pose jump on an unchanged movement frame points to a different owner than a smooth pose following a displaced collision body. Check update order and interpolation when only the camera view jitters.

## Choose the branch that explains the error

- **Travel.** Compare authored root deltas with actual displacement through the last moving key. Identify every source of translation and rotation. Apply each intended contribution once. For a fixed reach, adapt the moving interval to the target, keep the recovery free of extra travel and let collision stop the move. Check an early cancel for stale velocity or a second movement owner.
- **Gait.** Compare foot position in the supporting object's local frame, including rotation. For an in-place stride, estimate cycles per second from ground-relative speed divided by authored distance per cycle. Use a matching gait when cadence becomes implausible. Blend on a common contact phase. Inspect contact both before and after foot IK. Release the lock for lifts and rolls, and restore it gradually at a valid plant.
- **Facing and aim.** Compare intent, body yaw, locomotion direction, aim offset and projectile direction on a sideways step. Compare a player and an AI pawn on the same path. A strafe can face the target while traveling sideways. Check that the selected pose and controller agree on that choice.
- **Action and recovery.** Check single tap, repeat and hold separately where supported. Trace the authored entry, branch window and exit. Separate input eligibility from playback length. Watch the transition while the player starts moving. Verify that upper-body masks allow steering and that hit reactions or landing cannot replay a completed action.
- **Retarget.** Compare source and destination rest poses, bone axes, scale, contact chains, root offsets and socket orientation. For sprites compare silhouette, pivot and contact frame across directions. Isolate post-processing one layer at a time in a test instance.

## Check a multipart rig

Identify the actual spawned mesh, skeleton and attached gear. In a working copy, inspect the bind pose and rest transforms with procedural adjustments disabled. Confirm scale, joint axes, bone mapping and weight transfer at the seams. Test the deepest bend and widest reach before adding cloth or secondary motion.

Give rigid gear a stable socket and local offset. Compare the hand-to-grip transform at idle, full extension and impact. Solve the second hand against the held prop when applicable. Check for an extra weapon baked into the mesh and for an attachment transformed twice. Verify armor clearance and shadows from the reverse side during recoil. For multi-legged creatures, inspect which contacts support the body while other feet lift or seek a new surface.

## Test the blend on a marked floor

Use a grid with known spacing and fixed camera, speed and input playback. Cross walk and run thresholds in both directions. Reverse mid-stride, stop on each foot and interrupt recovery with a turn. Save the worst transition with its input time and blend weights.

Compare the planted foot against the same grid intersection and the capsule against the intended path. If both drift, inspect movement and root motion first. If only the foot slides, compare source clips with the blend and foot lock disabled one at a time. For attacks, inspect the skinned wrist, grip and weapon tip at wind-up, contact and recovery from the player camera. Replay the same input after the fix.

## Unreal application

Trace the active Animation Blueprint, montage slots, sync groups, section transitions, notifies, movement mode and final skeletal mesh. Check any gameplay ability that starts or interrupts the montage. Confirm the event reaches its gameplay owner exactly once, including a blend with another clip. Keep damage and costs with that owner.

For [root motion](https://dev.epicgames.com/documentation/en-us/unreal-engine/root-motion-in-unreal-engine), inspect extraction settings on the source and consumption in the graph and movement component. For [motion warping](https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-warping-in-unreal-engine), match the named target and window to the intended landing or contact. Record when the target freezes and check a moving or invalid target. Verify replication on an actual client when applicable.

## Return a verdict

Repeat the failing interval with one changed variable and one adjacent control, such as a miss, blocked path or canceled attack. Add a different frame cadence for timing defects. Report the first divergent sample, measured drift or timing, player-visible change, remaining uncertainty and rollback. A smooth source preview leaves the final in-game blend unverified.

For a new or reworked clip, add a blind check: a reviewer on another model sees it without a name, your notes or your grade, next to one good and one known bad clip. Look for the opposite fault too. Feet that never move in a guard or idle look as wrong as feet that slide.

If no available clip fits the move, stop repairing the wrong one and create it with animation-key-poses.
