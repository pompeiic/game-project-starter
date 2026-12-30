# Releases, journal and disk space

Part of the game-coordinator skill.

## Releases

Every release goes through the coordinator. Check disk space first: a cook that runs out of space costs an hour. Leads never build release packages, upload or publish. Before a release, have a QA agent on a different model from the one that wrote the changes review the candidate: the changes since the last release, risky areas, feature switches and a short play pass of the actual build. QA names the exact build it tested (branch and commit, or build number), so its findings never get mixed with an older build. Report its findings and the switches that can turn new features off. The director still decides when it ships.

## Journal and disk space

Keep the development story with the dev-journal skill: when you merge work that changes what players see, finish a milestone or playtest round, change direction or release, write the journal entry in docs/journal with before and after images. Ask leads for a short Journal paragraph and screenshot paths in their reports. Studio Desk shows the journal in its Library.

Every machine that works on the project runs the disk-cleanup skill's daily task. Install it when you set up a machine (scripts/install_task.ps1). When a machine runs low on space or a worktree can't be created, run its dry run there and then apply it. Never delete a workspace by hand while a linked art folder is inside.
