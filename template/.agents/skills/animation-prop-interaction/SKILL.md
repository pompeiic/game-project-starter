---
name: animation-prop-interaction
description: Fit a rigid prop to one or two hands, refine finger and shoulder contact, and diagnose grip drift, sliding, mesh intersections or misplaced release timing.
---

# Hands and prop contact

Example request: Compare the old two-handed grip with the new one. Test whether the handle or the wrist is causing the gap.

Field check: When the tool is scaled to its equipped size, can thumb and fingers oppose each other without collapsing the wrist?

Define a local frame for the rigid prop with explicit palm anchors, significant surfaces, moving parts and release events. Distinguish the driver hand, support hand and free-hand intervals. Keep the uncorrected elbow trajectory for comparison.

Fit a shared prop transform to the observed hands. Allow a bounded amount of elbow swivel around each shoulder-to-wrist axis. Transport the bend plane as the wrist moves. Reject unreachable targets. If the stock is too long or the grip too wide, identify the geometric conflict before adding stronger constraints. Avoid stretching limbs. Preserve a matching grip for in-place and root-motion versions.

During handoffs, place the unconstrained hand at the new socket before switching parents. Keep the prop world transform continuous. Inspect the first and last frame of every constraint blend and the first visible release, then check gameplay event ownership separately.

Verify offsets after export by transforming wrists and knuckles into prop space. Check fingers, trigger, cuff, sleeve and shoulder against evaluated mesh surfaces during peak compression and on both sides of release. Distinguish desired touch, penetration and open gaps. Triangle overlap counts identify candidate frames and depend on tessellation. They do not measure penetration depth or prove clearance between samples. Record sampling intervals and unchecked objects.

## Separate fit, reach and finger timing

Measure cross sections at each palm in equipped units, including wraps and gloves. Compare equivalent sections on a working project item. Check wrist angle, thumb opposition, finger spacing and pad coverage at entry, load and release. A small minimum gap can hide a floating palm. Inspect the deformed glove from underneath.

Test the unchanged prop first. For a second take change only the local grip profile, keep the contact landmarks and fit fingers again. Preserve the mounting points, working end and lever travel. If the elbow bends unnaturally even with the prop hidden, inspect the source and arm solve first.

For a reusable finger layer, inspect the [Handcraft library](https://github.com/kevintngo/handcraft) for an analogous interaction. Map the real event times and joint names. Keep the wrist out of the mask when arm IK owns it. If the rig or handle differs, use progress through the gesture to blend between locally fitted poses. Compare with the layer muted. Check asset terms and engine compatibility before importing any pack.

## Check the thumb independently

Inspect the chain from the base of the thumb through the knuckle and last joint to the pad in prop space. Start opposition at the base. Give the thumb a continuous arc that suits its role. A support thumb may lie along the handle while the other opposes the curled fingers. Check for a reversed tip, a pinched web or a collapsed glove seam. Compare the joint directions to an observed grasp on a similar prop. See the [thumb kinematics study](https://pmc.ncbi.nlm.nih.gov/articles/PMC3940744/) for why base rotation matters.

Measure contact on the deformed glove and include trim, rails and the swept path of moving parts. A tip can meet its distance target while bending back toward the palm. Review the pad side and the silhouette at the same instant, then watch the movement through release. Use the same camera and prop dimensions for a before and after comparison. Record any diagnostic cutaways and recheck with all parts visible.
