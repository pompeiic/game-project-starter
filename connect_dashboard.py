"""Connect an existing local dashboard without touching project source or auth.

Studio Desk shows live playtest data on its own pages. It reads the backend from a
"playtest" block, which is taken from the dashboard's projects.js (public URL and
publishable key only).
"""

import json
import os
import re
import sys
from pathlib import Path

FIELDS = {
    "url": r"url:\s*'([^']+)'",
    "key": r"publishableKey:\s*'([^']+)'",
    "adminCheck": r"adminCheck:\s*'([^']+)'",
    "org": r"org:\s*'([^']+)'",
    "project": r"project:\s*'([^']+)'",
    "replayHint": r"watchHint:\s*'([^']+)'",
}


def playtest(dashboard):
    """The first project's playtest backend in the dashboard's projects.js, or None."""
    text = (dashboard / "projects.js").read_text("utf-8")
    found = {
        k: m.group(1) if (m := re.search(v, text)) else "" for k, v in FIELDS.items()
    }
    if not found["url"].startswith("https://") or not found["key"]:
        return None
    block = {"url": found["url"], "key": found["key"]}
    if found["adminCheck"]:
        block["adminCheck"] = found["adminCheck"]
    if found["org"]:
        block["crashes"] = f"https://{found['org']}.sentry.io/" + (
            f"projects/{found['project']}/" if found["project"] else "issues/"
        )
    if found["replayHint"]:
        block["replayHint"] = found["replayHint"]
    return block


def configure(home, project, dashboard):
    project = project.resolve(strict=True)
    dashboard = dashboard.resolve(strict=True)
    if not project.is_dir() or not all(
        (dashboard / f).is_file() for f in ("index.html", "projects.js", "core.js")
    ):
        raise ValueError("Check project and dashboard folders.")
    home.mkdir(parents=True, exist_ok=True)
    path = home / "sources.json"
    cfg = json.loads(path.read_text("utf-8-sig")) if path.exists() else {}
    if cfg.get("dashboard") and Path(cfg["dashboard"]).resolve() != dashboard:
        raise ValueError("A different dashboard is already configured.")
    cfg["dashboard"] = str(dashboard)
    entry = cfg.setdefault("projects", {}).setdefault(str(project), {})
    entry["dashboard"] = True
    block = playtest(dashboard)
    if block:
        entry.setdefault("playtest", block)
    tmp = path.with_suffix(".connect.tmp")
    tmp.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    tmp.replace(path)


if __name__ == "__main__":
    configure(
        Path(os.environ["LOCALAPPDATA"]) / "StudioDesk",
        Path(sys.argv[1]),
        Path(sys.argv[2]),
    )
