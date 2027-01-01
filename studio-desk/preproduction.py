"""Shared pre-production defaults for Studio Desk and the portable starter."""

from pathlib import Path
import shutil
import subprocess


def skill_folder():
    """The starter's skills: inside the starter, or a starter clone next to Studio Desk."""
    here = Path(__file__).resolve().parent.parent
    for kit in (here, here / "game-project-starter"):
        if (kit / "skills.json").is_file():
            return kit / "template/.agents/skills"
    return None


def skill_files():
    """Every skill with its scripts and references, as {path: text}. Empty without a starter."""
    base = skill_folder()
    if not base:
        return {}
    return {
        f.relative_to(base).as_posix(): f.read_text("utf8")
        for f in sorted(base.rglob("*"))
        if f.is_file()
        and f.suffix in (".md", ".py", ".ps1", ".json")
        and "__pycache__" not in f.parts
    }


UI_GUIDE = """# UI language

Keep this on one page, under 8 KB. One value per role. Replace a rule when it changes. Notes about one screen go to docs/ui/. Use the game-ui-ux skill to fill it.

## Idea

One sentence: what is the interface made of in this world? Then the reference screens with what we take from each, and the approved screen all others are compared with.

## Tokens

Where they live in code: to decide. Sizes are for 1920 x 1080 on a desk.

| Role | Value |
|---|---|
| Page title / panel title / button / text / hint | 32 / 22 / 19 / 17 / 15 |
| Heading font / text font / number font | |
| Background / panel / line | |
| Text / quiet text | |
| Action / selected / danger / good | |
| Spacing steps | 4, 8, 16, 24 |
| Corner / line width / icon sizes | |
| Hover / press / page change | 0.1 s / at once / 0.2 s |

## Parts

Button, tile, panel, row, tooltip, tab, bar, dialog, notice. For each: a picture, its states and its name in code.

## Never

Three to five things this game doesn't do.

## Devices

Viewing distance, smallest screen, inputs, safe area, text scaling and reduced motion.
"""

REQUESTS = """# The director's list

Every wish from the chats and playtests until it is done or dropped. How to keep it: the director-requests skill. States: Open, Working, Try it, Done, Dropped.

Chats read up to: 2000-01-01 00:00

| No | Asked | Wish | State | Where it stands |
|---|---|---|---|---|
"""

RULES = """# What the director's feedback taught us

Rules for all future work, each with a check. How to keep it: the feedback-to-rules skill. States: Measured, By eye, Paused.

No rule:

| No | Area | Rule | From | Check | Proof | State |
|---|---|---|---|---|---|---|
"""

FOUNDATION = """# What we build on

One row per core mechanic, filled in before its code. How to do it: the game-foundation skill. Choice is use, extend or build.

Checked for engine version: to fill in. Date: to fill in.

| Mechanic | How good games do it | What already exists | Choice and why | Proof from the trial | What we do differently on purpose |
|---|---|---|---|---|---|

## Sources

Link, date and the one thing learned from each.

## Structure

Modules, feature folders and shared parts of this game. How to decide: the unreal-code-structure and asset-organization skills.
"""

UI_CONCEPT = (
    "Design the first playable interface",
    "Use the game-ui-ux skill for concept work once the grey box has shown that the core loop works. Show three polished interactive directions for the same signature player decision, settings task and busy HUD. Compare them with the director, record the choice and complete docs/ui-style-guide.md. Keep engine implementation on the UI v1 card.",
)

UI_V1 = (
    "Build and verify UI v1",
    "Use the game-ui-ux skill for implementation. Depends on approved scope, the chosen UI direction and a working core loop. "
    "Follow docs/ui-style-guide.md. Players can start, use the signature interaction, read the live HUD, pause, change and restore real settings, resume and recover. "
    "Verify persistence after relaunch, supported input paths and two layouts. Inspect captures, fix issues and record the results before director review.",
)

M0 = "M0 · Pre-production"
# What each standard milestone has to prove. The gate goes into the GDD, the notes and
# "Done when" lines onto its board card. Projects with their own names get a generic card.
MILESTONES = {
    "Grey box": (
        "The director wants another round without art, story or rewards.",
        "Read docs/foundation.md first and test what is new in this game, not the basics other games have already solved. Build the core loop with plain shapes and use the vertical-slice skill to choose the tool. A Three.js page suits rules, economy, strategy and encounter ideas. Test camera, animation and hit feel in the target engine. The code is throwaway. Keep the rules and tuning numbers.",
        [
            "The director plays the loop from start to result and retries it without help",
            "The biggest risk from the GDD has an answer from play",
            "Rules and tuning numbers worth keeping are written down in docs/gdd.md",
            "The director's decision to continue, change or stop is in docs/decisions.md",
        ],
    ),
    "First playable": (
        "The whole loop runs in the target engine, including losing and trying again.",
        "Rebuild the approved loop in the target engine on what docs/foundation.md chose. If the grey box changed a core mechanic, update its row first. Placeholder art is fine.",
        [
            "Start, play, lose, retry and win work in one session in the target engine",
            "Differences from the approved grey box are listed, and each core mechanic uses the choice in docs/foundation.md",
            "The director's decision to continue, change or stop is in docs/decisions.md",
        ],
    ),
    "Vertical slice": (
        "One short section has final quality, and you know what it cost to make.",
        "Bring one representative section to release quality: art, sound, UI and performance together.",
        [
            "One section runs at the target frame rate on the target machine with final-quality art, sound and UI",
            "The effort for that section and an estimate for the rest are in docs/status.md",
            "The director's decision to continue, change or stop is in docs/decisions.md",
        ],
    ),
    "External playtest": (
        "People outside the team understand it and want to play again.",
        "Watch people who have never seen the game. Do not explain anything while they play.",
        [
            "Outside players finish the first session without help, or the points where they stopped are listed",
            "Their reports are sorted with the playtest-triage skill",
            "The director's decision to continue, change or stop is in docs/decisions.md",
        ],
    ),
    "Alpha": (
        "Every planned feature is in and the game can be played from start to end.",
        "Produce the remaining features and content at the quality of the vertical slice. Cut what doesn't fit.",
        [
            "The game can be played from start to end with every planned feature",
            "Cut and postponed features are listed in docs/decisions.md",
            "The director's decision to continue, change or stop is in docs/decisions.md",
        ],
    ),
    "Beta and release": (
        "Content is complete, only fixes remain and a release candidate passed its checks.",
        "Stop adding features. Fix, balance and tune performance. Use the release-readiness skill for the candidate.",
        [
            "No open bug blocks a player from finishing the game",
            "The release candidate passed the release-readiness checks on a clean machine",
            "The director approved the exact build that ships",
        ],
    ),
}
PLANS = list(MILESTONES)


def gate(title):
    """The question a milestone has to answer before the next one starts."""
    return MILESTONES[title][0] if title in MILESTONES else "To decide with the director."


def ui_milestone(plans):
    """Interface work waits for a proven loop: First playable, or the first milestone without one."""
    return plans.index("First playable") + 1 if "First playable" in plans else 1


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
        "Research how games like this are built",
        "Use the game-foundation skill for the three to five core mechanics in docs/gdd.md. Learn how good games solve them, then look for built-in engine systems, official samples and very well-known frameworks that already do it. Try the best candidate small and separate from the game. Fill docs/foundation.md and show the director one question: what we use, what we build ourselves and why. No gameplay code before that.",
    ),
    (
        "Choose architecture and prototype scope",
        "Build on docs/foundation.md. For Unreal, decide modules and feature folders with the unreal-code-structure skill and the Content folders with asset-organization. Record engine, target, constraints, alternatives and rationale in docs/decisions.md. Name the biggest risk to the fun, the smallest grey box that tests it and what stays out.",
    ),
    (
        "Break M1 into testable tasks",
        "Write the player actions, expected results and failure criteria in docs/verification.md. Split M1 into ordered cards with owners and evidence. Review scope before implementation.",
    ),
]
GUIDE = """## Nothing gets lost

Before you work on a message from the director, put every wish in it into docs/requests.md with the [director-requests](.agents/skills/director-requests/SKILL.md) skill, also side remarks and "later". Before a final report, compare it with their message line by line and name what isn't done. After a chat reset, read that list first.

When the director rejects or corrects something, turn it into a rule for all similar work with the [feedback-to-rules](.agents/skills/feedback-to-rules/SKILL.md) skill, in the same turn. Before you show new work, run the checks for its area in docs/director-rules.md. A fault they already named once must not reach them again.

Before the first edit, name the skill for this kind of work and use what it says already exists: an approved clip, effect, screen or tool. If you can't use it, say so before you build a replacement.

## Handing over to the director

The director judges the game by playing it and may not program. Use the [playtest-handoff](.agents/skills/playtest-handoff/SKILL.md) skill whenever something is ready: how to start it, at most three things to look at, what isn't in yet. Start it the way they will before you call it ready. Keep `Play.cmd` in this folder starting the newest version. Only results they can see or play go to their review; steps stay with the coordinator.

When you need a decision, have variants or finished something visible, put it on their review page with pictures or video through the [director-review](.agents/skills/director-review/SKILL.md) skill. Don't bury it in a chat. Send a picture of longer running work now and then.

Keep this file under 20 KB with the [project-rules](.agents/skills/project-rules/SKILL.md) skill. Notes about one feature go into docs and get one link here.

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

## Project coordination

The creative director approves scope and design decisions. The coordinator maintains the GDD, decisions, status and Studio Desk board. This role is a working agreement, not a running agent.

The director authorizes automatic lead assignment, load balancing, conflict queuing and progress reports for work requested through the coordinator. Use the game-coordinator skill in .agents/skills or .claude/skills for those requests. Do not require a separate launch instruction. Keep design, merge and publication approvals separate.

Start with docs/preproduction.md. Read docs/gdd.md and docs/status.md before planning. Ask one focused design question at a time. Record proposals separately from approved decisions. Keep private reference material local.

Work through the milestones in docs/gdd.md in order. Prove the loop in a grey box before art, polish or final UI. The vertical-slice skill says when a Three.js page is enough and when the test belongs in the target engine. At the end of a milestone show the director the evidence for its gate and ask for one decision: continue, change or stop. Record it in docs/decisions.md. After a yes, divide the next milestone into 3 to 6 stages, the biggest risk first, each with something to see or play (director-review skill, plan command). Build them one by one after the director agreed to the stages. Never start it on your own judgment.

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
        "## Milestones\n\nEach milestone ends with the director's decision to continue, change or stop. "
        "The next one starts after that.\n\n"
        "- M0 · Pre-production. Done when: the brief names the fantasy, the core loop and the biggest risk.\n"
        + "\n".join(
            f"- M{i} · {title}. Done when: {gate(title)}" for i, title in enumerate(plans, 1)
        )
    )
    return "\n\n".join(sections) + "\n"


def documents(name, answers, plans):
    return {
        "docs/ui-style-guide.md": UI_GUIDE,
        "docs/requests.md": REQUESTS,
        "docs/director-rules.md": RULES,
        "docs/foundation.md": FOUNDATION,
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
        **{f".{agent}/skills/{path}": body for path, body in skill_files().items()
           for agent in ("agents", "claude")},
        **documents(root.name, answers, plans),
        "AGENTS.md": "# Working agreement\n\n" + GUIDE,
        "CLAUDE.md": "@AGENTS.md\n",
        "docs/status.md": "# Status\n\nM0 in progress. Start with the tool and prototype audit.\n\n## Initial tool check\n\n"
        + tools
        + "\n",
        "docs/decisions.md": "# Decisions\n\nRecord date, decision, alternatives, rationale and approver.\n\n"
        "## Standing approvals\n\nThings the director agreed to in advance. Each entry needs a limit and a date. "
        "Anything outside the limit needs a new yes.\n\n| What | Limit | Agreed on |\n|---|---|---|\n",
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
                    [git, *args], check=False, cwd=root, capture_output=True, timeout=90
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
