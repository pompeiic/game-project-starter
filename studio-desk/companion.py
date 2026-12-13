"""Separate, owner-only mobile listeners behind Tailscale Serve."""

import io
import re
import threading

from flask import abort, send_file
from PIL import Image, ImageDraw
from waitress import create_server
from werkzeug.wrappers import Request, Response

from dashboard import dashboard


def gateway(application, config, port, channel=False):
    expected = config["dns"] + (":8444" if channel else ":8443")
    local = "127.0.0.1:" + str(port + int(channel))

    def dispatch(environ, start_response):
        r = Request(environ)
        if (
            r.remote_addr != "127.0.0.1"
            or r.host.lower() != expected
            or not config.get("owner")
            or r.headers.get("Tailscale-User-Login") != config["owner"]
            or r.method not in ("GET", "HEAD", "POST")
            or r.headers.get("Sec-Fetch-Site") == "cross-site"
            or (
                r.method == "POST"
                and (channel or r.headers.get("Origin") != "https://" + expected)
            )
        ):
            return Response(
                "Private Studio Desk. Use your authorized Tailscale account.",
                status=403,
            )(environ, start_response)
        environ["desk.mobile"] = config
        environ["HTTP_HOST"] = local
        if r.method == "POST":
            environ["HTTP_ORIGIN"] = "http://" + local
        return application(environ, start_response)

    return dispatch


def allowed(req, config):
    args = req.view_args or {}
    if "pid" in args and args["pid"] != config["project"]:
        return False
    if req.method in ("GET", "HEAD"):
        return req.endpoint in {
            "root",
            "asset",
            "icon_file",
            "projects",
            "project",
            "agents",
            "picture",
            "document",
            "find",
            "changes",
            "inbox",
            "report_picture",
            "overview",
            "scenes",
            "diff",
            "read_review",
            "capture",
            "team",
            "machines",
        }
    if req.method != "POST" or not req.is_json:
        return False
    d = req.get_json()
    if not isinstance(d, dict):
        return False
    action = d.get("action")
    if req.endpoint == "update":
        return action in ("save", "defer", "changes", "accept")
    if req.endpoint == "action":
        return action in (
            "report",
            "package",
            "issue",
            "approve",
            "changes",
            "reviewed",
            "tested",
        )
    if req.endpoint == "edit":
        return action != "delete"
    return req.endpoint in ("triage", "brief")


def attach(app):
    @app.get("/desk-icon/<int:size>.png")
    def icon_file(size):
        if size not in (180, 192, 512):
            abort(404)
        im = Image.new("RGB", (512, 512), "#121b22")
        draw = ImageDraw.Draw(im)
        for points, colour in [
            ([(256, 78), (428, 168), (256, 257), (84, 168)], "#b2f3cc"),
            ([(84, 193), (244, 278), (244, 440), (84, 350)], "#81c7a6"),
            ([(428, 193), (268, 278), (268, 440), (428, 350)], "#458678"),
        ]:
            draw.polygon(points, colour)
        buf = io.BytesIO()
        im.resize((size, size), Image.Resampling.LANCZOS).save(buf, "PNG")
        return send_file(io.BytesIO(buf.getvalue()), mimetype="image/png")


def start(app, config, root, port):
    if (
        not re.fullmatch(r"[a-z0-9.-]+\.ts\.net", config["dns"])
        or not config["owner"]
        or not config["project"]
    ):
        raise ValueError("Check phone configuration.")
    services = [gateway(app, config, port)]
    if root:
        services.append(
            gateway(
                dashboard(root, port, "https://" + config["dns"] + ":8443"),
                config,
                port,
                True,
            )
        )
    for i, service in enumerate(services):
        server = create_server(service, host="127.0.0.1", port=port + 2 + i, threads=5)
        threading.Thread(target=server.run, daemon=True).start()
