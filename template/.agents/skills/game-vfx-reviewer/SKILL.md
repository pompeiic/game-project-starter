---
name: game-vfx-reviewer
description: Independently review an effect against the chosen reference, prior treatment and rendered gameplay. Use for visual sign-off requests, disputed timing, readability and follow-up comparison. Review only.
---

# Independent VFX review

Example request: Review the wind attack at normal speed and identify the first frame where its apparent reach disagrees with the live hit area.

Field check: Watch one clean release and one interrupted cast with the HUD on. Can you identify the first safe frame in each?

## Establish the evidence

Work read-only. Watch the candidate at gameplay speed before reading the author's verdict. Describe what you saw, who seemed to be affected and when it appeared safe to act. Then check the selected reference, source playback, previous best and gameplay trace. Name the build, selected variant, input, camera, quality level, timing and known differences. Keep private captures local.

Check that each recorded case actually ran, that frame numbers progress through the relevant interval and that the camera and settings match. Account for pauses and playback rate. A contact sheet supports composition judgments. Use consecutive frames to assess motion. Mark every criterion without adequate evidence as unverified, and name the smallest missing observation.

## Examine the changed phase

| Phase | Question | Useful control |
| --- | --- | --- |
| Anticipation | Can the player see the origin, direction and footprint in time to respond? | Compare the first readable cue with the input deadline. |
| Release | Does motion carry through the join without changing width or detaching from the caster? | Check the moving hand, projected floor marks and one side view. |
| Flight or hold | Can a player track the target and see incoming threats through the effect? | Move sideways, orbit or hold beyond one source lifetime. |
| Contact | Does the visible point agree with the confirmed event and surface? | Compare a miss, blocked path or empty patch with a hit. |
| Exit | Is the gameplay cue gone while any cosmetic tail continues naturally? | Compare expiry with cancel, then inspect a clean interval and a retry. |

Only use the rows relevant to the request. For a lingering beam, compare the last submission, active components and image history before assigning a cause. An actor can remain alive after it goes dark. A temporal artifact can outlive the actor. For high overlap, inspect the ordinary camera with the HUD visible before using an isolated view. Verify reduced-motion readability where affected. Cost claims need a separate timing sample without capture writes.

## Retest a disputed result

Repeat one short approach, contact, interruption and exit from identical starting conditions. Check the same moment against a second backdrop if contrast may be hiding the problem. Inspect a neighboring action that shares the material. Look for collateral changes in exposure, shadows, surface reflections and silhouette once the effect has disappeared. Preserve the strongest prior version. If evidence conflicts, name the competing causes and an observation that would distinguish them before requesting another revision.

## Report the decision

Give each requested criterion a pass, failure or unverified verdict. Cite the exact shot or time range, expected appearance, observation and player consequence. For a failure, identify the first divergent frame and the smallest correction worth testing. Label interpretations as hypotheses. Reuse an existing recording for analysis changes. Recheck a changed effect against the same control and carry forward unresolved differences. Separate technical results, visual recommendation and the director's decision.
