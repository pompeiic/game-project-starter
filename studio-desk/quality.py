"""Read local Unreal evidence. Never call SteamCMD or change the game checkout."""

import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import desk_tools as desk


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def head(root):
    try:
        sha = desk.git(root, "rev-parse", "HEAD").strip()
        dirty = bool(
            desk.git(root, "status", "--porcelain", "--untracked-files=normal")
        )
        return sha, dirty
    except (OSError, subprocess.SubprocessError):
        return "", True


def summary(path):
    if path.stat().st_size > 100_000_000:
        raise ValueError("Large report")
    data = path.read_bytes()
    obj = json.loads(data)
    tests = obj.get("tests", [])
    failures = [
        x["fullTestPath"]
        for x in tests
        if x.get("state") not in ("Success", "SuccessWithWarnings")
    ]
    count = sum(int(obj.get(k, 0)) for k in ("succeeded", "succeededWithWarnings"))
    failed = int(obj.get("failed", 0))
    pending = int(obj.get("notRun", 0)) + int(obj.get("inProcess", 0))
    ok = count > 0 and count == len(tests) and failed == pending == 0 and not failures
    return {
        "name": path.parent.name,
        "hash": digest(data),
        "date": str(obj.get("reportCreatedOn", "")),
        "passed": ok,
        "success": count,
        "failed": failed,
        "pending": pending,
        "failures": failures[:25],
        "warnings": obj.get("succeededWithWarnings", 0),
        "sample": [t["fullTestPath"] for t in tests[:3]],
    }


def reports(root):
    rows = []
    for f in (root / "Saved").glob("TestReport*/index.json"):
        if not f.resolve().is_relative_to(root):
            continue
        try:
            rows.append(summary(f))
        except (ValueError, TypeError, AttributeError, OSError, KeyError):
            rows.append(
                {
                    "name": f.parent.name,
                    "date": "",
                    "error": "Unreadable or incomplete report",
                }
            )
    return sorted(rows, key=lambda x: x["date"], reverse=True)


def receipts(root):
    f = root / "Saved/Steam/releases.log"
    if not f.is_file() or not f.resolve().is_relative_to(root):
        return []
    result = []
    for line in f.read_text("utf-8-sig", errors="replace").splitlines()[-200:]:
        fields = line.split(" | ")
        if len(fields) < 9:
            continue
        date, outcome, mode, rev, config, build, live = fields[:7]
        sha = rev.removeprefix("commit ")
        if not re.fullmatch("[a-fA-F0-9]{7,40}", sha):
            continue
        result.append(
            {
                "date": date,
                "sha": sha,
                "config": config,
                "mode": mode,
                "ok": outcome == "OK",
                "build": build.removeprefix("BuildID "),
                "branch": live.removeprefix("SetLive ").strip("'"),
                "folder": Path(fields[-3]).parent.name,
            }
        )
    return result[::-1]


def packages(parent, logs, executable=None):
    rows = []
    if not parent:
        return rows
    base = Path(parent).resolve()
    for f in sorted(base.glob("*/Windows/BuildInfo.txt"), reverse=True)[:50]:
        if not f.resolve().is_relative_to(base):
            continue
        win = f.parent
        folder = win.parent
        try:
            meta = dict(
                line.split(": ", 1)
                for line in f.read_text("utf-8-sig", errors="replace").splitlines()
                if ": " in line
            )
            rev = meta.get("Commit", "").split(" ")[0]
            config = meta.get("Config", "")
            if not re.fullmatch("[a-f0-9]{7,64}", rev):
                continue
            log = folder / f"package_{config}.log"
            success = False
            if config in ("Shipping", "Development") and log.is_file():
                with log.open("rb") as stream:
                    stream.seek(max(0, log.stat().st_size - 5000))
                    success = b"BUILD SUCCESSFUL" in stream.read()
            checks = {
                "Shipping": config == "Shipping",
                "Clean source": "uncommitted" not in meta["Commit"].lower(),
                "Full cook": meta.get("Cook", "").lower() == "full",
                "Packaging log": success,
                "Game executable": bool(
                    executable
                    and Path(executable).name == executable
                    and (win / executable).is_file()
                ),
                "Crash reporter": all(
                    (win / file).is_file()
                    for file in (
                        "Engine/Binaries/Win64/CrashReportClient.exe",
                        "Engine/Programs/CrashReportClient/Content/Paks/CrashReportClient.pak",
                    )
                ),
                "Symbols": any((folder / "Symbols").glob("*.pdb")),
                "No steam_appid.txt": not any(win.rglob("steam_appid.txt")),
            }
            linked = [
                x
                for x in logs
                if x["folder"] == folder.name
                and rev.startswith(x["sha"])
                and x["config"] == config
                and x["mode"] == "upload"
                and x["ok"]
            ]
            rows.append(
                {
                    "name": folder.name,
                    "sha": rev,
                    "source": meta["Commit"],
                    "date": meta.get("Packaged", ""),
                    "config": config,
                    "checks": checks,
                    "receipt": linked[0]["build"] if linked else "",
                    "smoke": [x.stem for x in folder.glob("smoke_*.log")],
                }
            )
        except (ValueError, OSError):
            continue
    return rows


def run(root, job, output, progress):
    """Use only the project's fixed build and test scripts. Unique reports prevent stale passes."""
    tag = "Desk" + job["id"]
    log = output / (tag + ".txt")
    output.mkdir(parents=True, exist_ok=True)
    job["sha"], job["dirty"] = head(root)
    with log.open("wb") as stream:
        for step, script, extra in [
            ("Building", "build.ps1", []),
            ("Testing", "test.ps1", ["-Filter", job["filter"], "-Tag", tag]),
        ]:
            path = root / "Scripts" / script
            if not path.is_file() or not path.resolve().is_relative_to(root):
                raise ValueError("Untrusted script location")
            job.update(status=step)
            progress()
            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(path),
                    *extra,
                ],
                cwd=root,
                stdout=stream,
                stderr=subprocess.STDOUT,
                check=False,
                creationflags=desk.FLAGS,
            )
            job[step] = result.returncode
            if result.returncode and step == "Building":
                return "Failed"
    f = root / "Saved" / ("TestReport_" + tag) / "index.json"
    if not f.is_file() or not f.resolve().is_relative_to(root):
        return "Missing results"
    job["report"] = summary(f)
    end, dirty = head(root)
    job["dirty"] |= dirty
    if end != job["sha"]:
        return "Revision changed"
    return "Passed" if not job["Testing"] and job["report"]["passed"] else "Failed"


def linked(config):
    if not config or not desk.cli():
        return []
    try:
        raw = subprocess.check_output(
            [desk.cli(), "environment", "list", "--json"],
            timeout=12,
            creationflags=desk.FLAGS,
            stderr=subprocess.DEVNULL,
        )
        rows = json.loads(raw)
        return [
            {"id": x["environmentId"], "name": x["label"], "status": x["status"]}
            for x in rows
            if x["environmentId"] == config["environmentId"]
            and x["label"] == config["label"]
        ]
    except (OSError, KeyError, ValueError, TypeError, subprocess.SubprocessError):
        return []


def relay(config, label, prompt, base, model):
    return f"""The user explicitly requests one separate T3 thread on their linked {config["label"]} for the reviewed task below.
Use t3_environment_links and verify environment {config["environmentId"]} and project {config["projectId"]} before launch. Use t3_thread_launch there with title {label}, clientRequestId {label}, provider instance {model[0]}, model {model[1]}, workspaceStrategy type worktree, baseRef {base}, startFromOrigin true, branch desk/{label.lower()}. Use the task text below as its entire message. Read back the thread to verify its start. Return its T3 link. Do not execute the task on this PC. If the machine, revision, or provider is unavailable, report the blocker. No local changes. Do not transfer files or credentials.

Remote task
{prompt}"""
