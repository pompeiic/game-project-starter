---
name: game-foundation
description: Research how comparable games solve the core mechanics and which built-in engine systems, official samples and well-known frameworks already do it, before a grey box, first playable, new genre or big new mechanic is built. Use for "make a racing game", "add vehicles", "we need an inventory" and any request that would start a system from nothing.
---

# Game foundation

Nobody writes a system from nothing before they know what exists. This is the research round before a prototype. It ends in one page, one small trial and one decision. For a single fix or a technical question inside a running feature, use research-before-implementation.

## When

- **Before the grey box:** how comparable games solve the core mechanics, and which rules and numbers are known to work. The grey box tests your twist on them, not the basics everybody already knows.
- **Before the first playable:** what the engine, official samples and well-known frameworks already provide, tried in the target engine version.
- **Before every later mechanic that needs a new system.** Only for that mechanic. Reuse the page while the engine version and the goal still fit.

No gameplay code for a mechanic before its row in docs/foundation.md is filled in. Agents may work in parallel on different mechanics, one row each.

## 1. Name the mechanics

Take the three to five mechanics the game stands on from docs/gdd.md, written as what the player does: "drift through a corner and come out faster". Leave out menus, story and progression for now.

## 2. Learn from games that do it well

For each mechanic look at two or three games known for it. Prefer talks and articles by their developers, then careful breakdowns, then your own look at footage. Note what the player feels, the rule behind it, numbers if someone published them, and what players complain about. Keep fact and guess apart. Learn the principle. Names, art, levels and text of other games stay out.

## 3. Look for what exists

Search in this order and stop at the first one that carries the mechanic:

1. This project and the studio's other projects.
2. Systems and plugins that ship with the engine, for example Chaos Vehicles for driving or the Gameplay Ability System for abilities.
3. Official templates and samples from the engine maker, for example the Game Animation Sample for movement or Lyra for a shooter. For Unreal start with [starting points](references/unreal-starting-points.md).
4. Very well-known frameworks that many released games use, that have been maintained for years and have good documentation, such as Wwise or FMOD for sound. Name released games that use it, or it doesn't count.
5. Your own code on top of 2 to 4, only for what is left.

**A random store asset is not a framework.** Kits and gameplay plugins from single sellers and small repositories never become the base of a mechanic, and you don't recommend buying one, however well they fit. You may look at how they solve something. Store packs are for content: models, animations, sounds and effects. If the director names a kit themselves, check it and say honestly what depending on it means.

When the built-in system feels different from what the game needs, tune and extend it before you replace it. Arcade driving on Chaos Vehicles starts with its own settings and a small layer for drift and boost. Only a trial that failed after honest tuning justifies an own system, and docs/foundation.md says what was tried.

Check for each candidate: supported by the installed engine version, status (production ready, beta or experimental), last update, licence and AI terms, price, source included, multiplayer if the game needs it, and what it forces on the rest of the game. A page that praises it is no evidence. Buying needs the director's yes.

**Taking over a framework is a decision, too.** A big sample brings its own way of doing input, abilities, UI and saving. Take it whole when the game is close to it. Otherwise learn from it and take single parts. Never fight against its structure for a year.

## 4. Try it small

Open the best candidate in a separate project or an isolated map, never first in the game. Do the one thing the game needs most: drive the corner, land the hit, move 200 units. Measure or film it. An hour here is cheaper than a wrong base. If it fails, try the next one.

Studio Desk creates a new Unreal project with plugins for a character action game. Treat them as a proposal: switch off what this game doesn't use and switch on what the choice needs.

## 5. Write one page

Fill docs/foundation.md: one row per mechanic with how good games do it, what exists, the choice (use, extend or build), why the runner-up lost, the proof from the trial and what we make differently on purpose. Add links and the date. "Build it ourselves" needs a sentence on what was looked at and why it doesn't fit.

Then decide the structure around it with [unreal-code-structure](../unreal-code-structure/SKILL.md) and [asset-organization](../asset-organization/SKILL.md), before the first class and the first import.

## 6. Ask once

Show the director the result in plain words through the director-review skill: what we take, what we build ourselves, what it costs, and what the game would feel like, with a clip of the trial if there is one. One question with your recommendation. Record the answer in docs/decisions.md. Don't bring them a list of plugins to choose from.

Wait for the answer when it is a new game, when it costs money or when the choice changes the base of the game. For a mechanic inside approved scope that costs nothing, record the choice, tell them in one sentence and go on.

Keep the round in proportion. Half a page per mechanic is enough. When two more sources wouldn't change the choice, stop reading and try it.

Example request: We want to make an arcade racing game with drifting. What should we build on?

Field check: For every core mechanic, can you name what already exists, why you use it or not, and the trial that would have proved you wrong?
