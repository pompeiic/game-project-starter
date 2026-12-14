"""Human review records live on the desk. A project can pin trusted local previews."""

import base64
import io
import json
import re
import subprocess
from pathlib import Path

from flask import abort, jsonify, request, send_file
from PIL import Image, ImageOps

import quality


def guide(t, opts):
    lines = [x.strip(" -*") for x in t.get("notes", "").splitlines() if x.strip()][:8]
    # No written guide: the review page shows the task text itself, without a separate checklist.
    return (t["title"], "", lines, "")


def trusted_preview(t, opts):
    return opts.get("previews", {}).get(t.get("code") or t["id"], {})


def module_name(cfg):
    name = cfg.get("module", "")
    if name and re.fullmatch(r"[a-zA-Z0-9_]+", name):
        return name
    files = list(Path(cfg["root"]).glob("*.uproject"))
    return files[0].stem if len(files) == 1 else ""


def packet(p, t, opts):
    title, setup, steps, limits = guide(t, opts)
    cfg = trusted_preview(t, opts)
    events = t.get("events", [])
    # New work after the registered build (a new agent, or notes sent back to the same agent)
    # means that build no longer shows the current result.
    rev = next(
        (
            (
                ""
                if x["kind"] in ("implementation", "changes")
                else x.get("revision", "")
            )
            for x in reversed(events[cfg.get("startEvent", 0) :])
            if x["kind"]
            in ("review", "testing", "reviewed", "tested", "implementation")
            or (x["kind"] == "changes" and x.get("sent") is True)
        ),
        cfg.get("revision", ""),
    )
    if rev and cfg.get("revision", "").startswith(rev) and len(rev) >= 7:
        rev = cfg["revision"]
    if not re.fullmatch("[a-f0-9]{7,64}", rev):
        rev = ""
    key = quality.digest(
        json.dumps(
            [
                rev,
                t["title"],
                t.get("notes"),
                steps,
                cfg.get("hash"),
                sum(1 for e in events if e["kind"] == "implementation"),
            ],
            sort_keys=True,
        ).encode()
    )
    ready = False
    report = None
    if cfg.get("revision") and rev == cfg["revision"] and cfg.get("root"):
        root = Path(cfg["root"])
        ready = (
            bool(module_name(cfg))
            and not cfg.get("scenario")
            and all(
                f.is_file()
                for f in (
                    root / (module_name(cfg) + ".uproject"),
                    root / ("Binaries/Win64/UnrealEditor-" + module_name(cfg) + ".dll"),
                    Path(cfg["engine"]),
                )
            )
            and bool(cfg.get("hash"))
        )
        f = root / "Saved/TestReport_Review/index.json"
        if f.is_file() and cfg.get("report"):
            try:
                result = quality.summary(f)
                if result["hash"] == cfg["report"]:
                    report = result
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                pass
    return {
        "title": title,
        "setup": setup,
        "direct": False,
        "steps": steps,
        "limits": limits,
        "finding": cfg.get("finding", "") if rev and rev == cfg.get("revision") else "",
        "revision": rev,
        "key": key,
        "ready": ready,
        "captures": cfg.get("captures", [])
        if rev and rev == cfg.get("revision")
        else [],
        "report": report,
        "pr": cfg.get("pr") if rev == cfg.get("revision") else None,
    }


def launch(cfg, check):
    root = Path(cfg["root"])
    check(
        module_name(cfg) and not cfg.get("scenario"),
        "Register a compatible preview first.",
    )
    engine = Path(cfg["engine"])
    dll = root / ("Binaries/Win64/UnrealEditor-" + module_name(cfg) + ".dll")
    check(
        quality.digest(dll.read_bytes()) == cfg["hash"],
        "Preview changed. Rebuild and register it again.",
    )
    return subprocess.Popen(
        [
            str(engine),
            str(root / (module_name(cfg) + ".uproject")),
            "-game",
            "-windowed",
            "-ResX=1440",
            "-ResY=810",
            "-ExecCmds=r.SetRes 1440x810w",
            "-NoSteam",
            "-DisablePython",
            "-DisablePlugins=ModelContextProtocol,MCPClientToolset",
            "-nosplash",
        ],
        cwd=root,
    )


def attach(app, home, get, settings, check, field, lock, save, known_report):
    processes = {}

    def lookup(pid, tid):
        p = get(pid)
        t = next((x for x in p["tasks"] if x["id"] == tid), None)
        check(t, "Unknown task.")
        return p, t, packet(p, t, settings(p))

    @app.get("/api/<pid>/review/<tid>")
    def read_review(pid, tid):
        with lock:
            p, _t, data = lookup(pid, tid)
            return jsonify(**data, rev=p["rev"])

    @app.post("/api/<pid>/review/<tid>")
    def update(pid, tid):
        d = request.get_json()
        with lock:
            p, t, data = lookup(pid, tid)
            action = field(d, "action")
            # Opening the preview changes nothing, so only the build itself must match.
            check(
                d.get("key") == data["key"]
                and (action == "launch" or d.get("rev") == p["rev"]),
                "Review changed. Refresh first.",
            )
            if action == "launch":
                check(data["ready"], "No matching build available.")
                proc = processes.get((pid, tid))
                check(
                    not proc or proc.poll() is not None, "The preview is already open."
                )
                try:
                    processes[pid, tid] = launch(trusted_preview(t, settings(p)), check)
                except OSError:
                    abort(400, description="Could not start this preview.")
                return jsonify(started=True)
            check(
                action in ("save", "defer", "changes", "accept"),
                "Select a review decision.",
            )
            build = field(d, "build", 100) if not data["revision"] else ""
            checks = d.get("checks")
            note = field(d, "note", 4000)
            check(
                isinstance(checks, list)
                and len(checks) == len(data["steps"])
                and all(x in ("Open", "Pass", "Fail", "Blocked") for x in checks),
                "Invalid checklist.",
            )
            check(
                action != "accept"
                or (
                    all(x == "Pass" for x in checks)
                    and note
                    and (data["revision"] or build)
                ),
                "Pass every check and identify the candidate and evidence before accepting.",
            )
            check(
                action not in ("defer", "changes") or note,
                "Explain what needs attention.",
            )
            check(
                action != "accept" or not data["report"] or data["report"]["passed"],
                "Review the failed preview tests first.",
            )
            check(not t.get("launch"), "Wait for the current agent launch.")
            record = {
                "key": data["key"],
                "build": build,
                "revision": data["revision"],
                "checks": checks,
                "steps": data["steps"],
                "note": note,
                "action": action,
                "date": quality.now(),
            }
            last = t.get("playReview", {})
            if last.get("key") == data["key"]:
                record["shots"] = last.get("shots", [])
            if d.get("photo"):
                check(len(record.get("shots", [])) < 8, "Eight captures per review.")
                try:
                    blob = base64.b64decode(field(d, "photo", 245000), validate=True)
                    with Image.open(io.BytesIO(blob)) as img:
                        check(
                            img.width * img.height <= 4_000_000, "Use a smaller image."
                        )
                        out = io.BytesIO()
                        ImageOps.exif_transpose(img).convert("RGB").save(
                            out, "JPEG", quality=90
                        )
                except (ValueError, OSError, Image.DecompressionBombError):
                    abort(400, description="Invalid capture.")
                name = quality.digest(out.getvalue())
                folder = home / "review-images" / pid
                folder.mkdir(parents=True, exist_ok=True)
                (folder / (name + ".jpg")).write_bytes(out.getvalue())
                record["shots"] = [
                    *record.get("shots", []),
                    {"id": name, "label": field(d, "label", 140)},
                ]
            if last and (last["key"] != data["key"] or last["action"] != "save"):
                t.setdefault("pastReviews", []).append(last)
            t["playReview"] = record
            if action == "changes":
                # No agent works on it yet, so the task waits in Backlog (shown as To do).
                t["lane"] = "Backlog"
            if action != "save":
                t.setdefault("events", []).append(
                    {
                        "kind": "changes"
                        if action == "changes"
                        else "playtest " + action,
                        "note": note,
                        "date": record["date"],
                        "revision": data["revision"],
                    }
                )
            p["rev"] += 1
            save()
            return jsonify(tasks=p["tasks"], rev=p["rev"])

    @app.get("/api/<pid>/captures/<key>")
    def capture(pid, key):
        get(pid)
        check(re.fullmatch("[a-f0-9]{64}", key), "Invalid capture.")
        f = home / "review-images" / pid / (key + ".jpg")
        if not f.is_file():
            abort(404)
        return send_file(f, mimetype="image/jpeg")

    @app.post("/api/<pid>/triage")
    def triage(pid):
        d = request.get_json()
        with lock:
            p = get(pid)
            key = field(d, "id", 120)
            check(
                p["rev"] == d.get("rev") and known_report(p, key),
                "Report changed. Refresh first.",
            )
            status = field(d, "status")
            check(
                status
                in (
                    "New",
                    "Investigating",
                    "Retest",
                    "Archived",
                    "Resolved",
                    "Duplicate",
                ),
                "Invalid status.",
            )
            note = field(d, "note", 1600)
            check(
                status not in ("Resolved", "Duplicate") or note,
                "Add evidence or the original report reference.",
            )
            if "task" in d:
                tid = field(d, "task", 100)
                old = next((x for x in p["tasks"] if x.get("report") == key), None)
                target = next((x for x in p["tasks"] if x["id"] == tid), None)
                check(
                    not tid or (target and target.get("report") in (None, "", key)),
                    "Choose an unlinked task.",
                )
                check(
                    not any(x and x.get("launch") for x in (old, target)),
                    "A task launch is pending.",
                )
                if old:
                    old.pop("report", None)
                if target:
                    target["report"] = key
            p.setdefault("triage", {})[key] = {
                "status": status,
                "note": note,
                "date": quality.now(),
            }
            p["rev"] += 1
            save()
            return jsonify(triage=p["triage"], tasks=p["tasks"], rev=p["rev"])
