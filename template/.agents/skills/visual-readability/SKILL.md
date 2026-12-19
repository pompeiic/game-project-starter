---
name: visual-readability
description: Review whether players can identify threats, allies, objectives or action outcomes through overlapping world art, effects and HUD. Use when important cues disappear or point to the wrong subject.
---

# Visual readability

Define the decision and its last useful moment. Rank the signals that compete for attention in that moment. Preserve the relevant background and HUD at the intended viewing size.

1. Watch an ordinary-speed approach, then inspect the first ambiguous frame. Identify the source, direction, footprint, urgency and available response. Record where a cue appears attached to the wrong person or surface.
2. Vary one condition likely to expose the cause. Try a bright surface, another actor crossing, the normal camera moving, a dense particle layer or a larger HUD. Compare matched frames. Treat colour simulations as diagnostics and leave human recognition unverified unless observed.
3. Determine whether the signal vanishes through occlusion, low value contrast, a similar silhouette, timing or overlap. In Unreal compare the world anchor, projection and final view after camera motion. Check opacity and exposure in the actual renderer. An isolated material preview cannot prove visibility.
4. Prefer a distinct contour, motion rhythm, icon or location before adding brightness. If a world marker would label the wrong actor, preserve a clear directional fallback. Retain a visual cue with sound muted and a stable cue with motion reduced.

Return the earliest useful cue and remaining decision time for the obstructed case compared with the unobstructed one. A bigger pixel count alone cannot show that the player understood it.

Example request: Check whether players can still identify the ranged attacker when a melee enemy crosses the reticle.

Field check: Pause just before commitment. Can you identify the source, danger area and required response without relying on colour alone?
