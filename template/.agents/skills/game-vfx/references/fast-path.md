# Why the fast path looks the way it does

From a study of five signature effects in a running Unreal project: one director, one machine, three days. It includes the attempts that were thrown away. Use it to judge whether a step can be skipped.

| What happened | Result | What would have been faster |
|---|---|---|
| Studies with stand-in figures outside the engine, because the brief excluded it | Thrown away | Question a brief that excludes the existing library before the first render |
| A native effect in the main project, on parts that were already approved | The first big jump, after half an hour | Start here |
| 13 rounds with fresh reviewers in ten hours | 7, 7.5, then 8 of 10 eleven times in a row | Stop after two equal scores and show the director |
| Moving concepts of the whole arc | Direction clear at once | Make them on the first day |
| About 25 small rounds with the director | Approved | Bracket amounts and fill all layers first |

## What the director had to say more than once

- Build from the existing library, in the main project, with the real hero.
- Closer to the concept. The build kept drifting towards what was easy to add.
- The layer that belongs to this power alone, on every piece and not once around everything.
- More fine layers. Without them it looks low in polygons, and no other detail matters before that.
- Build up in stages, with weight and time in the air.
- The amount of smoke: too flat, too thick, still too much, right.

## What reviewers did well and badly

A neutral brief with an overall score found hidden enemies and clips that blink. It missed that the hero stood still and that heavy pieces rose at the wrong moment. One narrow question with a comparison found those within minutes.

## Rules that held across all five

1. The hero moves first. The gesture opens, then heavy things answer.
2. Heavy things strain, break free, then gain speed. They are never fastest at the start.
3. Tear it out of something and leave a hole in its shape. Nothing fades in next to an enemy.
4. A fall gets a small lift before it and is still gaining speed at contact.
5. Light and dust start in the frame of the contact, not one later.
6. An impact needs mass: flash, light on the floor, wave, stones, mark and shake. More thin lines are not mass.
7. Lines carry wind and dust, haze only supports them. Smoke leaves early and the mark on the floor stays.
8. Broken things leave the way the power works. They never sink or just fade.
9. A flat shape seen from its edge disappears. Give the edge a bright rim for that moment.

## Technical traps

- An old frame folder looks like a new result. Delete or date the frames before each run.
- A failed material shows the default material while the film still runs. Search the log for compile errors.
- A full particle pool drops what comes last without a word. Log it once.
- A test for time greater than the hit misses the frame that equals the hit.
- When the cause is unclear, film the same frame with one layer switched off at a time. That took three minutes after a wrong guess had cost a round.
