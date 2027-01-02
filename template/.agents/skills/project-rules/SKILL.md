---
name: project-rules
description: Keep a project's agent instructions (AGENTS.md, CLAUDE.md) short enough to be read and followed. Use when agents forget agreed rules, when the file grows past 20 KB, after a milestone, or before adding another section to it.
---

# Project rules that get read

Every agent loads this file before its first step. [Codex reads 32 KB by default](https://learn.chatgpt.com/docs/agent-configuration/agents-md) across all instruction files on the path, and what comes after that is dropped. Other agents read all of it and pay for it in every session. A rule on line 900 is a rule nobody follows.

## What belongs in the file

Aim for under 20 KB. Keep a line only if most agents need it in most sessions:

- what the game is, where things live, how to build, run and test it
- standing decisions of the director that apply to all work
- mistakes that cost real time and can happen again anywhere
- one line per special area with a link: "Changing the weather? Read docs/areas/weather.md first."

Everything about one feature goes into a document next to that feature: tuning values, animation windows, test commands, the story of a fix. History goes into the devlog. A rule that a script or hook can check becomes that check.

## Shorten a file that has grown

1. Measure it in bytes and note which sections sit beyond the first 32 KB. Those are the rules agents have been missing.
2. Sort each section: keep, move, turn into a check, or outdated. Look for rules that contradict a later decision and for systems that no longer exist.
3. Move text unchanged into the area documents first. Then write the one-line link. Don't reword and move in the same step.
4. Put the rules agents break most at the top.
5. Compare old and new: every rule is in the file, in a linked document or on a short list of removed rules with the reason. Show the director that list and the two sizes.
6. Do this in a quiet moment. Other agents may be adding to the same file, so tell the coordinator, make it one commit and touch nothing else.

## Keep it short

- A finished feature adds at most one line here. Its notes go to its document.
- Before you add a rule, look for the one it replaces.
- Keep numbered feedback cases and their evidence local. If a check also applies to other games, use [feedback-to-rules](../feedback-to-rules/SKILL.md#when-another-game-could-use-the-lesson) to add the reusable check to the shared guide when authorized. Apply existing publication permission within its stated scope.
- Put agreements that spare the director repeated questions in docs/decisions.md under "Standing approvals", with their limits.

## Field exercise for forgotten rules

Example request: Our agents keep ignoring things we agreed on. Clean up AGENTS.md without losing anything.

Field check: Start a new session and ask for the three rules that matter most for a change in one area. Does it name them without searching?

Pick one rule that used to sit near the end. Ask a new session for work that rule covers and don't mention it. If the rule is still missed, it needs a clearer link or an automatic check.
