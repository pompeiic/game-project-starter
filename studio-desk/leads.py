"""Leads on other machines, as the coordinator reports them.

T3's command line only lists the conversations on this PC. When the coordinator runs a lead on
another machine, it reports it here (start, progress, question, finish). Studio Desk then shows
the lead like a local agent: on the board, the Agents page and the review page.

POST /api/agents/report with JSON (header Origin: http://127.0.0.1:<port>):
  project  the project folder, as on the board
  link     the lead's T3 link (https://app.t3.codes/threads/...)
  title    a short name for the lead
  machine  where it runs, for example "GOT_Laptop"
  state    working, waiting (asks the director something), finished or stopped
  message  optional: its latest message in Markdown (its final report when finished)
  task     optional: a task id or code to link, or "new" for a new task named after the lead
  part     optional, with task "new": the id or code of the main card this lead is a step of.
           Steps never ask the director for a yes or no; the main card does.
"""

import time
from datetime import UTC, datetime
from pathlib import Path

from flask import jsonify, request

import board
import desk_tools as desk
import quality

STATES = {
    "working": "running",
    "waiting": "running",
    "finished": "completed",
    "stopped": "failed",
}
# A lead still reported as working after this long without news shows as status unknown.
STALE = 3 * 3600


def _age(iso):
    try:
        return time.time() - datetime.fromisoformat(iso).timestamp()
    except (TypeError, ValueError):
        return STALE + 1


def rows(p, local):
    """Rows like `t3 thread list` gives, for leads reported from other machines."""
    have = {r.get("link") for r in local}
    out = []
    for link, x in (p.get("leads") or {}).items():
        if link in have or x.get("archived"):
            continue
        status = STATES.get(x.get("state"), "unknown")
        if status == "running" and _age(x.get("updatedAt")) > STALE:
            status = "stale"
        out.append(
            {
                "link": link,
                "title": x.get("title", "Lead"),
                "status": status,
                "updatedAt": x.get("updatedAt", ""),
                "activity": x.get("activity", ""),
                "remoteMachine": x.get("machine", "another computer"),
                "pendingRequestCount": 1 if x.get("state") == "waiting" else 0,
                "settled": False,
            }
        )
    return out


def attach(app, projects, task, check, field, lock, save):
    @app.post("/api/agents/report")
    def report_lead():
        d = request.get_json()
        check(isinstance(d, dict), "Send JSON.")
        folder = field(d, "project", 1000)
        link = field(d, "link", 1500)
        state = field(d, "state", 20)
        check(
            link.startswith(desk.LINK) and desk.thread_id(link),
            "Send the lead's T3 link.",
        )
        check(state in STATES, "State must be working, waiting, finished or stopped.")
        message = d.get("message", "")
        check(isinstance(message, str) and len(message) <= 20000, "Message too long.")
        with lock:
            p = next(
                (
                    x
                    for x in projects().values()
                    if folder and Path(x["path"]).resolve() == Path(folder).resolve()
                ),
                None,
            )
            check(p, "No Studio Desk project for that folder.")
            lead = p.setdefault("leads", {}).setdefault(link, {})
            lead.update(
                title=field(d, "title", 160) or lead.get("title") or "Lead",
                machine=field(d, "machine", 60)
                or lead.get("machine")
                or "another computer",
                state=state,
                updatedAt=datetime.now(UTC).isoformat(timespec="seconds"),
            )
            if message:
                lead.update(message=message, activity=board.plain(message))
            linked = ""
            want = field(d, "task", 100)
            owner = next((t for t in p["tasks"] if t.get("link") == link), None)
            if owner:
                linked = owner["id"]
            elif want == "new":
                t = task(
                    lead["title"], "In progress", "", board.plain(message, 1200), "Lead"
                )
                part = field(d, "part", 100)
                if part:
                    mains = [
                        x
                        for x in p["tasks"]
                        if not x.get("part")
                        and x["lane"] != "Done"
                        and (
                            part in (x["id"], x.get("code"))
                            or part.upper() == board.code(x["title"])
                        )
                    ]
                    check(len(mains) == 1, "No single open main card with that id or code.")
                    t["part"] = mains[0]["id"]
                t["link"] = link
                t.setdefault("events", []).append(
                    {
                        "kind": "linked",
                        "date": quality.now(),
                        "link": link,
                        "machine": lead["machine"],
                    }
                )
                p["tasks"].append(t)
                linked = t["id"]
                p["rev"] += 1
            elif want:
                found = [
                    x
                    for x in p["tasks"]
                    if not x.get("link")
                    and not x.get("launch")
                    and not x.get("queued")
                    and x["lane"] != "Done"
                    and (
                        want in (x["id"], x.get("code"))
                        or want.upper() == board.code(x["title"])
                    )
                ]
                t = found[0] if len(found) == 1 else None
                check(
                    t,
                    "No single open, unlinked task with that id or code. Send its id.",
                )
                t["link"] = link
                t.pop("merge", None)
                t.setdefault("events", []).append(
                    {
                        "kind": "linked",
                        "date": quality.now(),
                        "link": link,
                        "machine": lead["machine"],
                    }
                )
                linked = t["id"]
                p["rev"] += 1
            save()
            return jsonify(ok=True, task=linked)
