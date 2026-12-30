"""Studio Desk on the owner's phone: private access through Tailscale, and QR codes to get there."""

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
GET_TAILSCALE = "https://tailscale.com/download"
CONSENT = re.compile(r"https://login\.tailscale\.com/[A-Za-z0-9/_?=&.-]+")


class NeedsConsent(Exception):
    """Tailscale wants the owner to allow private web addresses once, on its own page."""


def cli():
    known = os.path.expandvars(r"%ProgramFiles%\Tailscale\tailscale.exe")
    return shutil.which("tailscale") or (known if Path(known).is_file() else "")


def ts(*args):
    try:
        r = subprocess.run([cli(), *args], capture_output=True, timeout=20, creationflags=FLAGS, check=True)
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
        text = b"".join(x for x in (e.stdout, e.stderr) if x).decode("utf8", "replace")
        if found := CONSENT.search(text):
            raise NeedsConsent(found.group()) from None
        raise
    return r.stdout.decode("utf8", "replace")


def who():
    """{installed, running, owner, dns} of this PC."""
    out = {"installed": bool(cli()), "running": False, "owner": "", "dns": ""}
    if not out["installed"]:
        return out
    try:
        status = json.loads(ts("status", "--json"))
        me = status["Self"]
        out.update(
            running=status["BackendState"] == "Running",
            dns=me["DNSName"].rstrip("."),
            owner=status["User"][str(me["UserID"])]["LoginName"],
        )
    except (OSError, ValueError, KeyError, TypeError, NeedsConsent, subprocess.SubprocessError):
        pass
    return out


def connect(home, port, pids):
    """Open the private address and remember which projects the phone may see."""
    me = who()
    if not me["running"] or not me["owner"] or not me["dns"].endswith(".ts.net"):
        raise ValueError("Sign in to Tailscale on the PC first.")
    current = json.loads(ts("serve", "status", "--json")) or {}
    destination, host = f"http://127.0.0.1:{port + 2}", me["dns"] + ":8443"
    if current.get("AllowFunnel", {}).get(host):
        raise ValueError("Port 8443 is open to the internet. Turn off Tailscale Funnel for it first.")
    if "8443" in current.get("TCP", {}):
        there = current.get("Web", {}).get(host, {}).get("Handlers", {}).get("/", {}).get("Proxy")
        if there != destination:
            raise ValueError("Another program already uses the Tailscale port 8443.")
    else:
        ts("serve", "--bg", "--https=8443", destination)
    config = {"owner": me["owner"], "dns": me["dns"], "project": pids[0], "projects": pids}
    tmp = home / "phone.tmp"
    tmp.write_text(json.dumps(config), encoding="utf8")
    tmp.replace(home / "phone.json")
    return config


def qr(text):
    import segno

    # Dark on white with a quiet edge, or cameras on a dark page don't find it.
    return segno.make(text, error="m", micro=False).svg_inline(border=4, dark="#000", light="#fff", omitsize=True)


def attach(app, home, port, state, phone, check, begin):
    from flask import jsonify, request

    import companion

    def pc():
        check(not request.environ.get("desk.mobile"), "Do this on your PC.")

    def view():
        on = companion.projects(phone)
        url = f"https://{phone['dns']}:8443/" if phone.get("dns") else ""
        return {
            "tailscale": {k: v for k, v in who().items() if k != "dns"},
            "ready": bool(url),
            "url": url,
            "qr": qr(url) if url else "",
            "getApp": GET_TAILSCALE,
            "getQr": qr(GET_TAILSCALE),
            "projects": [{"id": p["id"], "name": p["name"], "on": p["id"] in on} for p in state["projects"].values()],
        }

    @app.get("/api/phone")
    def phone_state():
        pc()
        return jsonify(view())

    @app.post("/api/phone")
    def phone_change():
        pc()
        d = request.get_json()
        if d.get("do") == "tailscale":
            gui = os.path.expandvars(r"%ProgramFiles%\Tailscale\tailscale-ipn.exe")
            if Path(gui).is_file():
                subprocess.Popen([gui], close_fds=True)
            else:
                winget = shutil.which("winget")
                check(winget, "Windows Package Manager is missing. Get Tailscale from tailscale.com/download.")
                subprocess.Popen(
                    [winget, "install", "--exact", "--source", "winget", "--id", "Tailscale.Tailscale"],
                    creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0), close_fds=True,
                )
            return jsonify(view())
        pids = d.get("projects")
        check(d.get("do") == "setup" and isinstance(pids, list) and pids, "Choose at least one project.")
        check(all(isinstance(x, str) and x in state["projects"] for x in pids), "Unknown project.")
        try:
            config = connect(home, port, list(dict.fromkeys(pids)))
        except NeedsConsent as e:
            return jsonify(**view(), consent=str(e))
        except ValueError as e:
            check(False, str(e))
        except (OSError, KeyError, TypeError, subprocess.SubprocessError):
            check(False, "Tailscale didn't answer. Check that it is running and signed in.")
        # The running listener reads this same object, so nothing has to restart.
        phone.clear()
        phone.update(config)
        begin()
        return jsonify(view())


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("project", nargs="+", help="One or more project folders")
    from studio import HOME, PORT, state

    ids = [
        next(p["id"] for p in state["projects"].values() if Path(p["path"]).resolve() == Path(folder).resolve())
        for folder in args.parse_args().project
    ]
    done = connect(HOME, PORT, ids)
    print("Restart Desk. Private URL https://" + done["dns"] + ":8443/")