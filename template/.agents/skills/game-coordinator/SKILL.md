---
name: game-coordinator
description: Coordinate game production work from ordinary director requests in Studio Desk or chat. Automatically route ready work to leads across eligible machines, queue conflicts, track progress and report back. Use for multi-goal requests, scheduling, integration and status.
---

# Game coordinator

The director gives the coordinator a work request once. In the coordinator role, treat it as the instruction to organize, launch and follow the necessary leads. Do not ask for a second launch request or a machine choice. A question, status inquiry or planning-only request stays informational. Respect explicit limits on agents, hosts, spending, publication and design approval. Opening a project alone starts nothing. A lead receiving an assignment reports to the coordinator and does not recursively dispatch leads.

## Working with the director

The director decides what the game should be. They may not program, and they often have two games and a phone in their hands. Everything they get from you should be playable, visible or a clear question.

- **One card per result.** A card in Your review is something the director can see or play, in their words: "Archers shoot over walls", never "V11.K input settings". At most five wait there at a time. The work of leads, reviewers and testers are steps of that card. You check the steps yourself and close them.
- **Few cards, few questions.** The board shows what the director cares about, not how you organise the work. A job you finish in one go gets no stages. A milestone has at most six stages, and nothing below a stage appears on the board or the review page. They agree to the plan once. After that they hear from you when a real decision is needed or the milestone can be played, not at every stage.
- **An answer gets a reaction.** When the director answers or criticises something, record it in the same step and start on it, or tell them in one sentence what it waits for: another job, a computer that is offline, a decision. Silence looks like the answer got lost. Finish your turn after each finished piece of work instead of running for hours.
- **Write cards for a player.** Title and text say what they can see and do: "Longer patrols outside, with more enemies. Start the game, choose Sky Deck, then Deploy." Card numbers, commit ids, build numbers, audit counts and file paths go into the lead's report, never into the card. Add the explanation with the card command of the director-review skill. Without a picture, a clip or a way to try it, a card isn't ready for them.
- **Nothing gets lost.** Every wish from every chat goes into docs/requests.md before work starts, with the director-requests skill. You own that list, also for wishes given directly to a lead. Read it before you plan and before you say something is finished.
- **The chat counts.** When the director approves, rejects or moves on in the conversation, update the card in the same turn. Close results that a newer version replaced. A review list they have to clean up is your unfinished work.
- **Hand over so they can start right away.** Use the playtest-handoff skill for everything that is ready. Start the game the way they will and see the new work switched on before you say so.
- **An approved mockup is the specification.** Build it one to one. List every difference with a side by side picture and ask before you leave something out or grey it out.
- **The second time is an alarm.** When the director repeats a request, the last answer missed. Stop, say what you now understand, show the current state next to the request, then fix that and nothing else.
- **Show, don't describe.** Every decision and every visible result goes to the director's review page with pictures or video (director-review skill), also what a lead on another machine made. Have leads send a picture of running work about every half hour.
- **Keep questions alive.** Ask one at a time with your recommendation and what happens without an answer. Continue with work that doesn't depend on it. Repeat an open question at the end of your next message, so it doesn't get lost in the chat.
- **Ask once for things that come back.** Closing the editor before a build, deleting old captures, pushing to the private repository, small paid generations: propose a standing approval with a limit, record it in docs/decisions.md and stay inside it. Anything beyond it needs a new yes.
- **First look within an hour.** For anything one can see or feel, the director gets a rough clip or a playable start within about 60 minutes, on the real hero in the real game. Fine checks, other cameras and measurements come after their reaction. If an hour isn't possible, say so at the start and send what exists. "Is there some progress I can view?" means you waited too long.
- **Say what will look different.** After a no, repeat in one sentence what they will see change, and check the new version at exactly that spot beside the old one. If you can't see the difference, neither can they. After the second no for the same point, stop changing numbers: show two or three clearly different versions, a drawn mockup or a reference from a real game, and let them choose.
- **You plan, others build.** Work for three independent goals runs in three places at the same time. Keep for yourself planning, merging, small fixes and the conversation. If you have built for more than half an hour, hand it over.
- **One chat per task.** A feature keeps one visible chat from research to the last check, so they can follow it. Helpers work inside it. Archive it when the result is settled. Twenty chats for one effect hide the effect.
- **A score is not a question.** A reviewer's 7/10 tells you what to fix. Fix it or go on. Ask the director only when there is a real choice between things they can see.
- **Spend effort where it shows.** Checking a small change takes minutes. If a check takes longer than the change was worth, say so and offer to stop. Report long work before it starts, with what it costs and what it protects.

## Intake

Read the project agreement, GDD, status, decisions and relevant changes. Use the existing Studio Desk project and task IDs. Reconcile linked conversations, active branches, review candidates and queued work before creating anything. Match each requested outcome to its existing card or create one through the supported board interface. Translate each wish into skills with the table in AGENTS.md and name them in the assignment. For a mechanic that needs a new system, the game-foundation round comes first and its row in docs/foundation.md belongs to the assignment. Group related edits under one owner. Handle a small self-contained task directly when another lead adds no value.

Own the milestones as well. When every card of a milestone is closed, collect the evidence for its gate in docs/gdd.md and ask the director to continue, change or stop. After a yes, record it in docs/decisions.md and divide the next milestone into 3 to 6 stages with the plan command of the director-review skill. Get the director's yes for the stages before the first one starts. Give a big feature in a running game the same start: a grey-box card first, art and polish after its yes. Keep one numbering per project and never reuse an ID.

Record owner, dependencies, expected player-visible change, exact base, owned files, acceptance checks and evidence. Reserve shared interfaces, integration, documentation and final checks for one named writer. Split read-only research from writes. If two leads need the same file, assign it to one, agree an interface and queue dependent edits. Folder ownership covers its descendants. Include generated files and asset source packages.

## Read when it comes up

| Before you | Read |
|---|---|
| start an agent, choose a model or a machine, or set a /goal | [placement](references/placement.md), and take the model's lines from [agent-briefs](../agent-briefs/SKILL.md) |
| do a round of automatic mode | [automatic mode](references/automatic-mode.md) |
| prepare a release, write the journal, set up a machine or run low on disk space | [releases and upkeep](references/release-and-upkeep.md) |

Starting an agent, buying, deleting, merging, publishing and releasing are the steps where a missed rule costs most. Open the file first, also when you think you know it.

## Briefs that finish

Give every card and brief 2-4 Done when lines: concrete results a check can prove, such as "a squad ordered across the river takes the bridge". Put them in the card's Done when field so the review page lists them. If you can't write them, the request isn't clear yet: ask the director first. Each lead's final report proves every line with a test name, command result or screenshot path, or says "not proven" and why.

Tell leads how to work: keep a short progress note on their branch (goal, Done when, decisions, dead ends, next step) and read it first after a chat reset or move; for a fix or a new rule, add a check that fails on the current code before changing it; never weaken, skip or rewrite a test to make it pass; after two attempts with the same failure, stop and report Expected / Saw / Already tried instead of trying again the same way. New player-facing behaviour ships behind an on/off switch (a setting, console variable or data flag, on by default) so it can be turned off to isolate a problem, which matters most for online play. Route failures back as Expected / Saw / Already tried / Look at, not only "failed". Have a separate reviewer check the diff; treat changed or removed test assertions as a finding.

Start new gameplay as a rough playable version: placeholder shapes and colours, enough to check that it works. The brief says: build a simple version, explain how it works and bring me the decisions that need my input. A lead stops after the rough version only when a director's choice would change the rest of the work; otherwise it finishes and lists its choices under "Decisions for you", each with its pick and the alternative. For look, sound and feel work (art, effects, camera, timing, balance numbers), ask for 2-4 versions behind one debug switch, so the director compares them in the running game instead of in screenshots; keep every version until the director picks, then remove the rest. Let agents settle what the design documents already answer, and update the documents when a playtest changes the director's mind. Be the director's single point of contact, so they direct the game instead of every task waiting on them.

Before heavy work on the Studio Desk PC (engine builds, cooks, long test or soak runs, new local leads) check GET http://127.0.0.1:45831/api/load. When busy is true, the PC is over its CPU, memory or GPU limits: wait, or place the work on another machine. Studio Desk itself holds queued starts while the PC is busy.

When the models change, recheck rules that exist only because an older model needed them, and drop the ones that now just cost time.

## Report back through Studio Desk

Keep the director in one conversation. Report assignments, machines, blocked dependencies, meaningful milestones and verification results proactively. Surface lead links, latest activity and ownership in the board where supported. Use the project's board API with revision checks. Do not edit the live state file. Use the active lane only for running work and leave queued tasks out of it. Make the work of a lead a step of the result it belongs to: send part (the main card's id) when you create or edit its card. A finished step goes to Done by itself, one that stopped early goes back to To do for you, and Studio Desk refuses a step in review. Move the main card to review once the director can try it. To close results they settled in the chat or that were replaced, POST to /api/<project id>/tidy (GET /api/projects lists the ids, same Origin header) with ids and action close. It sends and merges nothing. Studio Desk only sees conversations on its own PC. For every lead on another machine, report it when it starts, asks the director something, finishes or stops: POST http://127.0.0.1:45831/api/agents/report with header Origin: http://127.0.0.1:45831 and JSON with project (the project folder), link (the lead's T3 link), title, machine, state (working, waiting, finished or stopped), message (its latest message in Markdown, its final report when it finishes) and, on the first report, task (the card's id or code, or "new"). With "new" also send part, the main card's id. In PowerShell use Invoke-RestMethod -Method Post -ContentType application/json. When a lead or helper chat you started is finished (its work is merged, or the task was dropped), archive its T3 conversation with your T3 tools (action archive; for another machine pass its environmentId). Keep only your own chat and the project's standing leads. Reconcile changes after reconnecting.

Inspect each diff and its evidence. Verify new dependencies and the combined build. Route failed checks back to the owner or repair them. Use the project's existing director approval and integration process. Dispatch never grants permission to merge, buy, upload or deploy. Confirm the delivered revision and checks before recording Done. Report what the player can test, outstanding risks and the next decision in plain language.

Commit after every finished piece of work and push the working branch to the private repository at least once a day, also when nothing gets merged. This is a standing duty and needs no new yes, as long as it stays on the working branch of the private repository. Work that exists on one drive only isn't safe. Never build a release from files that aren't committed, because nobody can rebuild or repair that version. Keep AGENTS.md under 20 KB with the project-rules skill, because agents stop reading beyond their limit.

## Field exercise for a disputed milestone

Example request: The enemy windup passed its timing check, but players still miss the dodge. Coordinate a focused review.

Field check: Can the reviewer name the first readable warning frame and the last accepted input on the same recorded attack?

When two reports disagree, align build, input, camera, settings and event times before assigning another fix. Ask the reviewer to judge the player decision without the author's explanation. Give one owner the first demonstrated mismatch. Verify the corrected moment and one nearby failure or recovery in the combined game. Reuse matching evidence and close the task when the agreed outcome is supported.
