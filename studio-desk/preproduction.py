"""Shared pre-production defaults for Studio Desk and the portable starter."""

from pathlib import Path
import shutil
import subprocess

COORDINATOR_SKILL = """---
name: game-coordinator
description: Coordinate game production work from ordinary director requests in Studio Desk or chat. Automatically route ready work to leads across eligible machines, queue conflicts, track progress and report back. Use for multi-goal requests, scheduling, integration and status.
---

# Game coordinator

The director gives the coordinator a work request once. In the coordinator role, treat it as the instruction to organize, launch and follow the necessary leads. Do not ask for a second launch request or a machine choice. A question, status inquiry or planning-only request stays informational. Respect explicit limits on agents, hosts, spending, publication and design approval. Opening a project alone starts nothing. A lead receiving an assignment reports to the coordinator and does not recursively dispatch leads.

## Intake

Read the project agreement, GDD, status, decisions and relevant changes. Use the existing Studio Desk project and task IDs. Reconcile linked conversations, active branches, review candidates and queued work before creating anything. Match each requested outcome to its existing card or create one through the supported board interface. Group related edits under one owner. Handle a small self-contained task directly when another lead adds no value.

Record owner, dependencies, expected player-visible change, exact base, owned files, acceptance checks and evidence. Reserve shared interfaces, integration, documentation and final checks for one named writer. Split read-only research from writes. If two leads need the same file, assign it to one, agree an interface and queue dependent edits. Folder ownership covers its descendants. Include generated files and asset source packages.

## Model selection

Use these defaults for new coordinator sessions and lead assignments. Honor the director's explicit model, provider or effort first. Respect the host's launch permissions. Never claim an existing session changed model.

- Astra High for routine coordination, planning, research and mixed work.
- Astra Ultra for important or high-impact work, including major player-facing design, visual fidelity, architecture, complex integration and release decisions.
- Opus through Claude Hub in T3 for entirely coding-based tasks with a defined outcome, including implementation and its tests. This takes precedence over importance. A visual judgment or design brief remains mixed work even when implementation involves code.

Classify each job before placement. Mark important work with important=true and code-only work with codingOnly=true. Use route for an explicit override. Supply each host's routes using the live catalog and known access, omitting failed or unauthenticated providers. The planner returns a route for each assignment. Resolve astra-high and astra-ultra to GPT-6.3 Astra with reasoningEffort high or ultra, and opus to Claude Opus 5.5 with provider default effort. In T3 use Claude Hub (claude-hub) for Opus. Outside T3 use the project's configured Opus provider. Verify each identifier against the selected host before launching. Use an explicit route matching any other director-specified configuration. Never guess based on a provider name.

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

Every release goes through the coordinator. Leads never build release packages, upload or publish. Before a release, have a QA agent on a different model from the one that wrote the changes review the candidate: the changes since the last release, risky areas, feature switches and a short play pass of the actual build. QA names the exact build it tested (branch and commit, or build number), so its findings never get mixed with an older build. Report its findings and the switches that can turn new features off. The director still decides when it ships.

## Journal and disk space

Keep the development story with the dev-journal skill: when you merge work that changes what players see, finish a milestone or playtest round, change direction or release, write the journal entry in docs/journal with before and after images. Ask leads for a short Journal paragraph and screenshot paths in their reports. Studio Desk shows the journal in its Library.

Every machine that works on the project runs the disk-cleanup skill's daily task. Install it when you set up a machine (scripts/install_task.ps1). When a machine runs low on space or a worktree can't be created, run its dry run there and then apply it. Never delete a workspace by hand while a linked art folder is inside.

## Report back through Studio Desk

Keep the director in one conversation. Report assignments, machines, blocked dependencies, meaningful milestones and verification results proactively. Surface lead links, latest activity and ownership in the board where supported. Use the project's board API with revision checks. Do not edit the live state file. Use the active lane only for running work, return finished candidates to review and leave queued tasks out of the active lane. Studio Desk only sees conversations on its own PC. For every lead on another machine, report it when it starts, asks the director something, finishes or stops: POST http://127.0.0.1:45831/api/agents/report with header Origin: http://127.0.0.1:45831 and JSON with project (the project folder), link (the lead's T3 link), title, machine, state (working, waiting, finished or stopped), message (its latest message in Markdown, its final report when it finishes) and, on the first report, task (the card's id or code, or "new"). In PowerShell use Invoke-RestMethod -Method Post -ContentType application/json. When a lead or helper chat you started is finished (its work is merged, or the task was dropped), archive its T3 conversation with your T3 tools (action archive; for another machine pass its environmentId). Keep only your own chat and the project's standing leads. Reconcile changes after reconnecting.

Inspect each diff and its evidence. Verify new dependencies and the combined build. Route failed checks back to the owner or repair them. Use the project's existing director approval and integration process. Dispatch never grants permission to merge, buy, upload or deploy. Confirm the delivered revision and checks before recording Done. Report what the player can test, outstanding risks and the next decision in plain language.
"""


def coordinator_files():
    return {
        "unreal-regression/SKILL.md": (
            Path(__file__).resolve().parents[1] / "template/.agents/skills/unreal-regression/SKILL.md"
        ).read_text("utf8"),
        "research-before-implementation/SKILL.md": (
            Path(__file__).resolve().parents[1] / "template/.agents/skills/research-before-implementation/SKILL.md"
        ).read_text("utf8"),
        "game-coordinator/SKILL.md": COORDINATOR_SKILL,
        "game-coordinator/scripts/lead_plan.py": Path(__file__).with_name("lead_plan.py").read_text("utf8"),
    }


UI_SKILL = """---
name: game-ui-ux
description: Design, implement and review a game’s first playable UI. Use from the first UI brief or v1 request through menu, settings, HUD, controller navigation, mockup and style guide work.
---

# Game UI from the first pass

Treat the first version shown to the director as a coherent, playable experience. Reserve wireframes, debug controls and layout probes for internal exploration. Keep a focused change within its requested scope. Use the full workflow for a new interface.

## Establish the player journey

Read the GDD, scope, platform, input constraints, existing build, approved references and decisions. Identify the first meaningful decision, the information needed under pressure and a common mistake. Write a short path from launch through play, pause, recovery and return. Choose one interaction specific to the game and design it in depth. In a management game this might be resolving a production shortage. In an action game it might be previewing, equipping and using a skill.

Separate approvals from proposals. Preserve an approved direction. When the direction is open, compare three genuinely different interactive concepts using the same game content, settings task and busy gameplay moment. Change composition, information hierarchy and interaction model. Make each a credible first screen with final-scale typography, original or licensed art, meaningful labels, real values or clearly identified example data and working state transitions. Use a local switcher for direct comparison. Recommend a direction with tradeoffs and ask one focused selection question. Record the director choice before treating it as approved. For an explicitly requested immediate build, proceed with a clearly stated provisional direction within the approved scope.

## Set a visual standard before implementation

Derive the visual identity from the world, camera and audience. Choose a focal point and a deliberate reading order. Give the primary action visual priority, use negative space to separate groups and show secondary details on demand. Check the composition against both bright and dark gameplay. Use a consistent icon family, aligned values, legible type, purposeful art and restrained feedback for focus, confirmation and failure. Remove filler panels and decorative text. Capture an actual full-size screen and refine it before presenting v1.

Complete docs/ui-style-guide.md with the selected references, annotated screen composition, semantic colors and contrast, type scale, spacing, safe areas, component states, icon and input glyph rules, transition timings, reduced motion and concrete mappings to engine widgets or styles. Document how dense content and translated labels reflow. Use the same components in menus, overlays and HUD.

## Build the first playable UI

- Design the title, start or continue path, pause, resume, settings, return and safe quit around the actual game. Exit confirmations default to staying. Preserve focus and selection on return. Only offer actions the build supports.
- Build the signature game screen with real data and its complete interaction. Include preview or context, requirements, consequences, feedback, undo or recovery when appropriate. For an unavailable action show the reason and how to resolve it. Cover empty, populated, selected, focused, disabled and error states that can occur.
- Connect the HUD to live state. Distinguish permanent information from contextual prompts. Show the cost, availability and result of the primary action. Exercise the busiest approved scene and keep the play area clear.
- Implement real settings in the first playable pass. Group relevant video, audio, input and accessibility controls. On desktop consider display mode, resolution, quality or frame limit, separate supported volume channels, bindings, sensitivity, inversion, text size, subtitles and reduced motion. Select controls that make sense for this game and hardware. Explain omissions in the review. Every visible control must change the running system.
- Give settings current values, clear units, useful ranges, defaults and a predictable apply or cancel model. Preview safe changes. Revert unconfirmed display changes automatically. Validate stored values, persist choices, restart and verify the effect. Report storage errors and preserve the last valid configuration.
- Support each target input from first focus to final confirmation. Use spatial navigation, visible focus, consistent back behavior and device-aware hints. Include a button alternative to dragging. Check switching devices mid-task, modal focus containment, long labels, non-color cues, motion preferences and readable text at viewing distance.

## Review before showing v1

Run the actual build. Walk the journey and an error path with each supported input. Change and reset a real setting, relaunch, and verify both its value and effect. Capture the title, settings, signature interaction, busy HUD and recovery at a wide and a constrained target size. Inspect the captures for clipping, missing text or images, contrast, competing highlights, awkward gaps, default widgets and unclear focus. Fix the weakest screen, rerun affected checks and compare the result before handoff.

Record the revision, commands, devices, sizes, pass counts, remaining gaps and private evidence paths in docs/verification.md and the Studio Desk card. Identify simulated input and untested hardware. Keep concept review separate from playable verification. A dead control, missing settings persistence, inaccessible focus or unreadable essential state keeps the relevant work open. A compile or a concept screenshot alone cannot establish playable readiness.
"""

UI_GUIDE = """# UI direction and first playable review

Start with the game-ui-ux skill. The UX owner develops this guide with the director from the GDD and the chosen concept. Capture implementation decisions as the design evolves.

## Player journey and scope

Describe the launch, first choice, signature interaction, busiest HUD state, pause and recovery. Identify the target devices, viewing distance and smallest supported layout. Record the approved scope and open assumptions.

## Art direction and components

Compare the directions using the same player task. Record the director choice, reference rights and rationale. Annotate the hierarchy, background treatment, iconography, type, color roles, spacing, safe areas, feedback and motion. Map each reusable component and state to its engine implementation.

## Interaction and settings

Map each action across target devices. Document initial focus, back behavior, input changes and alternatives to dragging. For each supported setting record its default, range, runtime effect, save location, reset behavior and verification after restart. Identify unsupported features explicitly.

## Review evidence

Record actual results in docs/verification.md. Compare wide and constrained layouts. Include gameplay, settings and recovery, a before and after improvement, tested devices and remaining risks. Keep private captures local. Record approval in docs/decisions.md.
"""

UI_V1 = (
    "Build and verify UI v1",
    "Use the game-ui-ux skill for implementation. Depends on approved scope, the chosen UI direction and a working core loop. "
    "Follow docs/ui-style-guide.md. Players can start, use the signature interaction, read the live HUD, pause, change and restore real settings, resume and recover. "
    "Verify persistence after relaunch, supported input paths and two layouts. Inspect captures, fix issues and record the results before director review.",
)

M0 = "M0 · Pre-production"
PLANS = ["Prove the core loop", "First playable", "Vertical slice", "External playtest"]
STEPS = [
    (
        "Audit tools and existing prototypes",
        "Record engine, editor and build tools in docs/status.md. Identify reusable projects, missing sources and ownership before modifying them.",
    ),
    (
        "Verify project folder, Git and LFS",
        "Confirm the root, Git status and git lfs env. If private GitHub setup was selected, check origin, visibility and the remote main commit. Review ignores and binary tracking before committing assets. Keep credentials and private evidence local.",
    ),
    (
        "Establish the coordinator workflow",
        "Read AGENTS.md and use the game-coordinator skill to route requested work automatically and report results here. Agree who approves scope, who maintains the board and what evidence closes a card. Record the handoff in docs/status.md.",
    ),
    (
        "Consolidate design references",
        "List sources and lessons in docs/references.md. Flag inaccessible material and distinguish proposals from decisions.",
    ),
    (
        "Draft GDD v0.1 with the creative director",
        "Interview one topic at a time. Capture the fantasy, core loop, pillars, systems, exclusions and open questions in docs/gdd.md. Review the draft with the director.",
    ),
    (
        "Choose architecture and prototype scope",
        "Record engine, target, constraints, alternatives and rationale in docs/decisions.md. Define the smallest playable experiment and exclusions.",
    ),
    (
        "Design the first playable interface",
        "Use the game-ui-ux skill for concept work after the GDD and scope review. Show three polished interactive directions for the same signature player decision, settings task and busy HUD. Compare them with the director, record the choice and complete docs/ui-style-guide.md. Keep engine implementation on the UI v1 card.",
    ),
    (
        "Break M1 into testable tasks",
        "Write the player actions, expected results and failure criteria in docs/verification.md. Split M1 into ordered cards with owners and evidence. Review scope before implementation.",
    ),
]
GUIDE = """## Research before implementation

Before choosing an approach or editing files for any implementation, use [research-before-implementation](.agents/skills/research-before-implementation/SKILL.md) (Claude copy in .claude/skills). This applies to coordinators and leads, including fixes and follow-ups. Check local evidence even for small edits. For substantial, unfamiliar or recurring problems, research current primary sources and compare viable approaches before writing code. Share the recommendation and how you will verify it, then proceed within the approved scope.

For Unreal Engine checks, coordinators, leads and specialists use [unreal-regression](.agents/skills/unreal-regression/SKILL.md) with the project's own runner. Start with affected checks and verify a positive match count.

## Project coordination

The creative director approves scope and design decisions. The coordinator maintains the GDD, decisions, status and Studio Desk board. This role is a working agreement, not a running agent.

The director authorizes automatic lead assignment, load balancing, conflict queuing and progress reports for work requested through the coordinator. Use the game-coordinator skill in .agents/skills or .claude/skills for those requests. Do not require a separate launch instruction. Keep design, merge and publication approvals separate.

Start with docs/preproduction.md. Read docs/gdd.md and docs/status.md before planning. Ask one focused design question at a time. Record proposals separately from approved decisions. Keep private reference material local.

For each card, name an owner, dependencies, expected player-visible result and verification steps. Review evidence before marking Done. End each session with current status, blockers and the next decision. Keep gameplay work out of pre-production until the director approves the prototype scope.

Use the game-ui-ux skill from the first UI brief through implementation and review. Read the local .agents/skills/game-ui-ux/SKILL.md or .claude/skills/game-ui-ux/SKILL.md. Apply it to UI v1 even when the request only says to build the menu or HUD. Follow docs/ui-style-guide.md and check the running build before presenting the first playable UI.
"""
CHAPTERS = [
    ("Design pillars", "Which three principles settle design trade-offs?"),
    (
        "Player identity and customization",
        "What can players change and what stays recognizable?",
    ),
    (
        "Abilities and interactions",
        "Which choices change how players act? What limits combinations?",
    ),
    ("Controls and feedback", "How do players act, recover and understand outcomes?"),
    ("Progression and rewards", "What persists between sessions?"),
    ("Challenges and opponents", "How does the game teach and increase difficulty?"),
    (
        "World and encounters",
        "Which authored or generated situations support the loop?",
    ),
    ("Solo and multiplayer", "Which modes matter now and which can wait?"),
    ("Art and audio", "What makes the action readable and distinctive?"),
    ("Interface and accessibility", "How does the player start, make the signature choice, read feedback, adjust settings, pause and recover across supported inputs?"),
    (
        "Technical design",
        "Which platform, engine and performance constraints shape the prototype?",
    ),
    (
        "First milestone test",
        "Describe the starting state, player actions, expected outcomes and failure conditions.",
    ),
]


def gdd(name, answers, plans):
    sections = [
        f"# {name}",
        "Draft v0.1 · Review open questions with the creative director.",
    ]
    for key, label in (
        ("idea", "Vision"),
        ("loop", "Core loop"),
        ("refs", "References and lessons"),
        ("scope", "First playable and exclusions"),
    ):
        sections.append(f"## {label}\n\n{answers.get(key) or 'To decide'}")
    sections.extend(
        f"## {title}\n\nOpen question — {prompt}" for title, prompt in CHAPTERS
    )
    sections.append(
        "## Milestones\n\n"
        + "\n".join(
            f"- M{i} · {title}" for i, title in enumerate(["Pre-production", *plans])
        )
    )
    return "\n\n".join(sections) + "\n"


def documents(name, answers, plans):
    return {
        "docs/ui-style-guide.md": UI_GUIDE,
        "docs/gdd.md": gdd(name, answers, plans),
        "docs/preproduction.md": "# "
        + M0
        + "\n\n"
        + "\n\n".join(
            f"## {i}. {title}\n\n{check}" for i, (title, check) in enumerate(STEPS, 1)
        )
        + "\n",
        "docs/references.md": "# Design references\n\nRecord source, access, lesson and decision separately.\n\n"
        + (answers.get("refs") or "No references reviewed yet.")
        + "\n",
    }


def initialize(root, answers, plans):
    root.mkdir(parents=True)
    tools = "\n".join(
        f"- {tool} — {'found' if shutil.which(tool) else 'not on PATH'}"
        for tool in ("git", "git-lfs", "gh", "uv", "python")
    )
    for path, body in {
        ".agents/skills/game-ui-ux/SKILL.md": UI_SKILL,
        ".claude/skills/game-ui-ux/SKILL.md": UI_SKILL,
        **{f".{agent}/skills/{path}": body for path, body in coordinator_files().items()
           for agent in ("agents", "claude")},
        **documents(root.name, answers, plans),
        "AGENTS.md": "# Working agreement\n\n" + GUIDE,
        "CLAUDE.md": "@AGENTS.md\n",
        "docs/status.md": "# Status\n\nM0 in progress. Start with the tool and prototype audit.\n\n## Initial tool check\n\n"
        + tools
        + "\n",
        "docs/decisions.md": "# Decisions\n\nRecord date, decision, alternatives, rationale and approver.\n",
        "docs/verification.md": "# Verification\n\nRecord build, actions, expected and actual results, evidence and verdict.\n",
        ".gitignore": ".env*\n*.key\n*.pem\n/private/\n/artifacts/\n/Binaries/\n/Intermediate/\n/Saved/\n/DerivedDataCache/\n.vs/\n",
        ".gitattributes": "* text=auto\n*.uasset filter=lfs diff=lfs merge=lfs -text\n*.umap filter=lfs diff=lfs merge=lfs -text\n",
    }.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf8")
    git = shutil.which("git")
    for args in (["init", "-b", "main"], ["lfs", "install", "--local"]):
        try:
            if (
                git
                and subprocess.run(
                    [git, *args], check=False, cwd=root, capture_output=True, timeout=15
                ).returncode
                == 0
            ):
                continue
        except (OSError, subprocess.TimeoutExpired):
            pass
        return (
            "Setup incomplete. Check Git and Git LFS, then retry git "
            + " ".join(args)
            + " and verify local LFS setup."
        )
    return "Local Git and LFS initialized."
