---
name: game-controls
description: Trace lost, repeated or sticky actions through bindings, input buffering, focus, remapping and device changes. Use when an action behaves differently by device, menu state or timing.
---

# Game controls

Name the intended gesture, contexts in which it is legal, and how repeat, release and interruption should work. Separate responsiveness on a legal press from an intentional denial.

## Follow one gesture

1. Trace device event, binding, active context, focused widget, trigger state, command queue, acceptance or rejection, action start and visible response. Use a shared clock or an explicit synchronization event. Distinguish injected commands from physical input.
2. In Unreal inspect the local player's Enhanced Input mapping contexts, priorities, modifiers and triggers. Check UI routing, focus and consumption before changing gameplay. Verify which of Started, Triggered, Completed and Canceled actually fire. A held Triggered event may repeat.
3. For a buffered action record the original press, time basis, eligible window, replacement rule, expiry and consumption. Test just outside and just inside the boundary. One accepted command should resolve once unless repeat is intentional. Preserve the designed timing of costs and cooldowns.
4. For interrupted holds, follow both cancellation and normal release. Decide from the game's contract whether resume requires a fresh press. Avoid synthesizing a release that fires a charged ability.

Retest the failing gesture and a normal press. For a binding change verify the displayed prompt and actual action agree after remapping. Report where the two paths diverge and whether any claim still needs a physical device.

Example request: Holding heavy while opening Pause sometimes fires a second shot on resume. Trace the extra activation.

Field check: Hold a bound action, open a menu, release inside it and return. Does gameplay resume in the intended state without an extra activation?
