---
name: game-vfx
description: Design, prototype, implement and profile gameplay effects, trails, particles, surfaces and impact cues. Includes optional TsubuNova previews, Unreal Engine integration and Niagara checks.
---

# Game VFX

Example request: Give the storm a clearer touchdown and a softer exit while preserving the original hit count and timing.

Field check: Cast at an enemy, empty ground and a wall from the same camera. Can you tell where the effect stopped and whether it hit?

## Define the effect

Write the player's decision first. Identify who caused the effect, its direction, the exact area at risk, the moment to respond and the sign that danger has ended. Record the current camera, exposure, distance, visible landmarks, performance target and approved visual reference. Preserve the previous treatment for comparison.

Trace one real action from input to recovery. For each visible phase, record the controlling event, time units, source socket or world transform, destination, radius and cancellation path. Gameplay owns commitment, targeting, collision, damage and cost. A visual replay must never spend resources or create a second hit.

## Build the smallest useful study

For new art direction, compare distinct silhouettes at the same scale and timing. For polish, reuse the selected concept and isolate the reported phase. Check source rights and keep private recordings, licensed assets and credentials out of third-party tools. Follow the project's own approval and spending rules.

1. Establish a readable shape with one dominant action. Check it in motion at gameplay distance before adding light, secondary fragments or camera response.
2. Connect anticipation to release. Compare width and direction immediately before and after the join. Keep a moving trail attached to its evaluated socket and leave emitted debris in the appropriate space.
3. Attach surface response to the actual hit point, normal and receiver. A glancing impact should spread along the surface. Clip or suppress a decal where it projects onto unintended geometry. Distinguish an empty-floor effect from a confirmed body hit.
4. Stop the gameplay cue at the true end. Let cosmetic motion dissipate through smaller fragments, broken edges or fading reflections. Inspect cancellation separately. A released barrier must cease to read as protection immediately.
5. Keep shared materials and modules reusable. Give each event its own age, seed and attachment. Reset timers, parameters and pooled instances on reuse, including abrupt retry and teardown.

## Translate a visual reference

Pick three instants in a permitted reference film and align them to windup, contact and recovery in the actual game. For each, record one visible property, its world-space equivalent, a proposed layer and a failure case. For instance, a white reflection that grows across water might become a surface ripple clipped by the water mask. Test a dry edge next to an immersed target. Only gameplay can declare which target conducts. A still leaves speed, depth and duration unknown.

Keep the reference clock independent of gameplay. Fit the chosen visual rhythm to existing events. Share the confirmed event identity across animation, sound and impact layers so replaying a notify cannot add a second hit. Preserve the selected silhouette when a reference invents an extra strike, camera cut or longer hang time.

## Optional TsubuNova comparison

Use this route only when a local preview can answer a specific question faster than editing the current effect. Keep the existing implementation available. Check the installed version and [MCP tool list](https://github.com/HarukiExplorer/tsubunova/blob/main/mcp/README.md) before calling tools.

- Save an editable revision. Compare candidate and control using `tsubunova_preview` at matching times, then `tsubunova_preview_multiview` for ambiguous depth. The cast preview can model travel and a hit or miss. Its authored impact time is a proposal. For a fixed viewing angle, consider a flipbook. Orbiting gameplay needs a separate depth check.
- For an engine trial, use `tsubunova_plan_export` with `engine` set to `unreal`. Review estimated geometry, volume data and shader slots. Export approved study IDs together with `tsubunova_export_ue`. Keep the source, ZIP and matching manifest private. Editable PNG cards may contain project data and shader code.
- The [UE 5.8 export](https://github.com/HarukiExplorer/tsubunova/blob/main/unreal/INSTALL.txt) provides a C++ plugin using Procedural Mesh Component and its own material. It does not generate Niagara systems. Review generated code in a disposable project before building. Follow the export's material installer and check its actual assigned material, staged volume files and cook paths. Validate uniform scale and the player-zero camera assumption against the target game. Disable editor Live Link for the final playback check.
- Drive compatible Cast clips from confirmed game events. Check `ChargeComplete()`, `Hit()` and `Cancel()` against a real early cancel and a miss. Verify the event mapping for ordinary clips separately. Compare iteration time, visible differences, runtime cost and maintenance against the current approach. A useful preview can remain a reference even when its runtime is unsuitable.

## Check the live effect

Choose the smallest matched comparison that can disprove the improvement. Use the same input, target, seed, camera and quality settings. Compare gameplay events with the effect enabled and disabled. Inspect release, contact and cleanup in the normal view. Capture consecutive frames only for motion defects. For holds, run beyond the source loop and test release. For overlapping effects, verify that the player, enemy and incoming warning remain distinguishable.

Preserve a stable cue at reduced motion and lower quality. Measure warmed CPU and GPU frame times under representative overlap without screenshot writes. Check translucency, emitter and instance counts, dynamic lights and culling. In Unreal, consult [Niagara scalability](https://dev.epicgames.com/documentation/en-us/unreal-engine/scalability-and-best-practices-for-niagara) when choosing effect types, budgets and quality overrides.

Return the selected revision, confirmed gameplay timing, first visible difference, evidence, untested paths and rollback. Distinguish preview, rendered gameplay, packaged support and art approval.
