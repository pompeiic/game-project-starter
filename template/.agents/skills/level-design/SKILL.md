---
name: level-design
description: Plan or review playable spaces, traversal routes, collision, cover, landmarks and camera clearance. Use for greyboxes, combat arenas and final environment passes.
---

# Level design

Start from player scale and purpose. Mark entry, first decision, destination, risk, alternate route and recovery point. Measure the actual character shape, speed, step and jump limits, weapon reach and gameplay camera. Use these to size the blockout.

## Walk the route

- Approach each decision without debug overlays. Record what directs the eye and the first place the exit, threat or landing zone disappears. Inspect the reverse angle and the camera after a fast turn.
- Probe the tightest passage, ramp seam or ledge with ordinary movement and the action that stresses it. Compare the visible silhouette to movement collision, cover queries, projectile traces, camera obstruction and AI navigation independently.
- In Unreal inspect the relevant collision responses and shapes, the intended navigation agent and any traversal links. Compare a capsule sweep to the actual movement result. A visible navigation path alone cannot establish pawn or camera clearance.
- At cover, test what each side can see and hit from the expected heights. Include a shot from the weapon origin if aiming uses a different viewpoint. Check that the player can leave cover under pressure.

Prioritize route and camera corrections before decorative changes. Preserve intentional shortcuts. After a geometry change, revisit the failing approach and its nearest alternative under normal lighting. Record the location, facing, actor type, measured clearance and remaining uncertainty.

Example request: Review the training room for misleading cover and places where the chase camera loses the player.

Field check: Can you take the same route in both directions without an invisible snag, camera cut or unexpected exposed flank?
