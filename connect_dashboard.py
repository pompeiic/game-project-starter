"""Connect an existing local dashboard without touching project source or auth."""

import json
import os
import sys
from pathlib import Path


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
    cfg.setdefault("projects", {}).setdefault(str(project), {})["dashboard"] = True
    tmp = path.with_suffix(".connect.tmp")
    tmp.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    tmp.replace(path)


if __name__ == "__main__":
    configure(
        Path(os.environ["LOCALAPPDATA"]) / "StudioDesk",
        Path(sys.argv[1]),
        Path(sys.argv[2]),
    )
