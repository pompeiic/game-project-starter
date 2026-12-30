# Models, machines and launches

Part of the game-coordinator skill.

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

## Automatic placement

1. Inspect local and linked environments and their current load, project registration, open work, access, model availability and branch state. With T3 use t3_environment_links, t3_environment_read, t3_project_list and the appropriate thread and worktree readers. Verify the repository identity. Never match by title alone. A linked machine does not imply it has the engine, licensed content, LFS, plugins, GPU, a matching revision or permission to receive private material.
2. Run scripts/lead_plan.py with a fresh JSON snapshot on stdin. The script calculates placements without connecting to machines or launching anything. See its module example. Include only authorized machines and verified capabilities. Reserve capacity for the director's active desktop. Assign code, design and research off-device when suitable. Keep hardware, rendering and content checks on machines with the required resources. Split implementation from verification if appropriate.
3. Launch ready assignments immediately using available authorized agent tools. Use one isolated worktree per writer, on the selected machine, from the exact agreed base. Use the normal linked-machine worktree workflow. Where a linked delegate cannot isolate edits, use a separate lead conversation with a worktree when authorized, or serialize writes on a safe checkout. Pass the environment and project IDs explicitly. Keep credentials, private evidence and proprietary packs local. Do not silently substitute providers. Check actual start and record the returned link. A prepared workspace is not an active agent.
4. Send one brief per owner. Include the outcome, boundaries, dependencies, allowed paths, exact revision, relevant project skills, tests and how to return the result. Require a progress update when the interface changes, immediate blockers and a final report with the revision, checks, risks and rollback. Use a stable request ID per project, card and attempt. On timeout inspect the previous launch before retrying. Never duplicate an active writer.
5. Keep independent work moving. Follow each tool's completion or waiting instructions. Refresh load and ownership before each dispatch and after a handoff. Queue busy, conflicting or dependent work with a reason and the event that releases it. If a host disappears, confirm the prior writer is stopped or its branch is safe before relocating it. Use a local fallback for eligible work. If tools are unavailable report the precise gap, continue locally and retain the queue.

## Durable goals

Preserve the director's /goal semantics. For several explicit goals use separate lead conversations when available so each has its own persistent objective. Send the full objective as /goal with player-visible outcomes and evidence requirements. Read back the goal status for each lead. A running conversation, a completed assignment or a branch push alone does not establish a durable goal. If persistence is unavailable, state that gap and retain the outstanding work under the coordinator's active goal. Never create a persistent goal for a routine request that did not ask for one.

Require verification in the integrated game for each player-facing objective. Ask leads to hand off a testable revision early and keep responsibility through the evidence review. Return concrete observations from the actual build, request fixes for unmet criteria and recheck the combined result. Keep the goal open while material issues remain. Use completion criteria, not elapsed time, to judge impact.
