---
name: animation-curve-polish
description: Remove jitter, abrupt changes and loop seams while retaining intentional impact, weight, cadence and motion range in animation curves.
---

# Animation curve polish

Example request: Smooth a stuttering run while preserving its push-off, speed and time in the air.

Field check: Does the filtered correction keep the original planted interval and peak lift on both sides of the seam?

Duplicate the action and mark contact, release, maximum compression and flight. Identify which channel owns the discontinuity by comparing local rotations, world trajectories and constraint weights. Inspect the previous frame, suspect frame, next frame and the subframe interpolation. Fix invalid poles, parent switches or mirrored axes before filtering.

- Compare neighbouring unit quaternions on the same hemisphere. Use angular distances and a continuous rotation representation. Filtering wrapped Euler components independently can introduce a spin.
- Filter a correction layer first. For cyclic motion exclude the duplicate endpoint and wrap the kernel. For one-shot actions use normalized truncated windows and preserve the beginning and end. Express window width in seconds and convert to samples.
- Keep planted contacts and release frames fixed. Smooth unconstrained motion with a penalty on changes of velocity or acceleration. Re-solve the limb after moving a target. Preserve fast purposeful motion by comparing peak speed, range, event phase and silhouette with the unchanged action.
- Rebuild the duplicate endpoint, adding root travel exactly once. Examine the derivative on both sides of the seam. Inspect baked and compressed playback at native speed and a second sample cadence. Reject a smoother result that erases takeoff, contact or anticipation.

Check derivative peaks on each side of contact and the first frame after a handoff. Express speeds in units per second and compare the same time interval before and after resampling. A lower peak obtained by deleting a quick reaction is a change to the performance. Keep it as a separate candidate.
