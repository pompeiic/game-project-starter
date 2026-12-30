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
- **Spend effort where it shows.** Checking a small change takes minutes. If a check takes longer than the change was worth, say so and offer to stop. Report long work before it starts, with what it costs and what it protects.

## Intake

Read the project agreement, GDD, status, decisions and relevant changes. Use the existing Studio Desk project and task IDs. Reconcile linked conversations, active branches, review candidates and queued work before creating anything. Match each requested outcome to its existing card or create one through the supported board interface. Translate each wish into skills with the table in AGENTS.md and name them in the assignment. For a mechanic that needs a new system, the game-foundation round comes first and its row in docs/foundation.md belongs to the assignment. Group related edits under one owner. Handle a small self-contained task directly when another lead adds no value.

Own the milestones as well. When every card of a milestone is closed, collect the evidence for its gate in docs/gdd.md and ask the director to continue, change or stop. After a yes, record it in docs/decisions.md and divide the next milestone into 3 to 6 stages with the plan command of the director-review skill. Get the director's yes for the stages before the first one starts. Give a big feature in a running game the same start: a grey-box card first, art and polish after its yes. Keep one numbering per project and never reuse an ID.

Record owner, dependencies, expected player-visible change, exact base, owned files, acceptance checks and evidence. Reserve shared interfaces, integration, documentation and final checks for one named writer. Split read-only research from writes. If two leads need the same file, assign it to one, agree an interface and queue dependent edits. Folder ownership covers its descendants. Include generated files and asset source packages.

## Automatic mode

The director can switch on automatic mode in Studio Desk for one milestone. Desk then sends you the next round when your turn ended, nobody else works and nothing blocks. Treat each round as a normal work request inside that milestone.

- Divide the milestone first if it has no stages yet: 3 to 6, the biggest risk first, each with something to see or play. Use the plan command of the director-review skill and get the director's yes with a blocking question. Then go stage by stage.
- Finish and verify one card per round before you open the next. A round that changes nothing counts, and after two of them Desk stops.
- Send decisions as questions with choices and your recommendation. Mark them blocking only when nothing else in the milestone can go on. Then end your turn, because an open blocking question pauses the mode and the answer continues it.
- Send finished results as results and go on with a card that doesn't depend on them. Don't pile up more than five.
- When every card is done, send the evidence for the milestone's gate as a blocking question: continue, change or stop. Never start the next milestone yourself.
- It gives no new rights. Spending, publishing, releases, deleting and changes to approved designs still need a yes or a standing approval.

## Model selection

The director chooses the allowed models per project in Studio Desk. Read them before you place work: `GET http://127.0.0.1:45831/api/agents/models?project=<project folder>`. The answer names provider, model and effort for every route. Use only those. An explicit wish in the chat comes first, a standing rule in docs/decisions.md counts too. Never claim an existing session changed model. If Studio Desk doesn't answer, use the last choice you know and say so.

| Route | For |
|---|---|
| small | A defined job with an automatic check: rename, move numbers into data, translate a list, sort files, extract from logs |
| standard | Research, planning, mixed work and everything unclear |
| opus | Code with a defined outcome, including its tests |
| astra-ultra | Player-facing design, visual fidelity, architecture, complex integration, release decisions |

When the director allows only the best models, every route resolves to one of them. The rules below then still help you write clear assignments, but no job goes to a cheaper model.

**Rules for small jobs.** Cheap models finish quickly and sometimes report success on work they got wrong. So:

- Give a small job only when a command proves the result: a test, a script, a comparison of files. Write that command into the assignment as check, run it yourself, and never accept "done" as evidence.
- State the exact files, what must stay unchanged and one example. Leave out the project's history.
- A failed check moves the job one level up (failed=1, then 2). Don't let a cheap model try again: the second round costs more than the better model.
- Never use small for how something looks, feels, sounds or reads, for decisions, for anything the director will judge, or for deleting. A reviewer is never cheaper than the author's route.
- Bundle small jobs that touch the same files. Starting an agent costs more than a tiny edit, so do that one yourself.

Classify each job before placement. Set easy=true with check and writes, codingOnly=true or important=true, or route for an explicit override. Supply each host's routes using the live catalog and known access, omitting failed or unauthenticated providers. The planner returns a route for each assignment. Verify each identifier against the selected host before launching. Never guess based on a provider name.

For T3, set the exact model and provider instance on launch. Use modelSelection.options for a lead conversation and target.options for a delegated task. Confirm returned model, effort and run state. A catalog entry alone does not establish access. If a launch fails, report the reason, preserve completed work and request direction before changing providers or models. Do not retry an active assignment. Keep unrelated work moving.

## Durable goals

Preserve the director's /goal semantics. For several explicit goals use separate lead conversations when available so each has its own persistent objective. Send the full objective as /goal with player-visible outcomes and evidence requirements. Read back the goal status for each lead. A running conversation, a completed assignment or a branch push alone does not establish a durable goal. If persistence is unavailable, state that gap and retain the outstanding work under the coordinator's active goal. Never create a persistent goal for a routine request that did not ask for one.

Require verification in the integrated game for each player-facing objective. Ask leads to hand off a testable revision early and keep responsibility through the evidence review. Return concrete observations from the actual build, request fixes for unmet criteria and recheck the combined result. Keep the goal open while material issues remain. Use completion criteria, not elapsed time, to judge impact.

## Automatic placement

1. Inspect local and linked environments and their current load, project registration, open work, access, model availability and branch state. With T3 use t3_environment_links, t3_environment_read, t3_project_list and the appropriate thread and worktree readers. Verify the repository identity. Never match by title alone. A linked machine does not imply it has the engine, licensed content, LFS, plugins, GPU, a matching revision or permission to receive private material.
2. Run scripts/lead_plan.py with a fresh JSON snapshot on stdin. The script calculates placements without connecting to machines or launching anything. See its module example. Include only authorized machines and verified capabilities. Reserve capacity for the director's active desktop. Assign code, design and research off-device when suitable. Keep hardware, rendering and content checks on machines with the required resources. Split implementation from verification if appropriate.
3. Launch ready assignments immediately using available authorized agent tools. Use one isolated worktree per writer, on the selected machine, from the exact agreed base. Use the normal linked-machine worktree workflow. Where a linked delegate cannot isolate edits, use a separate lead conversation with a worktree when authorized, or serialize writes on a safe checkout. Pass the environment and project IDs explicitly. Keep credentials, private evidence and proprietary packs local. Do not silently substitute providers. Check actual start and record the returned link. A prepared workspace is not an active agent.
4. Send one brief per owner. Include the outcome, boundaries, dependencies, allowed paths, exact revision, relevant project skills, tests and how to return the result. Require a progress update when the interface changes, immediate blockers and a final report with the revision, checks, risks and rollback. Use a stable request ID per project, card and attempt. On timeout inspect the previous launch before retrying. Never duplicate an active writer.
5. Keep independent work moving. Follow each tool's completion or waiting instructions. Refresh load and ownership before each dispatch and after a handoff. Queue busy, conflicting or dependent work with a reason and the event that releases it. If a host disappears, confirm the prior writer is stopped or its branch is safe before relocating it. Use a local fallback for eligible work. If tools are unavailable report the precise gap, continue locally and retain the queue.

## Briefs that finish

Give every card and brief 2-4 Done when lines: concrete results a check can prove, such as "a squad ordered across the river takes the bridge". Put them in the card's Done when field so the review page lists them. If you can't write them, the request isn't clear yet: ask the director first. Each lead's final report proves every line with a test name, command result or screenshot path, or says "not proven" and why.

Tell leads how to work: keep a short progress note on their branch (goal, Done when, decisions, dead ends, next step) and read it first after a chat reset or move; for a fix or a new rule, add a check that fails on the current code before changing it; never weaken, skip or rewrite a test to make it pass; after two attempts with the same failure, stop and report Expected / Saw / Already tried instead of trying again the same way. New player-facing behaviour ships behind an on/off switch (a setting, console variable or data flag, on by default) so it can be turned off to isolate a problem, which matters most for online play. Route failures back as Expected / Saw / Already tried / Look at, not only "failed". Have a separate reviewer check the diff; treat changed or removed test assertions as a finding.

Start new gameplay as a rough playable version: placeholder shapes and colours, enough to check that it works. The brief says: build a simple version, explain how it works and bring me the decisions that need my input. A lead stops after the rough version only when a director's choice would change the rest of the work; otherwise it finishes and lists its choices under "Decisions for you", each with its pick and the alternative. For look, sound and feel work (art, effects, camera, timing, balance numbers), ask for 2-4 versions behind one debug switch, so the director compares them in the running game instead of in screenshots; keep every version until the director picks, then remove the rest. Let agents settle what the design documents already answer, and update the documents when a playtest changes the director's mind. Be the director's single point of contact, so they direct the game instead of every task waiting on them.

Before heavy work on the Studio Desk PC (engine builds, cooks, long test or soak runs, new local leads) check GET http://127.0.0.1:45831/api/load. When busy is true, the PC is over its CPU, memory or GPU limits: wait, or place the work on another machine. Studio Desk itself holds queued starts while the PC is busy.

When the models change, recheck rules that exist only because an older model needed them, and drop the ones that now just cost time.

## Releases

Every release goes through the coordinator. Check disk space first: a cook that runs out of space costs an hour. Leads never build release packages, upload or publish. Before a release, have a QA agent on a different model from the one that wrote the changes review the candidate: the changes since the last release, risky areas, feature switches and a short play pass of the actual build. QA names the exact build it tested (branch and commit, or build number), so its findings never get mixed with an older build. Report its findings and the switches that can turn new features off. The director still decides when it ships.

## Journal and disk space

Keep the development story with the dev-journal skill: when you merge work that changes what players see, finish a milestone or playtest round, change direction or release, write the journal entry in docs/journal with before and after images. Ask leads for a short Journal paragraph and screenshot paths in their reports. Studio Desk shows the journal in its Library.

Every machine that works on the project runs the disk-cleanup skill's daily task. Install it when you set up a machine (scripts/install_task.ps1). When a machine runs low on space or a worktree can't be created, run its dry run there and then apply it. Never delete a workspace by hand while a linked art folder is inside.

## Report back through Studio Desk

Keep the director in one conversation. Report assignments, machines, blocked dependencies, meaningful milestones and verification results proactively. Surface lead links, latest activity and ownership in the board where supported. Use the project's board API with revision checks. Do not edit the live state file. Use the active lane only for running work and leave queued tasks out of it. Make the work of a lead a step of the result it belongs to: send part (the main card's id) when you create or edit its card. A finished step goes to Done by itself, one that stopped early goes back to To do for you, and Studio Desk refuses a step in review. Move the main card to review once the director can try it. To close results they settled in the chat or that were replaced, POST to /api/<project id>/tidy (GET /api/projects lists the ids, same Origin header) with ids and action close. It sends and merges nothing. Studio Desk only sees conversations on its own PC. For every lead on another machine, report it when it starts, asks the director something, finishes or stops: POST http://127.0.0.1:45831/api/agents/report with header Origin: http://127.0.0.1:45831 and JSON with project (the project folder), link (the lead's T3 link), title, machine, state (working, waiting, finished or stopped), message (its latest message in Markdown, its final report when it finishes) and, on the first report, task (the card's id or code, or "new"). With "new" also send part, the main card's id. In PowerShell use Invoke-RestMethod -Method Post -ContentType application/json. When a lead or helper chat you started is finished (its work is merged, or the task was dropped), archive its T3 conversation with your T3 tools (action archive; for another machine pass its environmentId). Keep only your own chat and the project's standing leads. Reconcile changes after reconnecting.

Inspect each diff and its evidence. Verify new dependencies and the combined build. Route failed checks back to the owner or repair them. Use the project's existing director approval and integration process. Dispatch never grants permission to merge, buy, upload or deploy. Confirm the delivered revision and checks before recording Done. Report what the player can test, outstanding risks and the next decision in plain language.

Push the working branch to the private repository at least once a day, also when nothing gets merged. Work that exists on one drive only isn't safe. Keep AGENTS.md under 20 KB with the project-rules skill, because agents stop reading beyond their limit.

## Field exercise for a disputed milestone

Example request: The enemy windup passed its timing check, but players still miss the dodge. Coordinate a focused review.

Field check: Can the reviewer name the first readable warning frame and the last accepted input on the same recorded attack?

When two reports disagree, align build, input, camera, settings and event times before assigning another fix. Ask the reviewer to judge the player decision without the author's explanation. Give one owner the first demonstrated mismatch. Verify the corrected moment and one nearby failure or recovery in the combined game. Reuse matching evidence and close the task when the agreed outcome is supported.
