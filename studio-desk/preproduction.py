"""Shared pre-production defaults for Studio Desk and the portable starter."""

import shutil
import subprocess

UI_SKILL = """---
name: game-ui-ux
description: Explore a game's interface direction through comparable interactive mockups and turn a director-approved concept into a verified style guide. Use for HUD, menu and controller UX concept reviews.
---

# Game UI and UX review

Read the game design, decisions, status and input constraints. Identify the player task, intended display, primary input and a failure state. Record unknowns as assumptions. Use original or licensed visual material.

1. Prepare a Studio Desk review card with the design owner, dependencies, player outcome and evidence. When a persistent goal is requested, include concept delivery, director selection and the final style guide in its objective.
2. Mock up three distinct directions for the same task and HUD state. Use the same stats, bindings and content. Vary information hierarchy and interaction as well as color. Mark example values. Include the busiest moment and show what changes when the player acts.
3. Deliver a local interactive comparison with a clear way to switch directions and states. Verify keyboard and pointer access, focus order, controller mapping, reduced motion, narrow layouts, TV readability and non-color cues. Record which devices and sizes were actually tested. Keep test captures private.
4. Explain the tradeoffs. Ask the director one focused selection question. Record their choice and any requested combination in decisions. Leave the review open until then.
5. Turn the selected design into docs/ui-style-guide.md with named tokens, type scale, spacing and safe areas, icons, components and states, navigation, input glyphs, localization, motion and accessibility rules. Include engine implementation examples, references to the chosen mockups and pass criteria. Recheck the mockups against the guide and attach evidence to the card.
6. Start with the functional baseline in docs/ui-style-guide.md. Every direction must show a real menu flow, adjustable settings with defaults and persistence, a busy HUD and recovery. Verify those interactions in the game before recommending first playable sign-off.
"""

UI_GUIDE = """# First playable interface

This is a starting point for the director review. Replace the sample identity and controls with the approved game direction.

## First session

- Show a clear title, the primary playable action, Settings and a safe exit. Confirm quitting with focus on Stay. Back returns to the previous selection. Hide unavailable actions.
- Provide a playable input check before the core loop is ready. Replace target practice with the approved loop when available. Show progress, immediate feedback and a way back.
- Keep audio, input and accessibility settings reachable before play. Change volume, sensitivity, vertical inversion and reduced motion in the running build. Offer defaults, validate saved values and check them after a restart. Explain any session-only setting.
- Make the busiest HUD state readable. Show the selected action, resource cost or availability, input hint and a recovery action for failure. Pair color with text or shape.

## Visual and interaction baseline

Use a 1280 by 720 reference frame, 6% horizontal margins and consistent 56-unit rows. Start with a dark navy field, warm amber selection, high contrast type and restrained decorative motion. Use one dominant heading, clear groups and aligned values. Keep the viewport usable at 4:3 and widescreen. Check the longest localized title and values.

Show focus throughout. Test mouse, keyboard and controller separately. Arrows or D-pad move and adjust, Enter or A confirms, Esc or B backs out. Give every drag interaction a selectable alternative. Test switching devices mid-flow.

## Evidence before first playable review

Record the build and actual devices in docs/verification.md. Capture the title, changed settings, active HUD and recovery at both sizes. Verify settings after restart and restore defaults. Record reduced motion and keyboard-only completion. Distinguish simulated input from hardware. Keep captures local.

For generated UE 5.8 projects build the Editor target and run UnrealEditor-Cmd.exe with the project path and -game -RenderOffScreen -unattended -StarterUITest. Run again with -VerifyRestart as well. Check the log for Menu checks complete and Restart settings with 75 6 1 1. Captures and the isolated test profile are under Saved. Use the normal game launch to check real audio output and controller hardware.
"""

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
        "Read AGENTS.md. Agree who approves scope, who maintains the board and what evidence closes a card. Record the handoff in docs/status.md.",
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
        "Review the first playable interface",
        "Coordinator and UI designer, after the GDD and scope review, compare three interactive directions with the director. Use docs/ui-style-guide.md. Players must be able to start, adjust settings and return with keyboard, mouse or controller. Record the choice and schedule the in-engine persistence, HUD and recovery checks for M1.",
    ),
    (
        "Break M1 into testable tasks",
        "Write the player actions, expected results and failure criteria in docs/verification.md. Split M1 into ordered cards with owners and evidence. Review scope before implementation.",
    ),
]
GUIDE = """## Project coordination

The creative director approves scope and design decisions. The coordinator maintains the GDD, decisions, status and Studio Desk board. This role is a working agreement, not a running agent.

Start with docs/preproduction.md. Read docs/gdd.md and docs/status.md before planning. Ask one focused design question at a time. Record proposals separately from approved decisions. Keep private reference material local.

For each card, name an owner, dependencies, expected player-visible result and verification steps. Review evidence before marking Done. End each session with current status, blockers and the next decision. Keep gameplay work out of pre-production until the director approves the prototype scope.

Read docs/ui-style-guide.md before the first UI pass. Deliver a functional menu, persistent settings, input feedback and recovery with the first playable build. Record the director choice and verification results.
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
    ("Interface and accessibility", "How does a new player start, learn and retry?"),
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
