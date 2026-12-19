---
name: dev-journal
description: Document the game's development from first idea to release as an illustrated journal in docs/journal - milestones, features, decisions, playtests, art passes, setbacks and releases, with before/after images. Use after a merge that changes what players see, when a milestone, playtest round or release finishes, after a big decision or change of direction, when starting the journal in an existing project (backfill from history), and when asked for a devlog, making-of, postmortem or development story.
---

# Development journal

The journal tells how the game came to be, in order, for the director, future team members, devlog and store posts, and the postmortem. It sits next to the short dated lines in `docs/devlog.md`. The devlog says what changed; the journal says why, shows it and records what was learned. Studio Desk shows `docs/journal` in the Library as the development story.

## Files

- `docs/journal/README.md`: the table of contents. Chapter 0 "The idea", then one chapter per milestone. Each chapter has a two or three sentence summary and a list of links to its entries, oldest first.
- `docs/journal/YYYY-MM-DD-short-name.md`: one entry per event.
- `docs/journal/media/`: images for entries, named after the entry (`2026-12-17-bridge-before.jpg`). Use JPG or WebP, at most 1600 px wide and about 400 KB. Copy them from screenshots; never link to files outside the repo.

## Entry

```markdown
# Rivers get stone bridges

Date: 2026-12-17 · Chapter: M5 Living world · Kind: feature
Cover: media/2026-12-17-bridge-after.jpg

What changed: two to four sentences from the player's view.

Why: the problem or goal, and who asked (playtest, director, design document).

![Before](media/2026-12-17-bridge-before.jpg)
![After](media/2026-12-17-bridge-after.jpg)

What we tried that didn't work: short, with the reason.

What we learned: one or two lessons worth keeping.

Links: PR #123 · decision 2026-12-17 in docs/decisions.md · playtest report
```

- Kinds: idea, milestone, feature, art, decision, playtest, setback, release.
- `Cover` is the image the Library shows on the entry's card; pick the clearest after image.
- Write plainly for someone who doesn't program. Name systems as the player knows them.
- No keys, private tester names, emails or anything under a license that forbids showing it. Treat everything as something that might be published.

## When to write

- **Start:** Chapter 0 from the pitch and the design document: the idea, the inspirations, the first sketch or prototype image.
- **After merges** that change what players see or how the game plays: the coordinator writes the entry when it merges. A lead's report includes a short "Journal" paragraph and its before and after screenshot paths. Small fixes, tooling and refactors go in the devlog only.
- **Milestone done:** an entry of kind milestone that sums up the chapter, plus the chapter's summary in README.md.
- **Each playtest round:** what testers saw, what surprised us, and what changed because of it.
- **Decisions and setbacks:** a change of direction, a cut feature, a failed approach. These are the most valuable entries later; don't skip them.
- **Release:** what shipped. At the final release add a making-of entry with the timeline, numbers (milestones, merged PRs, playtests, assets made) and the main lessons.

## Starting in an existing project

Backfill from history before writing new entries:
1. Read `docs/devlog.md`, `docs/decisions.md`, the design documents, milestone notes, merged PRs (`gh pr list --state merged --limit 500`) and `git log --reverse --date=short`.
2. Group them into chapters by milestone.
3. Write one entry per milestone and one per turning point, with the clearest existing screenshots (search the repo's screenshot and review folders by date).
4. Mark backfilled entries with `Backfilled from history.` under the date line.

Aim for depth over coverage: ten good entries beat a hundred thin ones.

Example request: Summarize this week's playtest changes using one before and after comparison.

Field check: Can a reader see the effect of the change and identify the tested build?
