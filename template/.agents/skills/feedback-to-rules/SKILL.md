---
name: feedback-to-rules
description: Turn the director's feedback into a rule for all similar work, with a measurement or a comparison picture that catches the fault before they see it again. Use when they reject or correct something, when a complaint comes back, before you show new work of the same kind, and to clean up the rules.
---

# Say it once

A director says "the hands jiggle". The agent fixes that clip, and next week another clip has jiggling hands. The fix was right, but nobody learned anything. This skill turns the remark into a rule for every similar piece, plus a check that runs before the director looks.

The wish itself stays in docs/requests.md (director-requests skill). docs/director-rules.md holds what follows from it for the next piece of work.

## Before you show something

1. Run `python scripts/rules.py for motion docs/director-rules.md` from this skill's folder, with the area you work in. It prints the rules that apply.
2. Run every Measured check on the new work. Open the picture for every By eye rule and compare.
3. Fix what fails. If you can't, say so first when you hand over: "The left knee still snaps, rule 4". Never let the director discover a known fault.

## When feedback comes in

Do this in the same turn, without being asked.

1. **Keep the evidence.** Save the rejected version and the exact moment before you repair it. Without it you can't test a check.
2. **Find the cause.** "Looks off" is a symptom. Compare the rejected version with an approved one and look for what differs.
3. **Choose the scope.** Ask where the same fault could appear next: this asset, all attacks, all characters, every screen? Take the widest scope the evidence supports. Taste about one piece ("this cape is too red") stays with that piece.
4. **Write the rule** in one sentence that a new agent can follow without the chat. Look for an existing rule first and sharpen that one.
5. **Add a check**, as described below.
6. **Tell the director in one line**: "Noted for all attacks: a knee never snaps on landing. Checked by script from now on." They can object, but they don't have to answer.

## From words to a number

| They say | Measure |
|---|---|
| Hands jiggle, it jitters | Turn per frame and changes of direction per second at that joint |
| Feet slide | Distance a planted foot travels on the ground |
| Knee or elbow snaps, looks stretched | Change of the bend per frame, smallest bend while loaded |
| Weak, no impact | Top speed of the hand or weapon and how few frames it takes, next to an approved blow |
| Icons look blurry | Source pixels against drawn pixels at the largest screen |
| Text is too big | Text height as a share of the screen, against the UI guide |
| Things float or stand in the road | Gap to the ground, overlap with the road area |
| It stutters | Frames above the time budget on the same route |
| Feels late | Time from the press to the first visible change |

Measure the rejected version **and** at least one the director approved. `python scripts/rules.py limit --bad 36 --good 20 18` says whether a limit fits between them.

- If the values overlap, this number doesn't describe the complaint. Don't move the limit until it fits. Try another number.
- One bad and one good sample give a first guess. Add every later verdict and check the limit again.
- "Approved" means the director approved this aspect. A clip they accepted for its style can still have a bad knee.
- If nothing separates them, make it a By eye rule with a good and a bad picture side by side, or a short clip for motion. That is an honest result. A made-up number is worse, because agents will trust it.

Example: a reworked throw was rejected for jiggling hands. The largest wrist turn per frame was 36 degrees on the right and 29 on the left. The source take had 20 and 30, so that number fails on the left hand. Two other numbers fit the complaint: the right wrist changed direction six times instead of three, and the hands reached less than half the source speed. Every number checked before the review had passed, because none of them looked at the wrist.

## The file

```text
No rule: 12, 31

| No | Area | Rule | From | Check | Proof | State |
|---|---|---|---|---|---|---|
| 2 | motion | A planted foot stays put, also when a hit interrupts the move | 40, 52 | `python tools/feet.py --max-cm 2` | caught roll v3 at 9 cm, passed walk v5 at 1 cm | Measured |
| 1 | ui | Headings use the game's own font, never the engine's default | 18 | docs/rules/heading.png | caught menu v1, passed menu v4 | By eye |
```

- **From** lists the lines in docs/requests.md, or the date of the remark.
- **Measured** needs a command that ran on both versions: it fails on the rejected one and passes the approved one. Without that proof it is By eye.
- **Paused** is for a rule that no longer fits. Say why under Proof.
- **No rule** lists repeated wishes that aren't a quality fault, such as a feature that isn't built yet.

`python scripts/rules.py check docs/director-rules.md` finds rules without a check or proof. Put Measured checks into the project's normal test command, so nobody has to remember them.

## When it comes back anyway

Run `python scripts/rules.py repeats docs/requests.md docs/director-rules.md`. It lists everything the director had to say more than once that has no rule yet. Start there in a running project, with the three that came back most.

If the director says no to the same point twice, more words in the rule won't help. Show two or three different versions, a mockup or a real reference, and let them point at the right one. That picture becomes the check.

If a complaint returns although a rule exists, the rule failed. Find out which it was: the check didn't run, it measured the wrong thing, or the scope was too narrow. Repair that first, then the asset. A second reminder in the text won't help.

## Keep it useful

- A new decision replaces the old rule. Never keep two that disagree.
- A row is a rule, not a diary: at most 600 characters, with one check and one proof. Cases, pictures and the history go to docs/rules/<number>.md. Agents skip rows that fill a screen, and then the complaint comes back.
- At most ten rules per area. Merge similar ones, and pause those that caught nothing for a month, except costly faults.
- Checks catch known faults. They don't make something good. Passing all of them is the ticket to the director's review, not a replacement for it.
- When merging rules, link every numbered case from the check. Compare the old and new lists by area. Every failure, check and verdict must still be retrievable.

## When another game could use the lesson

Keep the full rule and evidence in the project. If another game could use the same check, look for it in the shared skill for that area. When authorized to edit the shared guide, add the missing check or improve the existing one. Leave preferences and local thresholds in the project.

Write the public version from scratch. Describe what to observe and how to tell a failure from a pass. Use only invented examples. Keep names, dates, quotes, paths, private links, credentials, data, assets and proof out of public files.

In the starter repository, rebuild with `python build_catalogue.py` and verify with `python build_catalogue.py --check`. Inspect the full diff, including generated pages, for private details. If the director already authorized publication, the coordinator publishes within that scope without asking again. Otherwise keep the proposal local.

## Field exercise for a repeated complaint

Example request: I keep telling you the feet slide. Make sure I never have to say it again.

Field check: First verify the rule privately on rejected and approved work. Before sharing it, try two invented examples without private context. Does the same check fail one and pass the other?

Then give a new agent similar work without mentioning the complaint. It should find the rule on its own and run the check before it reports.
