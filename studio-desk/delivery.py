"""Studio Desk delivery views and explicit actions."""

import io
import re
import secrets
import threading
from pathlib import Path

from flask import abort, jsonify, request, send_file
from PIL import Image

import quality
import visuals


def attach(
    app,
    home,
    get,
    settings,
    index,
    reviewed,
    review_files,
    check,
    field,
    lock,
    save,
    state,
):
    running = set()

    def update(p):
        p["rev"] += 1
        save()
        return jsonify(tasks=p["tasks"], rev=p["rev"])

    def scene_path(p, name):
        check(isinstance(name, str) and name in index(p)[1], "Unknown screenshot.")
        root = reviewed(p) if name in review_files[p["id"]] else Path(p["path"])
        f = (root / name).resolve()
        check(
            f.is_relative_to(root) and f.is_file() and f.stat().st_size <= 60_000_000,
            "Screenshot is no longer available.",
        )
        return f

    def snapshot_path(p, name, key):
        if not key:
            return scene_path(p, name)
        check(
            re.fullmatch("[a-f0-9]{64}", key)
            and any(x["hash"] == key for x in p.get("scenes", {}).get(name, [])),
            "Unknown capture.",
        )
        return home / "captures" / p["id"] / key

    def capture(p, name, revisions):
        path = scene_path(p, name)
        checkout = reviewed(p) if name in review_files[p["id"]] else Path(p["path"])
        if checkout not in revisions:
            revisions[checkout] = quality.head(checkout)
        shot = visuals.snapshot(path, home / "captures" / p["id"], *revisions[checkout])
        return visuals.transition(p.setdefault("scenes", {}).setdefault(name, []), shot)

    @app.get("/api/<pid>/delivery")
    def overview(pid):
        p = get(pid)
        root = Path(p["path"])
        opts = settings(p)
        logs = quality.receipts(root)
        builds = quality.packages(opts.get("builds"), logs, opts.get("executable"))
        reports = quality.reports(root)
        rev, dirty = quality.head(root)
        with lock:
            jobs = [dict(x) for x in p.get("checks", [])]
            for j in jobs:
                if (
                    j["status"] in ("Queued", "Building", "Testing")
                    and j["id"] not in running
                ):
                    j["status"] = "Interrupted"
            return jsonify(
                builds=builds,
                receipts=logs,
                reports=reports,
                sha=rev,
                dirty=dirty,
                jobs=jobs,
                allowed=opts.get("verification") == "unreal"
                and (root / "Scripts/test.ps1").is_file()
                and (root / "Scripts/build.ps1").is_file(),
                tasks=p["tasks"],
                rev=p["rev"],
            )

    @app.get("/api/<pid>/machines")
    def machines(pid):
        return jsonify(rows=quality.linked(settings(get(pid)).get("laptop")))

    @app.post("/api/<pid>/delivery")
    def action(pid):
        d = request.get_json()
        with lock:
            p = get(pid)
            check(d.get("rev") == p["rev"], "Board changed. Refresh first.")
            t = next((x for x in p["tasks"] if x["id"] == d.get("id")), None)
            check(t and not t.get("launch"), "Choose an available task.")
            kind = field(d, "action")
            note = field(d, "note", 2000)
            root = Path(p["path"])
            if kind == "verify":
                check(
                    settings(p).get("verification") == "unreal",
                    "Project scripts must be enabled in local settings.",
                )
                check(not running, "A verification run is already active.")
                filt = field(d, "filter", 140)
                check(
                    re.fullmatch(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*", filt),
                    "Use a dotted project automation filter.",
                )
                job = {
                    "criteria": t.get("notes", ""),
                    "attachments": t.get("attachments", []),
                    "id": secrets.token_hex(6),
                    "task": t["id"],
                    "title": t["title"],
                    "date": quality.now(),
                    "status": "Queued",
                    "filter": filt,
                }
                p.setdefault("checks", []).insert(0, job)
                running.add(job["id"])
                save()

                def work():
                    # Only publish whole progress snapshots under the store lock.
                    local = dict(job)

                    def progress():
                        with lock:
                            job.update(local)
                            save()

                    try:
                        result = quality.run(root, local, home / "runs", progress)
                    except Exception as exc:  # noqa: BLE001 - always release the background job slot
                        result = "Error · " + type(exc).__name__
                    with lock:
                        job.update(local, status=result, finished=quality.now())
                        running.discard(job["id"])
                        save()

                threading.Thread(target=work, daemon=True).start()
                return jsonify(job=job)
            record = {"kind": kind, "date": quality.now(), "note": note}
            if kind == "report":
                row = next(
                    (
                        x
                        for x in quality.reports(root)
                        if x.get("hash") == d.get("hash") and x.get("hash")
                    ),
                    None,
                )
                check(row, "Test report changed. Reload the evidence list.")
                record["report"] = row
            elif kind == "package":
                build = next(
                    (
                        x
                        for x in quality.packages(
                            settings(p).get("builds"), quality.receipts(root)
                        )
                        if x["name"] == d.get("name")
                    ),
                    None,
                )
                check(build, "Unknown package.")
                record["build"] = build
            elif kind in ("approve", "changes", "reviewed", "tested"):
                check(note, "Record your finding or acceptance evidence.")
                rev = field(d, "revision", 64)
                check(
                    re.fullmatch("[0-9a-f]{7,64}", rev),
                    "Enter the candidate Git commit.",
                )
                record["revision"] = rev
                record["criteria"] = t.get("notes", "")
                history = t.get("events", [])
                if kind == "approve":
                    gates = set()
                    for x in history:
                        if x.get("kind") in ("changes", "implementation"):
                            gates.clear()
                        if x.get("kind") in ("reviewed", "tested") and (
                            x.get("revision") != rev
                            or x.get("criteria") != t.get("notes", "")
                        ):
                            gates.clear()
                        if x.get("revision") == rev:
                            gates.add(x["kind"])
                    check(
                        {"reviewed", "tested"} <= gates,
                        "Record review and test evidence for this exact revision first.",
                    )
                    t["lane"] = "Done"
                else:
                    t["lane"] = "In progress" if kind == "changes" else "Review"
            elif kind == "issue":
                record["blocking"] = bool(d.get("blocking"))
                t["blocking"] = record["blocking"]
            else:
                abort(400, description="Unknown delivery action.")
            t.setdefault("events", []).append(record)
            return update(p)

    @app.get("/api/<pid>/scenes")
    def scenes(pid):
        p = get(pid)
        return jsonify(history=p.get("scenes", {}), pairs=visuals.pairs(index(p)[1]))

    @app.post("/api/<pid>/scenes")
    def track(pid):
        p = get(pid)
        d = request.get_json()
        with lock:
            name = field(d, "name", 1024)
            if name and d.get("stop") is True:
                p.get("scenes", {}).pop(name, None)
                save()
                return jsonify(stopped=True)
            check(
                not name
                or name in p.get("scenes", {})
                or len(p.get("scenes", {})) < 100,
                "Already tracking 100 scenes.",
            )
            names = [name] if name else list(p.get("scenes", {}))
            check(len(names) <= 100, "Select up to 100 tracked scenes.")
            missing = []
            added = 0
            revisions = {}
            for key in names:
                if key not in index(p)[1]:
                    missing.append(key)
                    continue
                try:
                    added += int(capture(p, key, revisions))
                except (OSError, ValueError):
                    missing.append(key)
            if added:
                save()
            return jsonify(history=p.get("scenes", {}), added=added, missing=missing)

    @app.get("/api/<pid>/compare")
    def diff(pid):
        p = get(pid)
        q = request.args
        a, b = q.get("left", ""), q.get("right", "")
        ka, kb = q.get("a"), q.get("b")
        check((a == b and ka and kb) or (not ka and not kb), "Select two captures.")
        try:
            left = snapshot_path(p, a, ka)
            right = snapshot_path(p, b, kb)
            if q.get("view") in ("left", "right"):
                return send_file(
                    left if q["view"] == "left" else right,
                    mimetype="image/"
                    + (
                        "jpeg"
                        if a.lower().endswith((".jpg", ".jpeg"))
                        else "webp"
                        if a.lower().endswith(".webp")
                        else "png"
                    ),
                )
            stats, heat = visuals.compare(left, right)
            if q.get("view") == "delta" and heat:
                return send_file(io.BytesIO(heat), mimetype="image/png")
            return jsonify(stats)
        except (ValueError, OSError, Image.DecompressionBombError):
            abort(
                400,
                description="Cannot compare these captures. Check the files and their dimensions.",
            )
