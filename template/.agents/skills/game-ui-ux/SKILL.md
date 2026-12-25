---
name: game-ui-ux
description: Design, implement and review a game’s first playable UI. Use from the first UI brief or v1 request through menu, settings, HUD, controller navigation, mockup and style guide work.
---

# Game UI from the first pass

Treat the first version shown to the director as a coherent, playable experience. Reserve wireframes, debug controls and layout probes for internal exploration. Keep a focused change within its requested scope. Use the full workflow for a new interface.

## Establish the player journey

Read the GDD, scope, platform, input constraints, existing build, approved references and decisions. Identify the first meaningful decision, the information needed under pressure and a common mistake. Write a short path from launch through play, pause, recovery and return. Choose one interaction specific to the game and design it in depth. In a management game this might be resolving a production shortage. In an action game it might be previewing, equipping and using a skill.

Separate approvals from proposals. Preserve an approved direction. When the direction is open, compare three genuinely different interactive concepts using the same game content, settings task and busy gameplay moment. Change composition, information hierarchy and interaction model. Make each a credible first screen with final-scale typography, original or licensed art, meaningful labels, real values or clearly identified example data and working state transitions. Use a local switcher for direct comparison. Recommend a direction with tradeoffs and ask one focused selection question. Record the director choice before treating it as approved. For an explicitly requested immediate build, proceed with a clearly stated provisional direction within the approved scope.

When the director hands over a finished mockup, build that mockup. Keep its layout, text, order and states. Put each engine screen next to the same mockup screen at the same size and list the differences. A part whose feature doesn't exist yet stays visible and says so. Never replace it with your own layout. If something can't work as drawn, show the problem and one alternative, and wait for the answer.

A menu that works can still feel like a web page. Every control answers within a frame or two with a visible change for hover, press and focus. Escape leads back one level, not through the history. Screens fade into each other over the same background. Prefer pictures, icons and one strong action over panels, small text and rows of buttons. Measure a slow menu before you restyle it.

## Set a visual standard before implementation

Derive the visual identity from the world, camera and audience. Choose a focal point and a deliberate reading order. Give the primary action visual priority, use negative space to separate groups and show secondary details on demand. Check the composition against both bright and dark gameplay. Use a consistent icon family, aligned values, legible type, purposeful art and restrained feedback for focus, confirmation and failure. Remove filler panels and decorative text. Capture an actual full-size screen and refine it before presenting v1.

Complete docs/ui-style-guide.md with the selected references, annotated screen composition, semantic colors and contrast, type scale, spacing, safe areas, component states, icon and input glyph rules, transition timings, reduced motion and concrete mappings to engine widgets or styles. Document how dense content and translated labels reflow. Use the same components in menus, overlays and HUD.

## Compare a transition in context

Find two [OpenGame UI](https://opengame.io/gui) clips for the same task and input device. Sketch the starting focus, action, feedback and return destination. Borrow a behaviour to test with original assets. Record why the other approach would fail here.

For a 3D roster, rotate the model, switch twice during the swap and immediately confirm or back out. Capture the halfway frame and final state. The visible character, name, focus and committed ID must agree before confirmation. Discard late preview loads from earlier choices. Repeat with reduced motion and a long translated name.

## Build the first playable UI

- Design the title, start or continue path, pause, resume, settings, return and safe quit around the actual game. Exit confirmations default to staying. Preserve focus and selection on return. Only offer actions the build supports.
- Build the signature game screen with real data and its complete interaction. Include preview or context, requirements, consequences, feedback, undo or recovery when appropriate. For an unavailable action show the reason and how to resolve it. Cover empty, populated, selected, focused, disabled and error states that can occur.
- Connect the HUD to live state. Distinguish permanent information from contextual prompts. Show the cost, availability and result of the primary action. Exercise the busiest approved scene and keep the play area clear.
- Implement real settings in the first playable pass. Group relevant video, audio, input and accessibility controls. On desktop consider display mode, resolution, quality or frame limit, separate supported volume channels, bindings, sensitivity, inversion, text size, subtitles and reduced motion. Select controls that make sense for this game and hardware. Explain omissions in the review. Every visible control must change the running system.
- Give settings current values, clear units, useful ranges, defaults and a predictable apply or cancel model. Preview safe changes. Revert unconfirmed display changes automatically. Validate stored values, persist choices, restart and verify the effect. Report storage errors and preserve the last valid configuration.
- Support each target input from first focus to final confirmation. Use spatial navigation, visible focus, consistent back behavior and device-aware hints. Include a button alternative to dragging. Check switching devices mid-task, modal focus containment, long labels, non-color cues, motion preferences and readable text at viewing distance.

## Review before showing v1

Run the actual build. Walk the journey and an error path with each supported input. Change and reset a real setting, relaunch, and verify both its value and effect. Capture the title, settings, signature interaction, busy HUD and recovery at a wide and a constrained target size. Inspect the captures for clipping, missing text or images, contrast, competing highlights, awkward gaps, default widgets and unclear focus. Fix the weakest screen, rerun affected checks and compare the result before handoff.

Record the revision, commands, devices, sizes, pass counts, remaining gaps and private evidence paths in docs/verification.md and the Studio Desk card. Identify simulated input and untested hardware. Keep concept review separate from playable verification. A dead control, missing settings persistence, inaccessible focus or unreadable essential state keeps the relevant work open. A compile or a concept screenshot alone cannot establish playable readiness.

## Field exercise for interrupted input

Example request: Check why closing the inventory on a controller sometimes fires the equipped action.

Field check: Hold confirm as a modal closes, then release and press again. Which action receives each edge?

For a focus bug, follow the binding, active input context, focus owner and visible response across the transition. Compare the same action after a device switch or reconnect. Check that the closing press is consumed once and leaves no stale repeat or queued gameplay action. In a crowded scene, replay the transition over the brightest background and verify the restored focus remains distinct from selection and damage cues.
