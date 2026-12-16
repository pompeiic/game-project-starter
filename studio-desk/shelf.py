"""Library shelves: the development journal, recently changed documents and the disk report.

The journal is docs/journal/*.md written with the dev-journal skill. Each entry starts with
"# Title", then "Date: ... · Chapter: ... · Kind: ..." and an optional "Cover: media/x.jpg".
"""

import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath

JOURNAL = "docs/journal/"
FIELD = re.compile(r"(Date|Chapter|Kind)\s*:\s*([^·|\n]+)", re.IGNORECASE)
DATED = re.compile(r"(\d{4}-\d{2}-\d{2})")


def _entry(name, text, images):
    lines = text.splitlines()
    title = next((x[2:].strip() for x in lines if x.startswith("# ")), "")
    entry = {"file": name, "title": title or PurePosixPath(name).stem}
    dated = DATED.match(PurePosixPath(name).name)
    entry["date"] = dated[1] if dated else ""
    entry["chapter"] = entry["kind"] = entry["cover"] = entry["summary"] = ""
    folder = PurePosixPath(name).parent
    for line in lines[:12]:
        for key, value in FIELD.findall(line):
            entry[key.lower()] = value.strip()
        if line.lower().startswith("cover:"):
            ref = line.split(":", 1)[1].strip()
            path = os.path.normpath(str(folder / ref)).replace("\\", "/")
            if path in images:
                entry["cover"] = path
    for line in lines:
        line = line.strip()
        if (
            not line
            or line.startswith(("#", "!", "|", ">", "-", "*"))
            or FIELD.match(line)
            or line.lower().startswith(("cover:", "backfilled"))
        ):
            continue
        entry["summary"] = re.sub(r"^What changed:\s*", "", line)[:240]
        break
    if not entry["cover"]:
        # The first image the entry shows, when it has no Cover line.
        for ref in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", text):
            path = os.path.normpath(str(folder / ref)).replace("\\", "/")
            if path in images:
                entry["cover"] = path
                break
    return entry


def journal(docs, images):
    """Journal entries, newest first. docs maps name -> text; images is a list of names."""
    known = set(images)
    rows = [
        _entry(name, text, known)
        for name, text in docs.items()
        if name.startswith(JOURNAL)
        and name.count("/") == 2
        and not name.lower().endswith("/readme.md")
    ]
    return sorted(rows, key=lambda e: (e["date"], e["file"]), reverse=True)


def recent(root, docs, count=10):
    """The documents changed most recently in the project folder."""
    stamped = []
    for name in docs:
        try:
            stamped.append((Path(root, name).stat().st_mtime, name))
        except OSError:
            continue
    return [name for _, name in sorted(stamped, reverse=True)[:count]]


def disk(root):
    """This PC's last disk-cleanup report for the project (disk-cleanup skill), or None."""
    path = Path(root).resolve()
    key = hashlib.sha1(str(path).lower().encode()).hexdigest()[:8]
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "GameCleanup"
    try:
        report = json.loads(
            (base / ("%s-%s.json" % (path.name, key))).read_text("utf8")
        )
    except (OSError, ValueError):
        return None
    return {
        "date": report.get("date", ""),
        "freed": report.get("freed", 0),
        "removed": len(report.get("removed", [])),
        "needsLook": [
            {"path": x.get("path", ""), "why": x.get("why", "")}
            for x in report.get("needsLook", [])[:20]
        ],
    }
