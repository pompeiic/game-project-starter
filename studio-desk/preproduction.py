"""Shared pre-production defaults for Studio Desk and the portable starter."""

import shutil
import subprocess

M0 = "M0 · Pre-production"
PLANS = ["Prove the core loop", "First playable", "Vertical slice", "External playtest"]
STEPS = [
    (
        "Audit tools and existing prototypes",
        "Record engine, editor and build tools in docs/status.md. Identify reusable projects, missing sources and ownership before modifying them.",
    ),
    (
        "Verify project folder, Git and LFS",
        "Confirm the root, Git status and git lfs env. Review ignores and binary tracking before committing assets. Keep credentials and private evidence local.",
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
        "Break M1 into testable tasks",
        "Write the player actions, expected results and failure criteria in docs/verification.md. Split M1 into ordered cards with owners and evidence. Review scope before implementation.",
    ),
]
GUIDE = """## Project coordination

The creative director approves scope and design decisions. The coordinator maintains the GDD, decisions, status and Studio Desk board. This role is a working agreement, not a running agent.

Start with docs/preproduction.md. Read docs/gdd.md and docs/status.md before planning. Ask one focused design question at a time. Record proposals separately from approved decisions. Keep private reference material local.

For each card, name an owner, dependencies, expected player-visible result and verification steps. Review evidence before marking Done. End each session with current status, blockers and the next decision. Keep gameplay work out of pre-production until the director approves the prototype scope.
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
        target.parent.mkdir(exist_ok=True)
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
