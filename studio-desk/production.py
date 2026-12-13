"""Reconcile reviewed deliverables with local edits and collect playtest evidence."""

import json
import re
import uuid
import zipfile

BOARD = "docs/production.md"
FIELDS = ("title", "lane", "notes", "ms")


def roadmap(text):
    rows = {}
    for line in text.splitlines():
        if not re.match(r"^\|\s*M\d", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 6:
            raise ValueError("Each production row needs six cells.")
        code, title, lane, area, evidence, notes = cells
        if (
            not re.fullmatch(r"M\d+[a-z]?", code)
            or code in rows
            or lane not in ("Backlog", "In progress", "Review", "Done")
            or not title
            or len(title) > 108
        ):
            raise ValueError("Check production ID, status and title for " + code)
        rows[code] = {
            "title": title,
            "lane": lane,
            "notes": notes,
            "ms": code + " · " + title,
            "area": area,
            "evidence": evidence,
        }
    if not rows:
        raise ValueError("No deliverables in production.md")
    return rows


def sync(p, source, legacy):
    rows = roadmap(source)
    hidden = p.get("dismissed", [])
    previous = p["tasks"]
    current = {}
    extra = []
    obsolete = set()
    for t in previous:
        key = t.get("code")
        if not key and t.get("source", "").lower() == "docs/design.md":
            key = t["ms"].split(" ")[0]
        if (
            key
            and key in rows
            and key not in current
            and (t.get("code") or key in legacy)
        ):
            current[key] = t
            obsolete.add(t["ms"])
        else:
            extra.append(t)
    updated = []
    for code, base in rows.items():
        if code in hidden:
            continue
        old = current.get(code)
        t = dict(old) if old else {"id": uuid.uuid4().hex[:16], "owner": ""}
        last = t.get("baseline") or legacy.get(code, {})
        for key in FIELDS:
            if not old or t.get(key) == last.get(key):
                t[key] = base[key]
        t.update(
            source=BOARD,
            code=code,
            baseline=base,
            area=base["area"],
            evidence=base["evidence"],
        )
        updated.append(t)
    keep = [x for x in p["milestones"] if x not in obsolete]
    tasks = updated + extra
    names = list(
        dict.fromkeys(
            [r["ms"] for r in rows.values()]
            + keep
            + [t["ms"] for t in tasks if t["ms"]]
        )
    )
    if tasks == previous and names == p["milestones"]:
        return False
    p.update(tasks=tasks, milestones=names, rev=p["rev"] + 1)
    return True


def reports(root):
    """Only copy player-facing fields. Raw settings, identifiers, logs and saves stay private."""
    results = {}
    failures = 0

    def add(data, shot, source, lead=""):
        info = json.loads(data)
        key = str(uuid.UUID(info["id"]))
        if key in results:
            if not results[key]["shot"]:
                results[key]["shot"] = shot
            return
        state = info.get("state") or {}
        seconds = state.get("match_time_s")
        clock = ""
        if isinstance(seconds, (int, float)) and seconds >= 0:
            minutes, remainder = divmod(int(seconds), 60)
            clock = f"{minutes}:{remainder:02d}"
        results[key] = {
            "id": key,
            "date": str(info.get("created_utc", ""))[:19],
            "category": str(info.get("category", "other"))[:50],
            "message": str(info.get("message", ""))[:4000],
            "build": str((info.get("build") or {}).get("sha", ""))[:12],
            "seed": str(state.get("map_seed", ""))[:32],
            "map": str(state.get("map_gen", "") or state.get("map", ""))[:90],
            "clock": clock,
            "shot": shot,
            "source": source,
            "lead": lead[:1600],
        }

    def safe(f):
        return f.resolve().is_relative_to(root) and f.is_file() and not f.is_symlink()

    errors = (
        OSError,
        ValueError,
        TypeError,
        AttributeError,
        RuntimeError,
        zipfile.BadZipFile,
        KeyError,
        OverflowError,
    )
    for f in (root / "docs/playtest/reports").glob("*/*.report.json"):
        try:
            if not safe(f) or f.stat().st_size > 5_000_000:
                continue
            num = f.name.split(".")[0]
            shot = f.with_name(num + ".jpg")
            notes = f.with_name("README.md")
            lead = ""
            if safe(notes):
                for line in notes.read_text("utf-8-sig", errors="replace").splitlines():
                    cells = line.strip("|").split("|")
                    if len(cells) >= 6 and cells[0].strip() == num:
                        lead = cells[-1].strip()
                        break
            add(f.read_bytes(), shot if safe(shot) else None, "Archive", lead)
        except errors:
            failures += 1
    for f in (root / "Saved/Playtest/Feedback").glob("*.zip"):
        try:
            if not safe(f) or f.stat().st_size > 100_000_000:
                continue
            with zipfile.ZipFile(f) as z:
                if z.getinfo("report.json").file_size > 5_000_000:
                    continue
                shot = next(
                    (
                        x
                        for x in ("screenshot.png", "screenshot.jpg")
                        if x in z.namelist() and z.getinfo(x).file_size < 25_000_000
                    ),
                    None,
                )
                add(z.read("report.json"), (f, shot) if shot else None, "Local")
        except errors:
            failures += 1
    return dict(
        sorted(results.items(), key=lambda x: x[1]["date"], reverse=True)
    ), failures


def screenshot(shot, root):
    f = shot[0] if isinstance(shot, tuple) else shot
    if not f or not f.resolve().is_relative_to(root):
        return None
    if isinstance(shot, tuple):
        with zipfile.ZipFile(f) as z:
            if z.getinfo(shot[1]).file_size < 25_000_000:
                return z.read(shot[1])
    elif f.stat().st_size < 25_000_000:
        return f.read_bytes()
    return None
