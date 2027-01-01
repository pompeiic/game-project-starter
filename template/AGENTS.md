# Project working agreement

## Choose a specialist when needed

The director speaks in wishes, not in skill names. Translate every wish into skills before you plan or edit, also when it is vague. Most wishes need more than one.

| They say something like | Use |
|---|---|
| Make a game like this, a new genre, a new big mechanic | game-foundation, then vertical-slice |
| Add a car, weapon, ability or system | game-foundation when nothing carries it yet, unreal-code-structure, then game-controls, game-feel, game-animation, game-vfx and game-audio for the parts it has |
| Upgrades, a shop, an inventory, a garage, progression | game-foundation, unreal-code-structure, game-ui-ux, game-feel |
| Better enemies, a boss, too easy, too hard | encounter-design, visual-readability, game-animation |
| A level, a city, more world | level-design, asset-pipeline, asset-organization |
| It should look better | worst-first finds and fixes the worst spots, then game-vfx, asset-pipeline, visual-readability or game-ui-ux. game-quality-audit for an independent view |
| A character, creature or movement | character-modeling, game-animation, animation-key-poses, character-motion-capture |
| A menu, HUD or map | game-ui-ux, onboarding |
| It feels wrong, dull or late | game-feel, game-controls, frame-pacing |
| It stutters, loads long or crashes | frame-pacing, loading-recovery, playtest-triage |
| Tidy up, it gets messy | unreal-code-structure, asset-organization, project-rules, disk-cleanup |
| What can I test, show me | worst-first before it is shown, playtest-handoff, director-review |
| Release, trailer, store page | release-readiness, game-marketing, dev-journal |

Write the chosen skills into each assignment and read them before the first edit. Assignments for other agents follow agent-briefs. The final report says which ones were used and what changed because of them. If no skill fits, say so and use research-before-implementation.

For a symptom choose the narrowest one. If the task spans a whole milestone or asks for an independent quality review, use [game-quality-audit](.agents/skills/game-quality-audit/SKILL.md) with the normal camera and HUD. Report findings before changes. A routine patch does not require a separate audit.

- Use game-audio for mix or sound sources and game-vfx-reviewer for independent effect review.
- For reusable assets or examples, use game-resource-index. For a move no clip covers, use animation-key-poses. For capture, compare the raw performance with character-motion-capture and animation-reference-matching.
- Use animation-prop-interaction for grips, animation-biomechanics for joints, animation-curve-polish for timing and animation-secondary-motion for cloth and equipment.
- Before integration use change-review and verification-planner.

Read only the relevant guidance, usually two to five skills per job. A coordinator splits a wish that needs more. Reuse matching evidence. Keep implementation, approval and publication separate.

## Research before implementation

Before choosing an approach or editing files for any implementation, use [research-before-implementation](.agents/skills/research-before-implementation/SKILL.md) (Claude copy in .claude/skills). This applies to coordinators and leads, including fixes and follow-ups. Check local evidence even for small edits. For substantial, unfamiliar or recurring problems, research current primary sources and compare viable approaches before writing code. Share the recommendation and how you will verify it, then proceed within the approved scope.

**Never start a system from nothing.** Before the first grey box, the first playable and every later mechanic that needs a new system, use [game-foundation](.agents/skills/game-foundation/SKILL.md): how good games solve it, what the engine's built-in systems, official samples and very well-known frameworks already do, one small trial. Kits from single sellers are never the base. The result goes into docs/foundation.md. No gameplay code for a mechanic without its row there.

In Unreal, decide module, folder, base class and data owner with [unreal-code-structure](.agents/skills/unreal-code-structure/SKILL.md) before the first class of a feature, and run its check before integration.

In Unreal, put vendor packs in `Content/ThirdParty/<Pack>/` and your own assets in `Content/<Project>/<Feature>/`. Use [asset-organization](.agents/skills/asset-organization/SKILL.md) for naming and before-and-after import checks. Follow [asset-pipeline](.agents/skills/asset-pipeline/SKILL.md) before importing or moving existing assets.

For Unreal Engine checks, coordinators, leads and specialists use [unreal-regression](.agents/skills/unreal-regression/SKILL.md) with the project's own runner. Start with affected checks and verify a positive match count.

Record the build, focused test, full test and local run commands here on first use. Verify them in a clean checkout before calling them supported.

Read docs/intent.md for the target and docs/status.md for current behaviour. Check docs/decisions.md before revisiting a constraint. Identify the owner of shared files and coordinate parallel writers. Preserve local changes.

Keep secrets, private evidence and generated output out of source control. Isolate external calls behind a testable boundary. Validate external data on read. Give persistent data a version and a migration test. Make retries safe.

Before integration run the smallest checks that exercise the failure. Report the exact revision, command, positive test count, remaining risk and rollback. Update current behaviour with the change. Record consequential decisions separately.

## Project coordination

The creative director approves scope and design decisions. The coordinator maintains the GDD, decisions, status and Studio Desk board. This role is a working agreement, not a running agent.

The director authorizes automatic lead assignment, load balancing, conflict queuing and progress reports for work requested through the coordinator. Use the game-coordinator skill in .agents/skills or .claude/skills for those requests. Do not require a separate launch instruction. Keep design, merge and publication approvals separate.

Start with docs/preproduction.md. Read docs/gdd.md and docs/status.md before planning. Ask one focused design question at a time. Record proposals separately from approved decisions. Keep private reference material local.

Work through the milestones in docs/gdd.md in order. Prove the loop in a grey box before art, polish or final UI. The vertical-slice skill says when a Three.js page is enough and when the test belongs in the target engine. At the end of a milestone show the director the evidence for its gate and ask for one decision: continue, change or stop. Record it in docs/decisions.md. After a yes, divide the next milestone into 3 to 6 stages, the biggest risk first, each with something to see or play (director-review skill, plan command). Build them one by one after the director agreed to the stages. Never start it on your own judgment.

For each card, name an owner, dependencies, expected player-visible result and verification steps. Review evidence before marking Done. End each session with current status, blockers and the next decision. Keep gameplay work out of pre-production until the director approves the prototype scope.

Use the game-ui-ux skill from the first UI brief through implementation and review. Read the local .agents/skills/game-ui-ux/SKILL.md or .claude/skills/game-ui-ux/SKILL.md. Apply it to UI v1 even when the request only says to build the menu or HUD. Follow docs/ui-style-guide.md and check the running build before presenting the first playable UI.

## Nothing gets lost

Before you work on a message from the director, put every wish in it into docs/requests.md with the [director-requests](.agents/skills/director-requests/SKILL.md) skill, also side remarks and "later". Before a final report, compare it with their message line by line and name what isn't done. After a chat reset, read that list first.

When the director rejects or corrects something, turn it into a rule for all similar work with the [feedback-to-rules](.agents/skills/feedback-to-rules/SKILL.md) skill, in the same turn. Before you show new work, run the checks for its area in docs/director-rules.md. A fault they already named once must not reach them again.

Before the first edit, name the skill for this kind of work and use what it says already exists: an approved clip, effect, screen or tool. If you can't use it, say so before you build a replacement.

## Handing over to the director

The director judges the game by playing it and may not program. Use the [playtest-handoff](.agents/skills/playtest-handoff/SKILL.md) skill whenever something is ready: how to start it, at most three things to look at, what isn't in yet. Start it the way they will before you call it ready. Keep `Play.cmd` in this folder starting the newest version. Only results they can see or play go to their review; steps stay with the coordinator.

When you need a decision, have variants or finished something visible, put it on their review page with pictures or video through the [director-review](.agents/skills/director-review/SKILL.md) skill. Don't bury it in a chat. Send a picture of longer running work now and then.

Keep this file under 20 KB with the [project-rules](.agents/skills/project-rules/SKILL.md) skill. Notes about one feature go into docs and get one link here.

## Work that finishes

Every card and brief has 2-4 Done when lines: concrete results a check can prove. Your final report proves each line with a test name, command result or screenshot path, or says "not proven" and why. Keep a short progress note on your branch (goal, Done when, decisions, dead ends, next step) and read it first after a chat reset or a move to another machine. For a fix or a new rule, add a check that fails on the current code before changing it. Never weaken, skip or rewrite a test to make it pass. After two attempts that end with the same failure, stop and report Expected / Saw / Already tried. Put new player-facing behaviour behind an on/off switch (a setting, console variable or data flag, on by default) so it can be turned off to isolate a problem.

Build new gameplay as a rough playable version first (placeholder shapes and colours are fine) and check it works before art and polish. Interface is the exception: test a new screen's function roughly yourself, but show it to the director only once it follows docs/ui-style-guide.md. Stop and report only when a director's choice would change the rest of the work; otherwise finish and list your choices under "Decisions for you", each with your pick and the alternative. For look, sound or feel work, make 2-4 versions behind one debug switch so the director can flip between them in the running game, and keep every version until they pick. Every test or playtest report names the exact build it tested (branch and commit).

Write a short Journal paragraph with before and after screenshot paths in your final report when your work changes what players see; the coordinator turns it into a docs/journal entry (dev-journal skill).

Releases go through the coordinator only. Leads never build release packages, upload or publish. Before a release a QA agent on a different model names the exact build it tested and reviews the candidate and the switches that can turn new features off; the director decides when it ships.

The important rules are also hard checks: scripts/hooks/guard.ps1, a Claude Code hook in .claude/settings.json, blocks removing a worktree or recursive deletes with a linked folder inside, merges and pushes to main from a lead worktree, and lead edits in the main checkout. When a rule matters, add its check there too.

## Background game tools

For a project with the starter's game tools installed, use the game-tools-v1 Python environment for Playwright checks of local HTML concepts. Verify native gameplay and UI in the target engine too. For trusted source parts in ArtSource, prefer the Blender assembly bridge in background mode. Keep previews under Saved. When configuring tools for a T3 project, use its project MCP API with the local command and arguments from setup. Check for an existing connection first. Keep machine settings out of version control.

## Playtest feedback

For an Unreal project, enable the PlaytestFeedback plugin in Plugins/PlaytestFeedback (add it to the .uproject Plugins list) and read its README. Bind a context provider in game code (OnCollectContext) for the state that explains a report, and a pause handler that never takes over a pause someone else owns. Put a "Send feedback" entry on a controller button in the pause menu, because a hotkey alone is not reachable from a pad. Reports are local zips in Saved/Playtest/Feedback that Studio Desk lists. Read them with the playtest-triage skill before changing code.
