---
name: disk-cleanup
description: Free disk space on every machine that works on this project - old agent workspaces (git worktrees), autosaves, staged builds, old release builds, screenshots, logs and crash dumps - with a daily scheduled run. Use when a disk is filling up, a worktree can't be created, when setting up a new machine for the project, or when asked to clean up workspaces or old files.
---

# Disk cleanup

Agent workspaces, editor autosaves and builds pile up fast: one Unreal worktree can hold 20 GB. `scripts/disk_cleanup.py` removes what is safe and lists the rest. Run it on every machine that works on the project. Each machine needs its own daily task, because a dashboard on one PC can't see another PC's disk.

## Run it

From the project root:

```powershell
py -3 .agents/skills/disk-cleanup/scripts/disk_cleanup.py .            # dry run: what would go
py -3 .agents/skills/disk-cleanup/scripts/disk_cleanup.py . --apply    # delete
powershell -ExecutionPolicy Bypass -File .agents/skills/disk-cleanup/scripts/install_task.ps1   # daily on this machine
```

Python 3.9 or newer and git are required. The task runs daily at 04:30, or at the next start if the machine was off. `install_task.ps1 -Remove` uninstalls it. Each run writes a report to `%LOCALAPPDATA%\GameCleanup\`, and Studio Desk shows it for projects on its PC.

## What goes

| What | Rule (default) |
|---|---|
| Agent workspaces in `.claude/worktrees`, `.codex/worktrees`, `~/.t3/worktrees/<project>` | Work is in main (local or origin, whatever branch the project folder has checked out), no uncommitted or untracked files, untouched for 3 days. The merged branch goes with it. |
| `Saved/Autosaves`, `Saved/StagedBuilds` | Older than 1 day |
| `Saved/Logs`, `Saved/Crashes` | Older than 14 days |
| `Saved/Screenshots` | Older than 30 days |
| Release builds (`builds` in the settings) | Keep the newest 2, never one changed in the last day |

It never deletes, only lists under "Needs a look":
- workspaces whose work is merged but that still have uncommitted files;
- unmerged workspaces untouched for 14 days;
- folders git no longer knows as workspaces.

Look at each one, then commit, move or delete it yourself, or ask the director when its work may matter.

Linked folders such as `Content/ThirdParty` junctions to the real art packs are unhooked, never followed. Never remove a workspace with `git worktree remove` or a recursive delete while such a link is inside, because that deletes the real packs. Use this script.

## Settings

Put `disk-cleanup.json` in the project root and commit it. All keys are optional; a key you set replaces the whole default list.

```json
{
  "worktreeDays": 3,
  "staleDays": 14,
  "mainBranch": "main",
  "folders": [
    {"path": "Saved/Autosaves", "days": 1, "each": "file"},
    {"path": "Saved/StagedBuilds", "days": 1}
  ],
  "builds": [{"path": "../MyGame-Builds", "keep": 2}]
}
```

With `"each": "file"`, a rule deletes single old files below the folder. Without it, a rule deletes whole entries directly inside the folder whose newest file is older than `days`. Folder rules only act inside the project. Build folders may be outside it.

## For the coordinator

- When you set up a machine for the project, install the task there.
- After a merge, a lead's workspace goes by itself within a few days.
- When a machine reports a full disk or "worktree add failed", run the dry run there first and report what it would free. Then run it with `--apply`.
- Bring "Needs a look" items to the director only when their work might matter.

Example request: List the largest rebuildable outputs. Give me a dry run and protect the only copy of each recording.

Field check: Could this folder contain an original, a linked asset or the last evidence of a reported issue?
