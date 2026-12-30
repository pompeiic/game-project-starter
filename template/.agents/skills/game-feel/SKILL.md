---
name: game-feel
description: Diagnose weak, delayed or misleading moment-to-moment feedback in attacks, movement, blocks, pickups and other interactions. Use for the timing and interaction of pose, camera, sound and effects.
---

# Game feel

Name what the player should infer and when. Use a matched event with a distinct outcome as a control. Choose the fastest recording or trace that shows the disputed beat.

## Trace one action

1. Align input, acceptance, anticipation, commitment, resolved outcome and return of control. Mark the first rendered cue and audible transient. Label gameplay time and real time separately during slow motion or hit pause.
2. Scrub the first disagreement, then watch at full speed. Is the wind-up missing, does the body fail to transfer weight, is the impact masked, or does recovery end before the player sees the reaction? Isolate one channel before increasing intensity.
3. Build contrast from the result. A swing can sound on a miss. A deflection needs direction. A solid blow can change the recipient's pose before adding camera motion. Limit overlapping accents during a crowd hit. Preserve readable controls and a reduced-motion option.

In Unreal compare montage position and blend weight to the actual hit or movement result. A notify may start a swing before collision resolves. In a Gameplay Ability System project, route cosmetic responses through the existing cue path and keep authoritative changes in gameplay. Reconcile predicted and confirmed cues so one event plays once.

When tuning, replay the same action and control with the same camera. Compare cue delay, hit count and earliest legal follow-up. Report any changed rule or input window separately. Never infer physical display latency from a game trace.

## Learn from a fight you like

"Make it feel like that game" is hard to build. A recording of ten good seconds isn't. Use the director's own play, ideally at 60 frames per second with sound.

1. Cut one exchange and lay it out as a frame sheet. Note the distance between the fighters, the first readable frame of the attack, contact, reaction and the moment control returns.
2. Read the rhythm from the sound. The gaps between clashes in milliseconds give the beat of a combo and the width of a parry.
3. Write a short table: beat, their value, ours, what changes. Take timing and spacing, never animations, names or sounds.
4. Name the clips that are missing: the same enemy hit by a light and a heavy weapon, a minute of only parries, a fight against something huge.
5. Change one value, film the same exchange in your game and show both next to each other.

Camera, speed and hit pause of the other game belong to its numbers. A value that works there can feel wrong here, so the comparison decides and not the table. The idea comes from [Shawn Tenam's playbook](https://shawnos.ai/blog/ai-game-building-playbook), which includes a prompt to copy.

Example request: The heavy attack feels no stronger than a jab. Find the missing beat without changing damage or recovery.

Field check: Can you tell a clean hit, a blocked hit and a miss apart at normal speed with camera shake off?
