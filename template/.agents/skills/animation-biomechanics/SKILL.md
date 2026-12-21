---
name: animation-biomechanics
description: Diagnose implausible limb bends, axial twists, stance, weight transfer and load-bearing poses in character animation. Use when joint paths or balance look wrong even if the endpoints are correct.
---

# Joint stability and load

Example request: A two-handed carry hits the sockets but the elbow snaps outward. Isolate pole, reach and skinning errors.

Field check: Does the bend stay on the same side of the limb axis through extension, including between keys?

Keep the source and previous bake. Identify the loaded side, travel direction, carried mass, foot contacts and intended style before setting limits. Review the failure at speed, then sample the surrounding frames and the same phase on the other side.

1. Compare joint centres, local rotation and the deformed surface separately. Report peak frame-to-frame local rotation using 2 acos(clamp(abs(dot(q0,q1)),0,1)) on unit quaternions. Convert to degrees per second before comparing sample rates. Check seam and midpoints. A stable bone with collapsing cloth points to skin weights or missing corrective shapes.
2. Compute the original bend vector by projecting the middle joint offset perpendicular to the uncorrected limb axis. Transport that vector as the end target moves. Close to extension blend toward adjacent reliable bends or a calibrated anatomical direction. Preserve a consistent hinge for both segments. Track signed bend direction and unsigned flexion separately.
3. For each plant, derive feasible hip height from leg lengths, horizontal reach and source flexion. Distribute adjustment across pelvis and free ankle. Keep toe-off, compression and flight in their original order. Inspect the active sole patch in travelling space. Allow the centre of mass to move beyond support during acceleration and flight.
4. Check skinned knees, boot shafts, underarms and garment overlap in silhouette and from the reverse side. Compare contact speed, peak twist, flexion range and error against the same source interval. Flag unusual values for inspection using take-specific limits.

For a constrained arm, plot the shoulder-relative elbow path before and after each solve. Record the wrist target separately. Compare the signed elbow height, forward reach and phase of peak lift. First relax the correction where it fights an accepted source, then check whether the target still lies inside the measured reach envelope. A single release frame can conceal a large detour into the pose.
