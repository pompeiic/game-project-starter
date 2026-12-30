---
name: character-motion-capture
description: Plan or process original character motion from videos, compare pose estimates, retarget performances to project skeletons, and diagnose elbow, prop or foot contact problems before Unreal integration. Use for motion capture and clip authoring. Use game-animation for runtime movement and graph debugging.
---

# Character motion capture

Example request: Plan a two-view capture of a heavy lift. Check that the clips agree before fitting the rig.

Field check: Do the two views agree on which foot plants first, the instant of contact and the length of the prop?

## Start with the performance

Identify the move, actor proportions, handedness, load, destination skeleton, rest pose and game camera. Preserve the previous action. Separate the body performance from prop events such as string release, reload and projectile visibility. Record which sections have no source.

For generated references, use an adult performer in contrasting fitted training clothes, a simple rigid surrogate prop, a flat floor and an evenly lit, stationary full-body camera. Prefer a profile for stride and elbow height. Use three-quarter views for wrist separation and torso rotation. Generate one action per take. Inspect hands, feet, prop length, camera motion, acceleration and end frames. Independently generated views are separate performances. Only triangulate synchronized recordings of the same take.

Before a paid batch, check the endpoint, price, allowed content and authorized total. Record the input parameters and reserve each take before submission. Resume by request ID. Reconcile ambiguous requests with the provider before retrying. Keep keys, signed URLs and weights out of the project and review archive.

Text-to-motion output is a rough take. It suits rhythm and block-outs. Clean its feet and hands like a capture, and measure the worst foot slide before and after. When a move depends on a weapon, fingers or an exact hold, use animation-key-poses instead.

### What generated video is good for

One test of a generated clip, single-camera capture and clean-up on a big standing move gave this. Treat it as a first guess for your own project.

- **It works for clear, large gestures.** The capture followed the video to about a film frame, elbows were typically 6 to 11 degrees off, and the clean-up kept the speed of the main pull.
- **It fails at visible effort.** Four takes in a row looked calm and clean although the prompt asked for a struggle. A weight that tears loose needs a real performer, or the object has to show the resistance.
- **Prompt for the capture, not for beauty:** plain fitted clothes with contrasting sleeves, bare hands, no props or effects, one action, locked camera, the whole body and empty space above raised hands, about 30 degrees off the front. Hands that leave the picture are guesses.
- **Stop early.** Look at dense frame sheets before the capture and at the raw capture before the clean-up. No clean-up saves a wrong performance.
- **Keep the performance.** Hips, spine and collarbones stay as captured. Clean-up that replaces them makes the result stiff. Compare the top hand speed and the length of the main action with the raw capture, because smoothing kills a blow.
- **Replace the fingers** with your own hand poses and keep the performer's timing.
- **One take per action.** Two halves can be joined in a held pose when hips, feet and hands agree there. Never crossfade planted feet.

Set a spending limit and a number of takes before the first order.

## Isolate capture errors

- Keep original video, frame rate, raw world joints, joint names, parent table, bind transforms and units. Treat automatic contact correction as a separate derivative.
- Inspect one event at matching times. Convert frame numbers by time when the capture solver resamples. A second estimator can expose disagreement. Its detection count does not establish joint accuracy. Compare visually and downweight hidden limbs.
- Inspect raw shoulder, elbow and wrist together. Verify axis handedness, rest transforms and target segment lengths. For locomotion derive heading from travel, check it against the hips and remove floor slope separately from vertical bounce. For aiming use the raised weapon direction and a stable stance.
- Retarget body rotations first and render a plain fitted mannequin without the weapon. Preserve the unconstrained action. If an elbow is already wrong, revisit the solve, camera, occlusion and joint map before adding constraints.

## Solve contacts

Fit the prop to both observed hands. Compare required wrist offsets with the grip geometry. A rigid wrist offset can force the forearm across the face. Adjust the grip or prop before forcing the arm. Keep the captured elbow plane for short two-bone corrections, test reach against both limb lengths and examine both sides at full draw. Track elbow displacement from unconstrained FK separately from grip drift. A stationary wrist can still leave fingers through the stock.

Select a repeatable stride between equivalent extrema. Compare adjacent pose windows and cadence. Blend overlapping samples of the same phase at the seam. Estimate speed from root travel and the supporting foot. Keep one travelling action and derive an in-place counterpart. Add the cycle endpoint for export, omit it from looping video. Preserve heel rotation, toe roll and flight. Move the ankle around the active sole contact, easing the constraint out before swing. Check the actual skinned boot at the floor in travelling space. Report the contact threshold, sample count, worst and median horizontal motion, penetration and root displacement. Inspect skipped intervals for false flight.

## Keep the knee stable without losing the performance

Before moving the ankle, record the bend plane from hip, knee and ankle. Project the original hip-to-knee vector off the original hip-to-ankle axis. Near full extension this vector approaches zero, so use a stable direction from neighbouring samples and travel or anatomical facing. After moving the ankle, project that direction onto the new plane. Preserve a consistent hinge axis for thigh and shin roll. Reprojecting the old knee position against the new ankle line can reverse the bend in one frame.

Compare adjacent local quaternions with 2 acos(clamp(abs(dot(q0, q1)), 0, 1)) after normalization. Check both legs, the loop seam and the imported animation. Flag jumps against raw capture and neighbouring frames at the same sample rate. Inspect signed bend direction and mesh deformation too. A backwards knee can have the correct unsigned flexion angle. Match contact phase and compare flexion error, range, pelvis height and timing against the uncorrected transfer. Report solver disagreement separately from visual reference accuracy.

Prefer selective smoothing of swing corrections with a cyclic seam. Preserve the contact points and derive a feasible pelvis height from captured flexion and leg lengths. During flight let the ankle absorb residual reach error. Review the original cadence first, then use slow motion and a reverse view to locate pops.

## Review and handoff

Show the original take, untouched solve, unconstrained body, cleaned result and previous version at normal speed. Label any cropping, phase selection or independent playback. Preserve unedited footage separately. Review side, reverse, close and gameplay views when available. Report unresolved collisions, facial and cloth limitations and any inferred events.

For Unreal, verify skeleton compatibility, sample rate, duration, root distance, cycle closure relative to root, both grip offsets and event timing. Prefer transient import for an experiment. Runtime acceptance still requires gameplay transitions, movement ownership, multiplayer timing where relevant and actual camera review.

## Check a paired reference before fitting

Render the same rig from two orthogonal cameras, mark the floor and include a scale cue. For a synthetic reference, try both views in one frame with one shared clock. Check identity, handedness, lens, foot plants and contact order at the start, middle and end. Split-screen generation can invent different performances. If events drift, keep one as the time reference and use the other only for plausibility. A second render of the fitted rig checks depth but supplies no new observation.
