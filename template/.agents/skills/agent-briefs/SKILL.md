---
name: agent-briefs
description: Write the assignment for another agent so it fits the model that will do the work - goal, limits, proof, and a few lines for that model's known habits - and choose how hard it should think. Use before starting or messaging any agent, when an agent over-tests, stops too early or asks too much, and when a new model version arrives.
---

# Assignments that fit the model

The project rules are the same for every agent. An assignment adds what this job needs and at most three lines for the model that does it. More text makes it worse: strong models take every line seriously, also the ones that don't matter here.

## The assignment

1. **Goal:** what the player or the team has afterwards, and why it matters. Quote the director when their words matter.
2. **Limits:** files and folders it owns, what must stay as it is, what needs a yes.
3. **Known facts:** the exact revision, the skill to use, the approved example, what was already tried.
4. **Done when:** two to four results that a check can prove.
5. **Report:** what to send back, with proof for every line.
6. **How to work:** the lines for this model from below.

Describe the goal, not the steps. Give steps only where the order really matters, such as moving assets or a release. Write in a normal voice. Capitals and words like "critical" make current models overdo that one rule. "Think hard" and "keep going" say nothing, a clear Done when does. A rule that may never break belongs in a script or hook.

## When the result has to look or feel right

Words like "better", "more polished" or "AAA" give an agent nothing to aim at. Write these six instead:

| Line | Example |
|---|---|
| The one picture people remember | A small red cloak in front of a sea of bones |
| The feeling | Heavy but quick. It grips on stone and slides a little on leaves |
| The order of events | The foot lands, the ground gives way, dust goes out in a ring, then the camera shakes |
| Two or three numbers | A step covers 40 m and takes three seconds |
| What it must not become | Not too orange. The path stays readable |
| How to prove it | Film ten steps from street height and fix the foot that slides |

- **Grey first.** Build it with plain shapes until it is fun or feels heavy. Good trees don't save a dull track.
- **One layer per assignment:** shape, surface, surroundings, movement, light, sound. Look at it after each one. An assignment for everything at once gets everything half done.
- **Sliders for feel.** Grip, weight and timing get values the director can change while playing.
- **The last assignment is always the worst-first skill.**

The pattern comes from [published prompts](https://letxcook.com/#prompts) for browser games. They show what a good order looks like, not that one model is better. In Unreal the same order holds, with docs/foundation.md before the first step.

## Lines per model

Studio Desk sends them along: `GET http://127.0.0.1:45831/api/agents/models?project=<project folder>` returns `brief` and `effort` for every kind of work. Agents that Studio Desk starts itself already have them. Without Studio Desk copy them from here.

**Claude Opus**

- Test what you changed, once. Run the full suite once at the end and don't repeat checks that passed.
- Objections from other agents and old notes are things to check, not orders. The director's decisions and the project's limits on spending, deleting, publishing and merging always count.
- Do this job only. List other ideas in the report.

**GPT Astra**

- Finish everything that is already approved before you ask something. A question comes with the finished part next to it.
- Test what you changed. Run the full suite once at the end and don't repeat checks that passed.
- Do this job only. List other ideas in the report.

**Small models: Haiku, Luna, Terra**

- Change only the files named here.
- Run the check at the end and copy its result into the report.
- If the check fails twice, stop and report what you saw. Don't change the check.

Other models get no extra lines until we know a habit from their maker's guide or our own comparison.

A risky change, such as save files, a migration or a bug that is hard to repeat, may test as much as it needs. Say so in the assignment.

## How hard it should think

Effort is a separate setting from the model and has nothing to do with a fast mode. Don't ask for a fast mode unless the director chose it. More effort costs time and doesn't fix an unclear assignment. Use the `effort` Studio Desk returns. When a result fails its check, look at the assignment first, then raise the effort one level, then change the model.

## When a model changes

1. Read the maker's guide for the new version: [Claude](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), [Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6), [GPT](https://github.com/openai/codex/blob/main/codex-rs/skills/src/assets/samples/openai-docs/references/prompting-guide.md).
2. Remove lines that only an older version needed. A line stays only while the habit is real.
3. Try three small jobs with a hidden check, old and new lines, at least three times each. Compare passed checks first, then time. Keep the new lines only when quality is at least as good.
4. Write date, version and result below.

| Date | Compared | Result |
|---|---|---|
| 30 Dec 2026 | GPT-6.3 Astra, high against medium effort. Four small coding jobs with hidden checks, three runs each | All correct in both. Medium took about a third less time and wrote about 40 percent less. Not tested: design, visuals, planning, long jobs |
| 30 Dec 2026 | GPT-6.3 Astra at medium, without against with the lines | All correct in both. The slow full test suite ran once every time instead of sometimes twice. Total time about the same |
| 30 Dec 2026 | Claude Opus 5.6, without against with the lines | All correct in both and no clear difference in time. It handled an outdated objection from another agent correctly without help. Kept because larger jobs with many agents are where the maker describes the habit. Remove them if they never help |

## Field exercise for a slow agent

Example request: Our agents test everything five times and then stop to ask me. Fix their assignments.

Field check: Give the same small job twice, once with the lines and once without. Does it still pass the hidden check, and what did it stop doing?
