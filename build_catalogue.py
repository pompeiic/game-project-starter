"""Build the online and offline skill library from the installable source."""
from html import escape
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "template/.agents/skills"
GROUPS = {
    "Direction": "game-quality-audit game-foundation vertical-slice game-coordinator agent-briefs research-before-implementation project-rules director-requests feedback-to-rules director-review",
    "Motion": "animation-key-poses character-motion-capture animation-reference-matching animation-biomechanics animation-prop-interaction animation-curve-polish animation-secondary-motion",
    "Play": "game-controls game-feel encounter-design level-design onboarding loading-recovery",
    "Presentation": "visual-readability game-ui-ux game-animation game-vfx game-vfx-reviewer game-audio",
    "Testing": "frame-pacing worst-first playtest-handoff playtest-triage change-review verification-planner unreal-regression unreal-code-structure",
    "Production": "game-resource-index asset-pipeline character-modeling asset-organization dev-journal disk-cleanup release-readiness game-marketing",
}

def resource_section(rows):
    titles = {r["name"]: r["title"] for r in rows}
    guide = (BASE / "game-resource-index/references/resources.md").read_text("utf8")
    groups = {}
    seen = set()
    for line in guide.splitlines():
        if not line.startswith("| ") or line.startswith(("| Task |", "| ---")):
            continue
        group, skill, link, check = [cell.strip() for cell in line.strip("|").split("|")]
        match = re.fullmatch(r"\[([^\]]+)\]\((https://[^\s)]+)\)", link)
        if not match or skill not in titles or link in seen or not group or not check:
            raise ValueError(f"Invalid resource row {line}")
        name, url = match.groups()
        seen.add(link)
        groups.setdefault(group, []).append(
            f'        <li><a href="{escape(url)}">{escape(name)}</a>'
            f'<p>{escape(check)}</p><a href="#{escape(skill)}">{escape(titles[skill])}</a></li>'
        )
    if not groups:
        raise ValueError("Missing resource table")
    output = []
    for group, items in groups.items():
        output.extend([f'    <div class="resource-group"><h3>{escape(group)}</h3>',
                       '      <ul>', *items, '      </ul>', '    </div>'])
    page = ROOT / "index.html"
    start, end = "    <!-- resources:begin -->", "    <!-- resources:end -->"
    before, rest = page.read_text("utf8").split(start)
    _, after = rest.split(end)
    content = before + start + "\n" + "\n".join(output) + "\n" + end + after
    if "--check" in sys.argv:
        if page.read_text("utf8") != content:
            raise SystemExit("Run python build_catalogue.py to refresh the resource directory")
    else:
        page.write_bytes(content.encode())
    print(f"{len(seen)} resource links in {len(groups)} groups")


def build():
    rows = []
    for group, names in GROUPS.items():
        for name in names.split():
            text = (BASE / name / "SKILL.md").read_text("utf8")
            def field(key):
                found = re.findall("^" + key + r" (.+)$", text, re.M)
                if len(found) != 1 or not found[0].strip():
                    raise ValueError(f"{name} needs one {key}")
                return found[0].strip()
            if field("name:") != name:
                raise ValueError(name)
            rows.append(dict(name=name, title=re.search(r"^# (.+)$", text, re.M)[1], category=group,
                             description=field("description:"), prompt=field("Example request:"),
                             check=field("Field check:")))
    names = {path.parent.name for path in BASE.glob("*/SKILL.md")}
    if names != {row["name"] for row in rows} or len(names) != len(rows):
        raise ValueError("Check missing or repeated skills in GROUPS")
    # An agent only finds a skill for a vague wish when the project rules lead to it.
    rules = (ROOT / "template/AGENTS.md").read_text("utf8")
    lost = sorted(n for n in names if not re.search(r"(?<![\w-])" + n + r"(?![\w-])", rules))
    if lost:
        raise ValueError("AGENTS.md never mentions " + ", ".join(lost))
    table = re.search(r"\| They say something like.*?\n\n", rules, re.S)[0]
    unknown = {w for w in re.findall(r"[a-z]+(?:-[a-z]+)+", table)} - names
    if unknown:
        raise ValueError("Unknown skills in the AGENTS.md table: " + ", ".join(sorted(unknown)))
    # The lines per model exist twice: for people and agents here, for Studio Desk in its code.
    scope = {}
    exec(re.search(r"_SMALL = \(.*?\n}\n", (ROOT / "studio-desk/aimodels.py").read_text("utf8"), re.S)[0], scope)
    briefs = (BASE / "agent-briefs/SKILL.md").read_text("utf8")
    for model, lines in scope["BRIEFS"].items():
        if lines not in briefs:
            raise ValueError("agent-briefs and Studio Desk differ for " + model)
    if table not in (ROOT / "studio-desk/preproduction.py").read_text("utf8"):
        raise ValueError("Studio Desk gives new projects another skill table than template/AGENTS.md")
    resource_section(rows)
    data = json.dumps(rows, ensure_ascii=False, indent=2)
    for file, value in [("skills.json", data), ("skills-data.js", "window.starterSkills = " + data + ";")]:
        target = ROOT / file
        if "--check" in sys.argv:
            if target.read_text("utf8") != value + "\n":
                raise SystemExit(f"Run python build_catalogue.py to refresh {file}")
        else:
            target.write_bytes((value + "\n").encode())
    print(f"{len(rows)} skill cards, examples and field checks")

if __name__ == "__main__":
    build()
