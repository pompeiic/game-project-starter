"""One-time, exact-content approval for GitHub review exports."""

import hashlib
import secrets
import time

from flask import abort, jsonify, request

import reviews
import team_portal as portal


def attach(app, home, get, settings, check, field, lock):
    pending = {}

    @app.get("/api/<pid>/team")
    def team(pid):
        try:
            dest = portal.mapping(get(pid)["path"])
            return jsonify(repo=dest["repo"] if dest else "")
        except (ValueError, KeyError, OSError):
            abort(400, description="Check the local team connection.")

    @app.post("/api/<pid>/team/<tid>")
    def share(pid, tid):
        d = request.get_json()
        with lock:
            p = get(pid)
            task = next((x for x in p["tasks"] if x["id"] == tid), None)
            # The review key pins the exact candidate; other cards moving doesn't matter.
            check(task, "Refresh before sharing this review.")
            try:
                dest = portal.mapping(p["path"])
            except (ValueError, KeyError, OSError):
                abort(400, description="Check your local team connection.")
            check(
                dest and dest["repo"] == d.get("repo"),
                "Destination changed. Reload the review.",
            )
            action = field(d, "action")
            if action == "preview":
                data = reviews.packet(p, task, settings(p))
                check(data["key"] == d.get("key"), "Candidate changed. Refresh first.")
                saved = task.get("playReview", {})
                shots = data["captures"] + (
                    saved.get("shots", []) if saved.get("key") == data["key"] else []
                )
                allowed = {x["id"] for x in shots}
                ids = d.get("images", [])
                check(
                    isinstance(ids, list)
                    and len(ids) <= 4
                    and all(isinstance(x, str) and x in allowed for x in ids),
                    "Select up to four review captures.",
                )
                try:
                    raw = [
                        (home / "review-images" / pid / (k + ".jpg")).read_bytes()
                        for k in ids
                    ]
                    check(
                        all(
                            hashlib.sha256(blob).hexdigest() == key
                            for key, blob in zip(ids, raw, strict=True)
                        ),
                        "Changed capture. Refresh first.",
                    )
                    files = portal.prepare(
                        field(d, "title", 120),
                        field(d, "status"),
                        field(d, "summary", 3000),
                        raw,
                    )
                except ValueError as exc:
                    abort(400, description=str(exc))
                except OSError:
                    abort(400, description="Capture unavailable.")
                now = time.monotonic()
                for k, entry in list(pending.items()):
                    if entry[0] < now:
                        pending.pop(k)
                if len(pending) >= 8:
                    pending.pop(next(iter(pending)))
                token = secrets.token_urlsafe(32)
                pending[token] = (now + 300, pid, tid, data["key"], dest, files)
                return jsonify(
                    token=token, markdown=files["README.md"].decode(), repo=dest["repo"]
                )
            check(
                action == "publish" and d.get("confirm") == dest["repo"],
                "Confirm the exact repository name.",
            )
            entry = pending.pop(field(d, "token"), None)
            check(
                entry
                and entry[0] >= time.monotonic()
                and entry[1:5]
                == (pid, tid, reviews.packet(p, task, settings(p))["key"], dest),
                "Preview expired or changed. Preview again.",
            )
            files = entry[5]
        try:
            link = portal.publish(dest, files)
        except (ValueError, KeyError, OSError):
            abort(
                400,
                description="Publication unconfirmed. Check repository visibility, permissions and latest commits before retrying.",
            )
        return jsonify(link=link)
