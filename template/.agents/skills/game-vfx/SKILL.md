---
name: game-vfx
description: Design, prototype, implement and profile gameplay effects, trails, particles, surfaces and impact cues. Covers original stills and motion studies, optional Nano Banana and Muse references, surface impacts, UE5 playback and Niagara checks.
---

# Game VFX

Example request: Use the approved ice volley as a reference. Make each shard readable from the gameplay camera and give armour, stone and water distinct impacts without changing the hit count.

Field check: Cast at a moving enemy, a wall and bare ground. Does the burst land on the right surface and frame? Does a tether stay with its target past a bystander and clear on cancel? Can you see the next attack? Toggle one layer on the same frame. Does only the marked detail disappear?

## The fast path

Follow this order for a new or reworked effect. The sections below explain single steps. [Why it looks this way](references/fast-path.md) has the evidence and the rules that held across a whole set of effects.

1. **Look for approved work.** If an approved study of this effect exists, drive that code from the live action. Never write a second version from the same parts.
2. **Settle five things before code.** The target: an approved picture and, if possible, a moving concept of the whole arc. The stage: the main project with the real hero, never a stand-in renderer. The parts from your library for each layer. The truth: what it is made of, how heavy it is, where it comes from, how it leaves. The exclusions: what the director already rejected.
   Look at how two or three released games show the same kind of power or impact, and write down what each layer does there. "Magnetic" without lines of force, bent air and metal that breaks is only a flying spike.
3. **Write the beats** in one table: time, hero, main mass, light, ground. The gesture comes first and the effect answers.
4. **Fill every layer roughly before you polish one:**

| Layer | Question |
| --- | --- |
| Source | What do the hands do, and what joins them to the effect? |
| Body | Which one shape is read at combat distance? |
| Signature | What belongs to this power alone, on every piece? |
| Fine detail | Where are the threads, grains and sparks? |
| Space and light | Where does the air bend, and what does it light on hero, enemy and floor? |
| Contact | Flash, wave, pieces and shake in the same frame, with the mass of what lands |
| Mark | What stays in the floor, in this power's own material? |
| Exit | How does each part leave? |

An empty row is the most likely next complaint.

5. **Show it within the first hour** with the director-review skill: the rough clip beside the concept, same moment, game camera. Ask what is furthest from it.
6. **Run the smallest film that answers the question:** a few frames for a moment, one clip for motion, the full set only before approval.
7. **Bracket amounts.** For too thick, too bright or too long, film a weak, a middle and a strong version and let the director choose. That replaces four rounds.
8. **Know when to stop.** Two rounds without a visible gain, or two equal scores from reviewers: go back to the concept or the director. The director's words outrank any score.

Check a clip before you show it: `python scripts/film.py contact clip.mp4 --hit 2.8 --out contact.jpg` for the contact, `compare` against the last version and the concept, and `pops` for parts that blink for one frame.

## Define the effect

Write the player's decision first. Identify who caused the effect, its direction, the exact area at risk, the moment to respond and the sign that danger has ended. Record the current camera, exposure, distance, visible landmarks, performance target and approved visual reference. Preserve the previous treatment for comparison.

Trace one real action from input to recovery. For each visible phase, record the controlling event, time units, source socket or world transform, destination, radius and cancellation path. Gameplay owns commitment, targeting, collision, damage and cost. A visual replay must never spend resources or create a second hit.

For a marked detail, freeze the same frame with camera, exposure and random seed fixed. Toggle one layer at a time. If hiding mist removes a stray streak but also erases the rim of the ice shard, restore the mist and isolate the streak within it. Compare the corrected frame with the original, then replay at speed to check the rim and hit timing.

## Choose the reference route

- **Polish an existing effect.** Reuse the approved take, camera and event timing. Change one weak phase and compare it with the strongest previous version. Go straight to a short engine replay when the question concerns sockets, collision, depth or a material.
- **Explore a new look.** Make an original still for shape, scale and colour. Animate that same composition for motion, then build a controllable local study. A sketch and an animatic work offline. For a family of powers, track the chosen reference, distinguishing motion and exclusions per power.
- **Optional paid example.** With permission for the specific services and budget, make one [Nano Banana 3 keyframe](https://fal.ai/models/google/nano-banana-3/api) and one five-second [Muse Video 2 image-to-video shot](https://fal.ai/models/meta/muse-video-2/image-to-video/api) from it. Send only an original prompt and its generated image. Keep the camera fixed, preserve scale and ask for a clean opening and ending. Keep credentials, request IDs, receipts and media private. Check for an existing result before submitting. Resume downloads after a timeout. Record failures and label a local replacement accurately. A failed request grants no new spend.
- **Choose what to carry forward.** Show the still and motion together. Record the selected take, two features to preserve and any invented hits, camera moves or timing to discard. Confirm the choice with the art owner before importing new art. A study can stay a reference.

## Turn a generated clip into a flipbook

When a generated video already has the right shape, it can become the effect itself and not only the reference. Cut out separate events such as charge, hit and burst, separate them from the background, bake each into a flipbook and play it in Niagara with sparks, trails and light on top. Drive size, colour and length by parameters.

- Start from at least 1080p. A 480p source looks soft at game distance.
- Rebuild what has to turn in space, such as a ring on the ground or a trail, as geometry or a ribbon.
- [BigdreamVFX](https://x.com/BigdreamVFX/status/2137533278014066696) took a detour through 3D splats per frame and baked those. He measured about 2.2 ms for live splats and 0.5 ms for the flipbooks in his scene on an RTX 4070. Measure your own scene.
- Test it from the side and from above. A flat card gives itself away there.
- Check the terms of the video model before the clip ships in a game.

## Build the smallest useful study

For new art direction, compare distinct silhouettes at the same scale and timing. For polish, reuse the selected concept and isolate the reported phase. Check source rights and keep private recordings, licensed assets and credentials out of third-party tools. Follow the project's own approval and spending rules.

1. Establish a readable shape with one dominant action. Check it in motion at gameplay distance before adding light, secondary fragments or camera response.
2. Connect anticipation to release. Compare width and direction immediately before and after the join. Keep a moving trail attached to its evaluated socket and leave emitted debris in the appropriate space.
3. Attach surface response to the actual hit point, normal and receiver. A glancing impact should spread along the surface. Clip or suppress a decal where it projects onto unintended geometry. Distinguish an empty-floor effect from a confirmed body hit.
4. Stop the gameplay cue at the true end. Let cosmetic motion dissipate through smaller fragments, broken edges or fading reflections. Inspect cancellation separately. A released barrier must cease to read as protection immediately.
5. Keep shared materials and modules reusable. Give each event its own age, seed and attachment. Reset timers, parameters and pooled instances on reuse, including abrupt retry and teardown.

## Give contacts a surface

Start weather effects with the moving material, the ground and the affected character. Use an overhead cloud only when it adds information, such as a moving source. For hail, vary shard lengths, facets, spacing and roll. Tie the strongest bursts to confirmed pulses. Keep gaps around the enemy's face, weapon and warning. Check that the windup fills the same width as the first volley.

| What happened | What to show | What to check |
| --- | --- | --- |
| A projectile struck armour | Locate the burst on the exposed side of the posed rig at contact. Let chips fly independently. | A collision capsule can stop short of the mesh. Adjust only the visual point. Keep the sweep, event time, damage and sound intact. |
| A shot struck stone or a wall | Orient chips and a short, broken mark to the actual hit point and normal. | Orbit the corner. A decal should stay on its receiver and avoid nearby characters. |
| A field landed on water or an edge | Make a shallow outward splash, short wet reflection or melting frost patch, bounded by supported surface. | Test an empty patch, one target inside, one outside and a ledge. Leave unsupported air clear. |
| An enemy acquired a status | Show the confirmed state on the affected body for its actual duration. | Distinguish a chill from a freeze. A missed shot must never imply either one. |

For a guard, tie the shell to the visible brace. A confirmed block can still flash when a flinch takes over. On release or interruption, break the silhouette immediately and let the fragments dissipate. Check re-entry before the old tail ends.

For a moving link, trace both ends in the last frame of the windup and the first frame of contact. Put a bystander behind the gesture in the usual camera. A charge should stay on its source until the connection forms. From then on, the same visible thread should join the caster to the intended object as either moves. Try canceling just before and just after contact. Reject a strand that appears to pick the bystander, jumps across empty space or stays attached after the link breaks.

## Translate a visual reference

Pick three instants in a permitted reference film and align them to windup, contact and recovery in the actual game. For each, record one visible property, its world-space equivalent, a proposed layer and a failure case. For instance, a white reflection that grows across water might become a surface ripple clipped by the water mask. Test a dry edge next to an immersed target. Only gameplay can declare which target conducts. A still leaves speed, depth and duration unknown.

Keep the reference clock independent of gameplay. Fit the chosen visual rhythm to existing events. Share the confirmed event identity across animation, sound and impact layers so replaying a notify cannot add a second hit. Preserve the selected silhouette when a reference invents an extra strike, camera cut or longer hang time.

## Optional TsubuNova comparison

Use this route only when a local preview can answer a specific question faster than editing the current effect. Keep the existing implementation available. Check the installed version and [MCP tool list](https://github.com/HarukiExplorer/tsubunova/blob/main/mcp/README.md) before calling tools.

- Save an editable revision. Compare candidate and control using `tsubunova_preview` at matching times, then `tsubunova_preview_multiview` for ambiguous depth. The cast preview can model travel and a hit or miss. Its authored impact time is a proposal. For a fixed viewing angle, consider a flipbook. Orbiting gameplay needs a separate depth check.
- For an engine trial, use `tsubunova_plan_export` with `engine` set to `unreal`. Review estimated geometry, volume data and shader slots. Export approved study IDs together with `tsubunova_export_ue`. Keep the source, ZIP and matching manifest private. Editable PNG cards may contain project data and shader code.
- The [UE 5.8 export](https://github.com/HarukiExplorer/tsubunova/blob/main/unreal/INSTALL.txt) provides a C++ plugin using Procedural Mesh Component and its own material. It does not generate Niagara systems. Review generated code in a disposable project before building. Follow the export's material installer and check its actual assigned material, staged volume files and cook paths. Validate uniform scale and the player-zero camera assumption against the target game. Disable editor Live Link for the final playback check.
- Drive compatible Cast clips from confirmed game events. Check `ChargeComplete()`, `Hit()` and `Cancel()` against a real early cancel and a miss. Verify the event mapping for ordinary clips separately. Compare iteration time, visible differences, runtime cost and maintenance against the current approach. A useful preview can remain a reference even when its runtime is unsuitable.

## Prove the change in UE5

1. Trace one real ability activation through its [animation notify or window](https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-notifies-in-unreal-engine), release, hit result and end. In a gameplay ability system, let the ability own cost, targeting and interruption. Consume each confirmed contact once, even if a visual strike has several branches.
2. Run the smallest relevant drill on a prepared build. Record the selected effect, loaded materials, real socket, event identity, normal gameplay camera and HUD. Compare against the previous version with matched input. A preview or compile alone leaves appearance unverified.
3. For a contact change, inspect release, first visible impact and the harmless tail. Check [decal reception](https://dev.epicgames.com/documentation/en-us/unreal-engine/decal-materials-in-unreal-engine) on the visible surface. For timing, use consecutive frames around the transition and replay at normal speed. Check that canceled or retried actions leave no live cue.
4. Give the [independent reviewer](https://pompeiic.github.io/game-project-starter/#game-vfx-reviewer) the candidate, control, reference, event trace and known camera differences. Reuse matching evidence. Expand to neighboring powers only for shared changes or a suspected regression.

## Check fire and smoke against damage timing

Capture ignition, travel, impact, active ground damage and fading smoke against the same background. Overlay the damage footprint and mark its final active frame. Ask a player when it is safe to cross. If lingering smoke still signals danger, remove the hot edge at expiry and replay with smoke alone. Check that the next enemy tell survives the overlap.

## Choose additional checks

For a change to gameplay integration, compare event counts and timing with the effect enabled and disabled. Match the input, target, seed, camera and quality settings. For holds, run beyond the source loop and test release. For overlapping effects, verify that the player, enemy and incoming warning remain distinguishable.

Preserve a stable cue at reduced motion and lower quality. Measure warmed CPU and GPU frame times under representative overlap without screenshot writes. Check translucency, emitter and instance counts, dynamic lights and culling. In Unreal, consult [Niagara scalability](https://dev.epicgames.com/documentation/en-us/unreal-engine/scalability-and-best-practices-for-niagara) when choosing effect types, budgets and quality overrides.

Return the selected revision, confirmed gameplay timing, first visible difference, evidence, untested paths and rollback. Distinguish preview, rendered gameplay, packaged support and art approval.
