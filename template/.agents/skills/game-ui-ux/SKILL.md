---
name: game-ui-ux
description: Explore a game's interface direction through comparable interactive mockups and turn a director-approved concept into a verified style guide. Use for HUD, menu and controller UX concept reviews.
---

# Game UI and UX review

Read the game design, decisions, status and input constraints. Identify the player task, intended display, primary input and a failure state. Record unknowns as assumptions. Use original or licensed visual material.

1. Prepare a Studio Desk review card with the design owner, dependencies, player outcome and evidence. When a persistent goal is requested, include concept delivery, director selection and the final style guide in its objective.
2. Mock up three distinct directions for the same task and HUD state. Use the same stats, bindings and content. Vary information hierarchy and interaction as well as color. Mark example values. Include the busiest moment and show what changes when the player acts.
3. Deliver a local interactive comparison with a clear way to switch directions and states. Verify keyboard and pointer access, focus order, controller mapping, reduced motion, narrow layouts, TV readability and non-color cues. Record which devices and sizes were actually tested. Keep test captures private.
4. Explain the tradeoffs. Ask the director one focused selection question. Record their choice and any requested combination in decisions. Leave the review open until then.
5. Turn the selected design into docs/ui-style-guide.md with named tokens, type scale, spacing and safe areas, icons, components and states, navigation, input glyphs, localization, motion and accessibility rules. Include engine implementation examples, references to the chosen mockups and pass criteria. Recheck the mockups against the guide and attach evidence to the card.
6. Start with the functional baseline in docs/ui-style-guide.md. Every direction must show a real menu flow, adjustable settings with defaults and persistence, a busy HUD and recovery. Verify those interactions in the game before recommending first playable sign-off.
