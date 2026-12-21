---
name: animation-secondary-motion
description: Author and check follow-through for cloth panels, straps, pouches and carried equipment after the primary body motion is established. Use when attachments look rigid, float, clip or jitter.
---

# Cloth and equipment motion

Example request: The pouch swings through the belt when the character stops. Check the attachment before adding damping.

Field check: When the body stops, does the mount stay fixed while only the loose end settles?

Identify which object owns the attachment transform and where the material can bend. Keep mounts fixed in their parent space. Separate authored bones, physics and runtime sockets so each contributes once.

Measure the driver relative to its parent. A moving root can otherwise make a stationary pouch swing at constant speed. Derive a bounded response from changes in direction or loading. Delay the free end with a damped response. Heavy gear should have a different range and settling time from a loose strap. Establish timing in seconds, then sample at the destination frame rate.

For loops use periodic history without the duplicate endpoint and settle simulated motion over multiple cycles. For one-shots start from an appropriate resting state. Keep shoulder contact, gait and weapon events protected while refining the response. Apply limits in local axes. Inspect at a stop and during fast reversals for overshoot and reversed lag.

Compare body-only and layered takes at normal speed. Verify strap roots, skirt clearance at peak knee lift and the opposite side during recovery. Measure lag and inspect silhouettes at game scale. Record any visible penetration or missing runtime physics.
Compare the socket and the final mesh under slow motion and at real speed. Disable authored and simulated motion separately. If both systems move the same attachment, assign one owner or give each a distinct local contribution.
