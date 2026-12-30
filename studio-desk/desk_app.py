"""Studio Desk as a Windows app: icons, start with Windows, quit."""

import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

from flask import jsonify, request

import companion

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NAME = "Studio Desk.lnk"
# The script is fixed. Paths travel in an environment variable, never on the command line.
MAKE = (
    "$d=$env:DESK_LINK|ConvertFrom-Json;$s=(New-Object -ComObject WScript.Shell).CreateShortcut($d.link);"
    "$s.TargetPath=$d.target;$s.Arguments=$d.args;$s.WorkingDirectory=$d.cwd;$s.IconLocation=$d.icon;"
    "$s.Description='Studio Desk';$s.Save()"
)
WHERE = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "'Desktop','Programs','Startup'|%{[Environment]::GetFolderPath($_)}"
)


def powershell(script, **env):
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), r"System32\WindowsPowerShell\v1.0\powershell.exe")
    return subprocess.run(
        [exe, "-NoProfile", "-NonInteractive", "-Command", script],
        env={**os.environ, **env}, capture_output=True, timeout=30, creationflags=FLAGS, check=True,
    ).stdout.decode("utf8", "replace")


def folders():
    """Where Windows keeps icons, also when the desktop lives in OneDrive."""
    rows = [Path(x) for x in powershell(WHERE).splitlines() if x.strip()]
    return dict(zip(("desktop", "menu", "startup"), rows, strict=True))


def runner():
    return shutil.which("uvw") or str(Path.home() / ".local/bin/uvw.exe")


def icon(home):
    f = home / "desk.ico"
    companion.picture(256).save(f, "ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (256, 256)])
    return f


def link(base, home, folder, extra=""):
    data = {
        "link": str(folder / NAME),
        "target": runner(),
        "args": f'run --no-project --python 3.12 "{base / "open_desk.py"}"{extra}',
        # Not the program folder: nothing may hold on to it during an update.
        "cwd": str(home),
        "icon": str(icon(home)),
    }
    powershell(MAKE, DESK_LINK=json.dumps(data))


def install(base, home):
    where = folders()
    for name in ("desktop", "menu"):
        link(base, home, where[name])
    (home / "app.json").write_text(json.dumps({"installed": str(base)}), "utf8")


def first_start(base, home):
    """Put the icons there once. Whoever deletes them doesn't get them back unasked."""
    if os.name != "nt" or not os.getenv("STUDIO_APP") or (home / "app.json").is_file():
        return
    try:
        install(base, home)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def attach(app, base, home, check, leave):
    def pc():
        check(not request.environ.get("desk.mobile"), "Do this on your PC.")

    @app.get("/api/app")
    def app_state():
        pc()
        try:
            where = folders()
        except (OSError, ValueError, subprocess.SubprocessError):
            return jsonify(windows=False)
        return jsonify(
            windows=True,
            icon=(where["desktop"] / NAME).is_file() or (where["menu"] / NAME).is_file(),
            autostart=(where["startup"] / NAME).is_file(),
        )

    @app.post("/api/app")
    def app_change():
        pc()
        do = request.get_json().get("do")
        check(do in ("icon", "autostart", "no-autostart", "quit"), "Unknown step.")
        if do == "quit":
            threading.Timer(0.8, leave).start()
            return jsonify(ok=True)
        try:
            if do == "icon":
                install(base, home)
            elif do == "autostart":
                link(base, home, folders()["startup"], " --background")
            else:
                (folders()["startup"] / NAME).unlink(missing_ok=True)
        except (OSError, ValueError, subprocess.SubprocessError):
            check(False, "Windows didn't allow that. Try again.")
        return app_state()