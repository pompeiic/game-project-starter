"""Opt one registered Desk project into owner-only Tailscale Serve access."""

import argparse
import json
import subprocess
from pathlib import Path

from studio import HOME, PORT, config, state


def ts(*args):
    return subprocess.check_output(["tailscale", *args], text=True, encoding="utf8")


def setup(project):
    pid = next(
        p["id"]
        for p in state["projects"].values()
        if Path(p["path"]).resolve() == Path(project).resolve()
    )
    status = json.loads(ts("status", "--json"))
    me = status["Self"]
    dns = me["DNSName"].rstrip(".")
    owner = status["User"][str(me["UserID"])]["LoginName"]
    if (
        not owner
        or not dns.endswith(".ts.net")
        or not status["BackendState"] == "Running"
    ):
        raise ValueError("Sign in to Tailscale on the PC first.")
    current = json.loads(ts("serve", "status", "--json")) or {}
    routes = {}
    for i in range(2 if config.get("dashboard") else 1):
        port = str(8443 + i)
        destination = f"http://127.0.0.1:{PORT + 2 + i}"
        host = dns + ":" + port
        if current.get("AllowFunnel", {}).get(host):
            raise ValueError("Public listener refused")
        if port in current.get("TCP", {}):
            if (
                current.get("Web", {})
                .get(host, {})
                .get("Handlers", {})
                .get("/", {})
                .get("Proxy")
                != destination
            ):
                raise ValueError("Port already in use " + port)
        else:
            routes[port] = destination
    for port, dest in routes.items():
        ts("serve", "--bg", "--https=" + port, dest)
    (HOME / "phone.json").write_text(
        json.dumps({"owner": owner, "dns": dns, "project": pid}), encoding="utf8"
    )
    print("Restart Desk. Private URL https://" + dns + ":8443/")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("project")
    setup(args.parse_args().project)
