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

## One design language on one page

A game looks inconsistent when every screen invents its own answer. Before the second screen, fill docs/ui-style-guide.md and keep it on one page, under 8 KB:

- **Idea.** One sentence about what the interface is made of in this world, such as "ink on field maps" or "brass and dark oak". Every frame, icon and sound can be tested against it.
- **Tokens.** One value per role: colours, text sizes, spacing steps, corner, line, icon style, motion times. They live once in code, in a style class or data asset. Screens use the names and never type a number or a colour.
- **Parts.** Button, tile, panel, list row, tooltip, tab, bar, dialog and notice, each with its states. A new screen is assembled from them. A missing part is added to the set first.
- **Never.** Three to five things this game doesn't do.

Replace a rule when it changes. Two golds, two canvas sizes or an "earlier design" chapter in the same guide mean there is no guide. Notes about one screen go to docs/ui/<screen>.md. When a project already has several languages, list the differences with pictures, let the director pick one, and move the screens over one at a time, starting with the one seen most.

## It must not look generated

A director who has seen many AI interfaces recognises one in a second. Check each screen for these:

- Decoration without a job: diamonds, double lines, gold dividers under every heading.
- Text that explains what one sees. Cut every sentence that isn't needed for a decision, and show a rule once, where it matters.
- The same fact twice: two clocks, a bar and a percentage, a caption under a label.
- Everything equally bright. Panels step back behind the game, one thing leads.
- Information, an available button and a locked button on the same background. They need three clearly different looks on every screen.
- A new element for every wish. "Make the progress clearer" first means a better place in what exists, such as the portrait itself, not one more bar.
- One symbol in three versions. A lock, a camp or a flag has one drawing everywhere.

**An order that worked:** two or three directions that come from the world of the game, each shown in the same real situations (nothing selected, several squads, busy queue, map, main menu). The director picks one. Then a reskin of the layout they already like, one iteration for brightness and states, and last a search for leftovers across all screens. Changing single panels without a direction took many more rounds.

## Sharp and well sized from the first version

First versions often look like a blown-up website: huge headings, soft icons, few things on screen. Prevent it with numbers.

Start with these sizes at 1920 x 1080 for a desk. A couch or handheld needs its own larger set.

| Role | Size |
|---|---|
| Page title, once per screen | 28 to 36 |
| Panel title or selected item | 20 to 24 |
| Main button, important value | 18 to 20 |
| Reading text | 16 to 18 |
| Hints, units, keys | 14 to 15 |

- Use at most five sizes. Only a title screen or a result may go larger. If a screen feels empty, show something useful or leave it calm, but don't enlarge the text.
- Take a screenshot of a shipped game in the same genre at the same resolution and compare letter height, row height and items per screen side by side. Do this before you show the first version.
- Set the reference resolution and the scaling curve once and test for double scaling. Text that is right at 1080p and huge at 1440p was scaled twice.
- Every picture needs at least twice the pixels it is drawn at on 1080p, because 4K doubles it. Never enlarge one. List them and run scripts/check_icons.py from this skill's folder.
- Draw simple symbols as vectors. Make painted icons as one set with the same light, line, padding and background, and judge them at their real size, since fine detail turns to mush at 40 pixels.
- In Unreal give UI textures the UserInterface2D compression and the UI texture group, with mipmaps where one picture is drawn much smaller. Capture in the running game at native size. Editor previews and scaled screenshots look soft by themselves.

Before the director sees it, capture 1080p and 4K, cut out one icon, one heading and one row at 100 percent, and fix what is soft, oversized or doesn't match the page. Show the screen beside the reference and the last approved screen.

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
