---
name: animation-reference-matching
description: Align a performance with video and measure or correct pose, silhouette, phase and trajectory differences. Use for closer reference matching after capture or manual animation.
---

# Match animation to reference

Example request: The new aim looks right in profile but wrong from behind. Trace which source was baked and compare it with the original.

Field check: At identical event times, which joint improved in one view and got worse in another?

Keep the source independent of the animation. Record video frame rate, solver frame rate, clip offset, crop, mirror state, camera and the exact loop interval. Match by seconds and a visible event. Record repeated frames when the rates differ. Check duration and contact order before aligning poses.

Choose the comparison frame for the question. Use the stationary floor for travel, shoulders for an arm pose, and a rigid prop for grip. Establish camera axes from the solve and verify them visually on a raised hand and the near leg. Normalize scale using a stable anatomical span over a window. A per-frame crop can hide vertical bounce or drift.

Estimate image-plane error per joint with visibility weights. Report both sides and inspect peaks at contact, change of direction and occlusion. Keep observations for failed detections separate. For hidden limbs use temporal neighbours or an independent synchronized angle. A monocular projection cannot recover arbitrary depth.

Use bounded corrections to pose and prop orientation. Penalize changes to contact positions and measured timing. Compare raw solve, transfer, previous bake and corrected pose at the same instant, then play normally. A lower error on the landmarks used for fitting measures agreement with those observations only. Look for an independent failure such as mesh overlap, wrong bend direction or reduced flight.

## Protect an approved performance

Identify the file by revision or digest, action, rig, frame range, rate and an unmistakable landmark at contact. Two files can share an action name. Check the actual solver input and the final montage, including overrides. Keep the approved pose and the deployed clip as independent baselines.

Use one pair of camera transforms for all candidates. Report visible joint errors by side and the overlap of binary silhouettes as intersection area divided by union area. Inspect regional masks when the torso hides a hand. Compare at native speed and again on an event clock. A short hold can disappear in the second comparison. For single-camera material label the reverse render as a diagnostic view.
