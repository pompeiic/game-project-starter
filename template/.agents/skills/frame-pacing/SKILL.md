---
name: frame-pacing
description: Investigate uneven motion, hitches and input stalls despite a good average frame rate. Use for frame timing, CPU and GPU bottlenecks, presentation cadence and performance comparisons.
---

# Frame pacing

Pick a fixed route or replay and name the desired delivery cadence. Convert the target to a frame budget in milliseconds using 1000 divided by frames per second. Record build, device, refresh rate, frame cap, sync mode, resolution, upscaling and frame generation. Label editor and standalone data separately.

## Classify the symptom

- Compare a first traversal with a warm one. Record consecutive intervals, worst cluster, sample count and frames above budget. Include the median and an upper percentile for enough samples. State whether intervals represent simulation, render work or actual presentation.
- In Unreal inspect the affected frames in Timing Insights. Align game, render, RHI and GPU work where captured. Follow wait dependencies across adjacent frames. Overlapping thread durations cannot be summed into total frame time.
- For uneven frame delivery, isolate loading, shader creation, memory cleanup, pacing waits or a scene cost with one controlled change. A lower render resolution only tests work that scales with pixel count.
- For steady intervals and jerky motion, compare actor, mesh, animated socket and camera positions at the same sample time. Check update order, interpolation, quantized input and animation throttling before cutting graphics quality.

Measure without screenshot writes or a competing build. Repeat the same segment after the smallest change. Report comparable conditions, the worst remaining interval or pose discontinuity and any quality cost. Keep a single cold spike visible even if the percentile hides it.

Example request: Strafing while casting looks jerky at 120 Hz. Decide whether the renderer stalls or the pose skips.

Field check: At the first visible hitch, did frame delivery pause or did a transform repeat while frames continued to arrive?
