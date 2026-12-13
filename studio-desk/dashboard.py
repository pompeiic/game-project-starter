"""Serve the existing private studio dashboard on its own loopback origin."""

from pathlib import Path

from flask import Flask, Response, abort, request, send_file


def dashboard(root, port, external=None):
    site = Flask("playtests", static_folder=None)
    root = Path(root).resolve()
    origin = external or f"http://127.0.0.1:{port}"

    @site.after_request
    def headers(r):
        r.headers["Content-Security-Policy"] = (
            f"frame-ancestors {origin}; object-src 'none'; base-uri 'none'"
        )
        r.headers["Cache-Control"] = "no-store"
        r.headers["Referrer-Policy"] = "no-referrer"
        return r

    @site.get("/<path:name>")
    def get(name):
        if (
            request.host != f"127.0.0.1:{port + 1}"
            or request.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            abort(403)
        if name in ("embedded.css", "tokens.css"):
            return send_file(Path(__file__).parent / name)
        if name == "zoom.js":
            return send_file(Path(__file__).parent / "zoom.js")
        if name == "desk.js":
            return Response(
                (Path(__file__).parent / "bridge.js")
                .read_text("utf8")
                .replace("DESK_ORIGIN", origin),
                mimetype="text/javascript",
            )
        path = (root / name).resolve()
        if (
            not path.is_relative_to(root)
            or not path.is_file()
            or not (
                name in ("index.html", "projects.js", "core.js", "style.css")
                or (name.startswith(("mock/", "modules/")) and path.suffix == ".js")
            )
        ):
            abort(404)
        if name == "index.html":
            html = path.read_text("utf8").replace(
                '<link rel="stylesheet" href="style.css">',
                '<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="tokens.css"><link rel="stylesheet" href="embedded.css">',
            )
            return Response(
                html.replace(
                    "</body>",
                    '<script src="zoom.js"></script><script src="desk.js"></script></body>',
                ),
                mimetype="text/html",
            )
        return send_file(path)

    return site
