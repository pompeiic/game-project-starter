"""Build the online and offline skill library from the installable source."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "template/.agents/skills"
GROUPS = {
    "Direction": "game-quality-audit vertical-slice game-coordinator research-before-implementation",
    "Play": "game-controls game-feel encounter-design level-design onboarding loading-recovery",
    "Presentation": "visual-readability game-ui-ux game-animation game-vfx game-vfx-reviewer game-audio",
    "Testing": "frame-pacing playtest-triage change-review verification-planner unreal-regression",
    "Production": "asset-pipeline dev-journal disk-cleanup release-readiness",
}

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
