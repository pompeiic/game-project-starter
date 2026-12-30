---
name: vertical-slice
description: Turn a new game idea or milestone into a focused playable proof. Use for concept direction, a grey-box prototype in Three.js or the game engine, a short prototype plan, scope cuts and deciding whether to expand a feature.
---

# Concept and vertical slice

Start with the intended audience, platform, play duration and the experience the team wants to prove. Read approved decisions and available assets first. Mark proposals, unknowns and deliberate exclusions. Keep planning separate from implementation or publication unless requested.

## Turn the pitch into a decision

- Write a compact concept with the player's role, central tension, repeated verbs, reward for mastery and one distinctive visual or audio cue. Name a tempting feature that would undermine this direction.
- Identify the riskiest assumption. Compare the cheapest useful prototype to a representative production slice. Greybox uncertain navigation. Use actual lighting, motion or sound where the promise depends on perception. For an Unreal project prefer an isolated map and existing pawn when those preserve the question.
- Connect entry, first unprompted choice, consequence, recoverable failure and another attempt. Reuse a single location or encounter where possible. Label simulated dependencies and list what they prevent the team from claiming.
- Define evidence that would change the decision. For voluntary style swapping, compare a situation offering two viable approaches with one that forces a swap. Count optional uses and observe whether players can explain the advantage. Forced use cannot prove preference.

## Grey box first

Before art, build the loop from plain shapes and let the director play it. Choose the tool by the question the prototype has to answer.

| The open question is about | Build the grey box in |
|---|---|
| Rules, economy, unit counters, turn or wave structure, map routes, a campaign layer | One Three.js page. It starts in a browser and numbers change in seconds |
| Camera, character movement, animation, hit feel, controller response, engine physics | The target engine, in an isolated map with simple shapes |
| Both | The rules in Three.js, the feel in the engine. Report them as two results |
| Something the running game can already show | The game itself, behind a debug switch. Skip the separate prototype |

- Read docs/foundation.md, or do the [game-foundation](../game-foundation/SKILL.md) round first. Test what is new in this game, not what other games have already solved.
- Write the question and the result that would stop the idea before building.
- Build one complete round: start, a decision, a consequence, losing and trying again. Boxes, flat colours and system text are enough. Leave out menus, story, progression and effects.
- Put every tuning number in one data block with sliders or a JSON file. Give the page a restart key and a fixed seed, so two versions can be compared.
- Pin the Three.js version and keep the page in `Prototypes/<Name>/`, outside the game's source and Content.
- The director plays without an explanation. Note the first confusion, the choices they made and whether they started another round unasked.
- Carry over rules and numbers, never the prototype code. Check the numbers again in the engine. Camera distance, unit speed and collision change how they feel.

A good grey box proves that the decision is interesting. It proves nothing about combat feel, readability with real art, performance or production cost. Say so in the report.

## Divide it into stages

Before anyone builds, divide the milestone into three to six stages and get the director's yes. The director-review skill has the plan command and the format.

1. The first stage answers the riskiest question with the least work. If the answer is no, everything after it was never built.
2. Every stage ends with something to play or see, and builds on the one before. A stage of pure preparation belongs inside the one that needs it.
3. Final art, sound and polish come after the stage that proved the moment, on one place first and never everywhere at once.
4. The last stage joins everything into one uninterrupted play and measures what it cost.

The director agrees to the plan once. Finish one stage, show it as progress, then open the next without waiting for a yes. When a stage teaches you something, change the ones that follow and say what changed.

## Close the milestone

Show the evidence and ask the director for one decision: continue, change or stop. Record it with the date in docs/decisions.md. On change, name the one thing the next version tests. On stop, keep the finding and close the cards.

Return a short brief with scope, cuts, available time, dependencies and the smallest playable test. Name what result supports continuing, changing direction or stopping. Keep unobserved player reactions and unverified production costs explicit.

Example request: We have a weekend to prove that swapping combat styles is fun. Define a playable slice and the decision it should settle.

Field check: If the most expensive art and progression rewards disappear, what observable choice still makes this prototype worth another attempt?
