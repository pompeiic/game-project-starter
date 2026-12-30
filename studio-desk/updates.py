"""Tell the director about a newer Studio Desk and install it with one click.

A Git copy moves forward to its own remote. A downloaded ZIP is replaced with the newest one.
Projects, boards and answers live in the data folder and are never touched. The new version has
to answer within a few minutes, otherwise the old one comes back by itself.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

from flask import jsonify, request

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SOURCE = "https://raw.githubusercontent.com/pompeiic/game-project-starter/main/studio-desk/version.json"
ZIP = "https://codeload.github.com/pompeiic/game-project-starter/zip/refs/heads/main"
EVERY = 6 * 3600
ZIP_MAX = 200_000_000
LAUNCHER = "Start Studio Desk.cmd"
_state = {"at": 0.0, "found": None}
_lock = threading.Lock()


def git(root, *args, timeout=60):
    # Never ask for a password in a hidden window.
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, timeout=timeout, check=True, creationflags=FLAGS, env=env
    ).stdout.decode("utf8", "replace").strip()


def releases(text):
    """[{version, notes}], newest first. An unreadable file means no notes."""
    try:
        rows = json.loads(text)["releases"]
        return [
            {"version": str(r["version"])[:20], "notes": [str(n)[:200] for n in r["notes"]][:8]}
            for r in rows
            if re.fullmatch(r"\d+(\.\d+){2,3}", str(r["version"]))
        ]
    except (KeyError, TypeError, ValueError):
        return []


def order(version):
    return tuple(map(int, version.split(".")))


def newer(rows, current):
    return [r for r in rows if order(r["version"]) > order(current)]


def current(base):
    try:
        rows = releases((base / "version.json").read_text("utf8"))
    except OSError:
        rows = []
    return rows[0]["version"] if rows else "0.0.0"


def look(base):
    """What could be installed. No change on disk except Git's own list of remote commits."""
    have = current(base)
    out = {"version": have, "available": False, "notes": [], "blocked": "", "kind": "zip"}
    try:
        root = Path(git(base, "rev-parse", "--show-toplevel"))
        git(root, "rev-parse", "@{u}")
        out["kind"] = "git"
    except (OSError, subprocess.SubprocessError):
        root = None
    if root:
        git(root, "fetch", "--quiet", timeout=90)
        behind = int(git(root, "rev-list", "--count", "HEAD..@{u}"))
        if not behind:
            return out
        inside = base.resolve().relative_to(root.resolve()).as_posix()
        name = "version.json" if inside == "." else inside + "/version.json"
        try:
            rows = newer(releases(git(root, "show", "@{u}:" + name)), have)
        except subprocess.SubprocessError:
            rows = []
        out.update(available=True, latest=rows[0]["version"] if rows else "", notes=[n for r in rows for n in r["notes"]][:10])
        if git(root, "status", "--porcelain", "--untracked-files=no"):
            out["blocked"] = "Files in the Studio Desk folder were changed, so an update could overwrite that work."
        elif int(git(root, "rev-list", "--count", "@{u}..HEAD")):
            out["blocked"] = "This copy has its own changes that aren't in the published version."
        return out
    if not (base.parent / "template").is_dir():
        # Neither a clone nor the unpacked kit: nothing safe to replace.
        return out
    with urllib.request.urlopen(SOURCE, timeout=15) as r:
        rows = newer(releases(r.read(200_000).decode("utf8", "replace")), have)
    if rows:
        out.update(available=True, latest=rows[0]["version"], notes=[n for r in rows for n in r["notes"]][:10])
    return out


def check_now(base, force=False):
    with _lock:
        if force or not _state["found"] or time.time() - _state["at"] > EVERY:
            try:
                _state["found"] = look(base)
            except (OSError, ValueError, subprocess.SubprocessError):
                # No internet is no news.
                _state["found"] = {"version": current(base), "available": False, "notes": [], "blocked": "", "kind": ""}
            _state["at"] = time.time()
        return dict(_state["found"])


# --- the helper: runs from a temporary copy while Studio Desk is closed ------------------------


def answers(port, seconds):
    end = time.time() + seconds
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3) as r:
                if b"<title>Studio Desk</title>" in r.read(4000):
                    return True
        except OSError:
            pass
        time.sleep(1)
    return False


def closed(port, seconds):
    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).close()
        except OSError:
            return True
        time.sleep(0.5)
    return False


def unpack(blob, target):
    """The kit's folder inside the ZIP. Refuses anything that would land outside."""
    with zipfile.ZipFile(blob) as z:
        if sum(i.file_size for i in z.infolist()) > ZIP_MAX * 3:
            raise ValueError("Too large")
        for i in z.infolist():
            if not (target / i.filename).resolve().is_relative_to(target.resolve()):
                raise ValueError("Unsafe path")
        z.extractall(target)
    top = next(d for d in target.iterdir() if d.is_dir())
    if not (top / "studio-desk/studio.py").is_file() or not releases((top / "studio-desk/version.json").read_text("utf8")):
        raise ValueError("Not a Studio Desk download")
    return top


def replace_files(source, root, backup):
    """Copy new files over the old ones and keep what they replaced. Extra files stay."""
    for f in source.rglob("*"):
        if not f.is_file():
            continue
        name = f.relative_to(source)
        old = root / name
        if old.is_file():
            if old.read_bytes() == f.read_bytes():
                continue
            (backup / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old, backup / name)
        old.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, old)


def install(job, start, up=answers):
    """Move forward, start, and go back if the new version doesn't answer. Returns the result."""
    base, port = Path(job["base"]), job["port"]
    before = current(base)
    undo = None
    try:
        if job["kind"] == "git":
            root = git(base, "rev-parse", "--show-toplevel")
            old = git(root, "rev-parse", "HEAD")
            git(root, "merge", "--ff-only", "@{u}")
            undo = lambda: git(root, "reset", "--keep", old)  # noqa: E731
        else:
            root, work = base.parent, Path(tempfile.mkdtemp(prefix="desk-new-"))
            backup = Path(job["home"]) / "before-update"
            shutil.rmtree(backup, ignore_errors=True)
            backup.mkdir(parents=True)
            blob = work / "kit.zip"
            with urllib.request.urlopen(job.get("zip", ZIP), timeout=60) as r, open(blob, "wb") as f:
                shutil.copyfileobj(r, f)
            top = unpack(blob, work / "files")
            undo = lambda: replace_files(backup, root, Path(tempfile.mkdtemp(prefix="desk-old-")))  # noqa: E731
            replace_files(top, root, backup)
            shutil.rmtree(work, ignore_errors=True)
    except (OSError, ValueError, StopIteration, zipfile.BadZipFile, subprocess.SubprocessError):
        if undo:
            undo()
        start()
        return {"ok": False, "version": before, "text": "The update couldn't be loaded. Your version is unchanged."}
    start()
    if up(port, 240):
        return {"ok": True, "version": current(base), "text": "Studio Desk is up to date."}
    undo()
    start()
    return {"ok": False, "version": before, "text": "The new version didn't start, so the previous one is back."}


def helper(job):
    if not closed(job["port"], 60):
        return
    os.environ["STUDIO_NO_OPEN"] = "1"
    launcher = Path(job["base"]) / LAUNCHER
    result = install(job, lambda: os.startfile(str(launcher), cwd=str(launcher.parent)))
    (Path(job["home"]) / "update-result.json").write_text(json.dumps(result), "utf8")


def attach(app, base, home, port, check, leave):
    @app.get("/api/update")
    def update_state():
        out = check_now(base, "now" in request.args)
        note = home / "update-result.json"
        try:
            out["result"] = json.loads(note.read_text("utf8"))
        except (OSError, ValueError):
            out["result"] = None
        return jsonify(out)

    @app.post("/api/update")
    def update_apply():
        check(not request.environ.get("desk.mobile"), "Update it on your PC.")
        if request.get_json().get("seen") is True:
            (home / "update-result.json").unlink(missing_ok=True)
            return jsonify(ok=True)
        found = check_now(base, True)
        check(found["available"], "You already have the newest version.")
        check(not found["blocked"], found["blocked"])
        # The helper must not live in the folder it replaces.
        work = Path(tempfile.mkdtemp(prefix="desk-update-"))
        script = work / "updates_helper.py"
        shutil.copyfile(__file__, script)
        job = {"base": str(base), "home": str(home), "port": port, "kind": found["kind"]}
        (work / "job.json").write_text(json.dumps(job), "utf8")
        subprocess.Popen(
            [sys.executable, "-B", str(script), str(work / "job.json")],
            cwd=work,
            close_fds=True,
            creationflags=FLAGS | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        threading.Timer(1.0, leave).start()
        return jsonify(ok=True)


if __name__ == "__main__":
    helper(json.loads(Path(sys.argv[1]).read_text("utf8")))
