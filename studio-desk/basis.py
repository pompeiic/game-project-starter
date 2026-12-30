"""What Studio Desk needs before it can do anything: T3 Code running, and an AI account in it.

Only official sign-ins are used. Claude Code and Codex each open their own login in the browser.
Studio Desk never sees a password or a token, and it doesn't pass one account on to other tools.
"""

import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from flask import jsonify, request

import coord_t3
import desk_tools as desk

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
APP = r"%LOCALAPPDATA%\Programs\t3code\T3 Code (Beta).exe"
# Fixed commands. Nothing from a page ever becomes part of one.
ACCOUNTS = {
    "claude": {
        "name": "Claude",
        "needs": "A Claude subscription, for example Pro or Max",
        "exe": ("claude.exe", r"%USERPROFILE%\.local\bin\claude.exe"),
        "status": ["auth", "status"],
        "login": ["auth", "login"],
        "package": "Anthropic.ClaudeCode",
    },
    "chatgpt": {
        "name": "ChatGPT",
        "needs": "A ChatGPT subscription, for example Plus or Pro",
        "exe": ("codex.exe", r"%LOCALAPPDATA%\Microsoft\WinGet\Links\codex.exe", "codex.cmd"),
        "status": ["login", "status"],
        "login": ["login"],
        "package": "OpenAI.Codex",
    },
}
T3_PACKAGE = "T3Tools.T3Code"
_http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_cache = {}
_lock = threading.Lock()


def find(names):
    for name in names:
        path = os.path.expandvars(name)
        if os.path.isabs(path):
            if Path(path).is_file():
                return path
        elif found := shutil.which(path):
            return found
    return ""


def t3_app():
    return find([APP])


def t3_running():
    """True when the local T3 server answers. Its own file says where."""
    try:
        with _http.open(coord_t3._origin() + "/", timeout=2) as r:
            return r.status < 500
    except (OSError, ValueError, KeyError, coord_t3.NativeError):
        return False


def start_t3():
    """Open the T3 app. Returns False when it isn't installed."""
    app = t3_app()
    if not app:
        return False
    subprocess.Popen([app], close_fds=True, creationflags=FLAGS)
    return True


def ready_providers():
    """AI services T3 can use right now, whatever way they are signed in."""
    try:
        return [x["name"] for x in coord_t3.catalog()]
    except (coord_t3.NativeError, KeyError, TypeError):
        return []


def signed_in(key):
    a = ACCOUNTS[key]
    exe = find(a["exe"])
    if not exe:
        return {"installed": False, "signedIn": False}
    try:
        r = subprocess.run([exe, *a["status"]], capture_output=True, timeout=12, creationflags=FLAGS, check=False)
        text = (r.stdout + r.stderr).decode("utf8", "replace")
        if key == "claude":
            yes = json.loads(text[text.index("{") : text.rindex("}") + 1]).get("loggedIn") is True
        else:
            yes = r.returncode == 0 and "logged in" in text.lower() and "not logged in" not in text.lower()
    except (OSError, ValueError, subprocess.SubprocessError):
        yes = False
    return {"installed": True, "signedIn": yes}


def status(fresh=False):
    """For the start screen. Account checks start other programs, so they are kept for a while."""
    running = t3_running()
    out = {"t3": {"installed": bool(t3_app() or desk.cli()), "running": running}, "accounts": [], "providers": []}
    if running:
        out["providers"] = ready_providers()
    with _lock:
        old = _cache.get("accounts")
        if fresh or not old or time.monotonic() - old[0] > (20 if not out["providers"] else 600):
            rows = [{"id": k, "name": a["name"], "needs": a["needs"], **signed_in(k)} for k, a in ACCOUNTS.items()]
            old = _cache["accounts"] = (time.monotonic(), rows)
        out["accounts"] = old[1]
    out["ready"] = running and bool(out["providers"])
    return out


def console(args):
    """A visible window, because the person has to read or confirm something there."""
    subprocess.Popen(args, creationflags=CONSOLE, close_fds=True)


def add_project(path):
    """Register a folder in T3, so its agents can start. True when T3 knows it afterwards."""
    cli = desk.cli()
    if not cli:
        return False
    try:
        # The folder is the working directory, never part of the command line.
        subprocess.run([cli, "project", "add", "."], cwd=path, capture_output=True, timeout=40, creationflags=FLAGS, check=False)
        desk.threads(path)
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def attach(app, check, field):
    @app.get("/api/setup")
    def setup_state():
        return jsonify(status("fresh" in request.args))

    @app.post("/api/setup")
    def setup_step():
        d = request.get_json()
        step, key = field(d, "step", 20), field(d, "id", 20)
        check(not request.environ.get("desk.mobile"), "Do this on your PC.")
        if step == "open-t3":
            check(start_t3(), "T3 Code isn't installed yet.")
        elif step == "install-t3":
            winget = shutil.which("winget")
            check(winget, "Windows Package Manager is missing. Get T3 Code from t3.codes.")
            console([winget, "install", "--exact", "--source", "winget", "--id", T3_PACKAGE])
        elif step in ("login", "install"):
            check(key in ACCOUNTS, "Unknown account.")
            a = ACCOUNTS[key]
            exe = find(a["exe"])
            if step == "install" or not exe:
                winget = shutil.which("winget")
                check(winget, "Windows Package Manager is missing.")
                console([winget, "install", "--exact", "--source", "winget", "--id", a["package"]])
            else:
                console([exe, *a["login"]])
            with _lock:
                _cache.clear()
            # T3 lists its services again on the next look.
            coord_t3._catalog = None
        else:
            check(False, "Unknown step.")
        return jsonify(ok=True)


def at_start():
    """Studio Desk does nothing without T3, so it opens T3 along with itself."""
    if not t3_running():
        start_t3()
