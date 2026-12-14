# Project working agreement

Record the build, focused test, full test and local run commands here on first use. Verify them in a clean checkout before calling them supported.

Read docs/intent.md for the target and docs/status.md for current behaviour. Check docs/decisions.md before revisiting a constraint. Identify the owner of shared files and coordinate parallel writers. Preserve local changes.

Keep secrets, private evidence and generated output out of source control. Isolate external calls behind a testable boundary. Validate external data on read. Give persistent data a version and a migration test. Make retries safe.

Before integration run the smallest checks that exercise the failure. Report the exact revision, command, positive test count, remaining risk and rollback. Update current behaviour with the change. Record consequential decisions separately.

## Project coordination

The creative director approves scope and design decisions. The coordinator maintains the GDD, decisions, status and Studio Desk board. This role is a working agreement, not a running agent.

The director authorizes automatic lead assignment, load balancing, conflict queuing and progress reports for work requested through the coordinator. Use the game-coordinator skill in .agents/skills or .claude/skills for those requests. Do not require a separate launch instruction. Keep design, merge and publication approvals separate.

Start with docs/preproduction.md. Read docs/gdd.md and docs/status.md before planning. Ask one focused design question at a time. Record proposals separately from approved decisions. Keep private reference material local.

For each card, name an owner, dependencies, expected player-visible result and verification steps. Review evidence before marking Done. End each session with current status, blockers and the next decision. Keep gameplay work out of pre-production until the director approves the prototype scope.

Use the game-ui-ux skill from the first UI brief through implementation and review. Read the local .agents/skills/game-ui-ux/SKILL.md or .claude/skills/game-ui-ux/SKILL.md. Apply it to UI v1 even when the request only says to build the menu or HUD. Follow docs/ui-style-guide.md and check the running build before presenting the first playable UI.

## Background game tools

For a project with the starter's game tools installed, use the game-tools-v1 Python environment for Playwright checks of local HTML concepts. Verify native gameplay and UI in the target engine too. For trusted source parts in ArtSource, prefer the Blender assembly bridge in background mode. Keep previews under Saved. When configuring tools for a T3 project, use its project MCP API with the local command and arguments from setup. Check for an existing connection first. Keep machine settings out of version control.
