"""The project's coordinator: one T3 conversation that plans the work, runs the leads and merges.

It is a project setting. Studio Desk finds it from the board (tasks owned by "Coordinator", or a
conversation named so) or you pick it once. The panel shows its latest messages and sends yours,
so the old way of working (talk to the coordinator, it runs the leads) keeps working next to the
board. Approved work goes to the coordinator to merge. Messages travel on stdin only.
"""

import re
import secrets
import subprocess

from flask import abort, jsonify, request, send_file

import board
import desk_tools as desk

# Messages shown in the panel, newest last.
SHOWN = 24
LEAD_REPORTS = "Studio Desk only sees conversations on its own PC. For every lead on another machine, report it when it starts, asks the director something, finishes or stops: POST http://127.0.0.1:45831/api/agents/report with header Origin: http://127.0.0.1:45831 and JSON with project (the project folder), link (the lead's T3 link), title, machine, state (working, waiting, finished or stopped), message (its latest message in Markdown, its final report when it finishes) and, on the first report, task (the card's id or code, or \"new\"). In PowerShell use Invoke-RestMethod -Method Post -ContentType application/json."
ARCHIVE_RULE = "Archive rule: when a lead or helper chat you started is finished (its work is merged, or the task was dropped), archive its T3 conversation with your T3 tools (organize it with action archive; for another machine pass its environmentId). Keep only your own chat and the project's standing leads (keepChats in Studio Desk's sources.json)."
WORK_RULES = (
    "Briefs that finish: give every card 2-4 Done when lines (the card's Done when field) and "
    "require each lead's report to prove each line. Leads add a failing check before a fix, "
    "never weaken a test to pass, and stop after two identical failures with Expected / Saw / "
    "Already tried. New player-facing features get an on/off switch. Before heavy work on this "
    "PC (builds, cooks, long tests) check GET http://127.0.0.1:45831/api/load and wait or use "
    "another machine while busy is true. Releases go only through you, with a QA review by an "
    "agent on a different model first; the director decides when it ships. New gameplay starts "
    "as a rough playable version (placeholder shapes are fine) and the report brings the "
    "decisions that need the director, each with the lead's pick. Look, sound and feel work "
    "comes as 2-4 versions behind one debug switch so the director picks in the running game. "
    "Every test or playtest report names the exact build it tested (branch and commit)."
)
BRIEF = (
    "You are this project's coordinator. The creative director talks to you through Studio "
    "Desk and has no programming background. Read CLAUDE.md or AGENTS.md first and follow "
    "the project's rules for planning, delegating and merging. Plan work as tasks on the "
    "board, keep answers short and plain, and say what you need from them.\n\n"
    + LEAD_REPORTS
    + "\n\n"
    + ARCHIVE_RULE
    + "\n\n"
    + WORK_RULES
    + "\n\n"
    "First message from the creative director:\n"
)


# Exactly the title Studio Desk gives a coordinator it starts; task agents get other Desk- names.
STARTED = re.compile(r"Desk-Coordinator-[0-9a-f]{12}")
NAMED = re.compile(r"\bcoordinator\b", re.IGNORECASE)


def candidate(row):
    """A conversation that can coordinate: active, not a helper thread, not a task's own agent."""
    title = str(row.get("title", ""))
    return (
        str(row.get("link", "")).startswith(desk.LINK)
        and not row.get("parentThreadId")
        and not row.get("settled")
        and (not title.startswith("Desk-") or bool(STARTED.fullmatch(title)))
    )


def guess(p, rows):
    """The coordinator the board points at: the one conversation linked to tasks owned by the
    coordinator, else the one conversation named coordinator that no other task uses. Else ''."""
    ok = {r["link"]: r for r in rows if candidate(r)}
    owners = {}
    for t in p["tasks"]:
        if t.get("link") in ok:
            owners.setdefault(t["link"], set()).add(
                str(t.get("owner", "")).strip().lower()
            )
    owned = [x for x, who in owners.items() if "coordinator" in who]
    if len(owned) == 1:
        return owned[0]
    named = [
        x
        for x, r in ok.items()
        if NAMED.search(str(r.get("title", "")))
        and owners.get(x, {"coordinator"}) <= {"coordinator"}
    ]
    return named[0] if len(named) == 1 else ""


def ensure(p, rows):
    """Record the coordinator the board points at when none is set. Call with the lock held.

    A coordinator found from the board that is gone from T3 is looked for again. Returns True
    when the project changed.
    """
    changed = False
    links = {r.get("link"): r for r in rows}
    if p.get("coordinatorFound") == "board" and not candidate(
        links.get(p.get("coordinator"), {})
    ):
        p.pop("coordinator", None)
        p.pop("coordinatorFound", None)
        changed = True
    # After you switched away from a coordinator, Studio Desk waits for your pick.
    if p.get("coordinator") or p.get("coordinatorFound") == "cleared":
        return changed
    found = guess(p, rows)
    if found:
        p["coordinator"] = found
        p["coordinatorFound"] = "board"
    return bool(found) or changed


def picture_link(pid, offset):
    """Image links for one message; pictures of all messages share one numbered list."""
    return lambda n: "/api/" + pid + "/coordinator/image/" + str(offset + n)


def attach(app, home, get, settings, reviewed, check, field, lock, save):
    images = {}

    def thread_rows(p):
        try:
            return desk.threads(p["path"])
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def chosen(p):
        link = p.get("coordinator", "")
        return link, desk.thread_id(link)

    @app.get("/api/<pid>/coordinator")
    def coordinator(pid):
        p = get(pid)
        link, tid = chosen(p)
        if not tid:
            rows = thread_rows(p)
            if rows is None:
                return jsonify(link="", online=False, choices=[])
            with lock:
                if ensure(p, rows):
                    save()
            link, tid = chosen(p)
        if not tid:
            # A conversation may coordinate even when it also works on a task.
            choices = [
                {
                    "link": r["link"],
                    "title": str(r.get("title") or "Untitled")[:160],
                    "state": desk.state(r),
                    "updatedAt": r.get("updatedAt", ""),
                }
                for r in rows
                if candidate(r)
            ]
            choices.sort(key=lambda x: str(x["updatedAt"]), reverse=True)
            return jsonify(link="", online=True, choices=choices[:12])
        try:
            data = desk.show(p["path"], tid, SHOWN)
        except (OSError, ValueError, subprocess.SubprocessError):
            return jsonify(
                link=link,
                online=False,
                problem="Couldn't read the coordinator’s conversation. Check that T3 is running.",
            )
        info = data["thread"]
        roots = board.report_roots(p, reviewed, home, "")
        found, messages = [], []
        for m in data.get("messages") or []:
            if not isinstance(m, dict) or not isinstance(m.get("text"), str):
                continue
            text = m["text"][:20000]
            if m.get("role") == "assistant":
                html, pictures = board.render(
                    text, roots, p["path"], picture_link(pid, len(found))
                )
                found.extend(pictures)
                messages.append({"role": "assistant", "html": html})
            elif m.get("role") == "user" and text.strip():
                messages.append({"role": "user", "text": text})
        images[pid] = found
        return jsonify(
            link=link,
            online=True,
            found=p.get("coordinatorFound", ""),
            title=str(info.get("title") or "Coordinator")[:160],
            state=desk.state(info),
            activity=board.plain(
                next(
                    (
                        m["text"]
                        for m in reversed(data.get("messages") or [])
                        if isinstance(m, dict)
                        and m.get("role") == "assistant"
                        and isinstance(m.get("text"), str)
                    ),
                    "",
                )
            ),
            updatedAt=info.get("updatedAt", ""),
            messages=messages,
        )

    @app.get("/api/<pid>/coordinator/image/<int:n>")
    def coordinator_image(pid, n):
        get(pid)
        files = images.get(pid, [])
        if n >= len(files) or not files[n].is_file():
            abort(404)
        return send_file(files[n])

    @app.post("/api/<pid>/coordinator")
    def choose_coordinator(pid):
        p = get(pid)
        link = field(request.get_json(), "link", 1500)
        rows = thread_rows(p) if link else []
        check(rows is not None, "Open this project in T3 first.")
        check(
            not link or any(r.get("link") == link for r in rows),
            "Choose a conversation from this project.",
        )
        with lock:
            # A project setting, not a board change: the board version stays.
            p.pop("coordinatorFound", None)
            if link:
                p["coordinator"] = link
            else:
                p.pop("coordinator", None)
                # Don't pick the same one again by itself right after you switched away.
                p["coordinatorFound"] = "cleared"
            save()
            return jsonify(coordinator=p.get("coordinator", ""))

    @app.post("/api/<pid>/coordinator/send")
    def coordinator_send(pid):
        p = get(pid)
        check(
            not request.environ.get("desk.mobile"),
            "Send it from your PC.",
        )
        message = field(request.get_json(), "message", 20000)
        check(message, "Write a message first.")
        link, tid = chosen(p)
        check(tid, "Choose your coordinator first.")
        try:
            desk.send(p["path"], tid, message)
        except subprocess.TimeoutExpired:
            abort(
                400,
                description="Couldn't confirm that the coordinator got it. "
                "Check its conversation in T3 before sending again.",
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            abort(
                400,
                description="Couldn't reach the coordinator. Check that T3 is running.",
            )
        return jsonify(sent=True)

    @app.post("/api/<pid>/coordinator/start")
    def coordinator_start(pid):
        p = get(pid)
        check(not request.environ.get("desk.mobile"), "Start it from your PC.")
        message = field(request.get_json(), "message", 20000)
        check(message, "Write what the coordinator should do first.")
        label = "Desk-Coordinator-" + secrets.token_hex(6)
        try:
            # The coordinator works in the project folder, like before Studio Desk.
            link = desk.start(p["path"], BRIEF + message, None, "", label)
        except (OSError, ValueError, subprocess.SubprocessError):
            abort(
                400,
                description="Couldn't start the coordinator. Look in T3 before trying again.",
            )
        with lock:
            p["coordinator"] = link
            p.pop("coordinatorFound", None)
            save()
            return jsonify(coordinator=link)
