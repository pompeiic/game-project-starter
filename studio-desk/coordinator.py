"""The project's coordinator: one T3 conversation that plans the work, runs the leads and merges.

It is a project setting. Studio Desk finds it from the board (tasks owned by "Coordinator", or a
conversation named so) or you pick it once. The panel shows its latest messages and sends yours,
so the old way of working (talk to the coordinator, it runs the leads) keeps working next to the
board. Messages and files travel on stdin or over loopback, never as command arguments.
"""

import json
import re
import secrets
import subprocess
import threading

from flask import abort, jsonify, request, send_file

import board
import desk_tools as desk
import quality
from coord_t3 import NativeError, catalog, dispatch, file_info, projection, respond

# Messages shown in the panel, newest last.
SHOWN = 24
LEAD_REPORTS = "Studio Desk only sees conversations on its own PC. For every lead on another machine, report it when it starts, asks the director something, finishes or stops: POST http://127.0.0.1:45831/api/agents/report with header Origin: http://127.0.0.1:45831 and JSON with project (the project folder), link (the lead's T3 link), title, machine, state (working, waiting, finished or stopped), message (its latest message in Markdown, its final report when it finishes) and, on the first report, task (the card's id or code, or \"new\"). For a lead that does one step of a bigger card also send part (the main card's id). In PowerShell use Invoke-RestMethod -Method Post -ContentType application/json."
ARCHIVE_RULE = "Archive rule: when a lead or helper chat you started is finished (its work is merged, or the task was dropped), archive its T3 conversation with your T3 tools (organize it with action archive; for another machine pass its environmentId). Keep only your own chat and the project's standing leads (keepChats in Studio Desk's sources.json)."
DIRECTOR_RULES = (
    "Work with the director like this: Your review holds only results they can see or play, one "
    "card per outcome and at most five at a time. Make the leads' work steps of that card (field "
    "part), check the steps yourself and close them. When they approve, reject or move on in the "
    "chat, update the card right away. Hand every result over with the playtest-handoff skill: how "
    "to start it, what to look at, what isn't in yet. Before you say it's ready, start it the way "
    "they will and check that the new work is switched on. Keep Play.cmd in the project folder "
    "starting the newest version. If they ask for the same thing twice, stop, say what you "
    "misunderstood and show proof before you continue. Repeat unanswered questions with your "
    "recommendation and keep other work moving."
)
WORK_RULES = (
    "The director speaks in wishes, not in skill names: translate each wish into the project's "
    "skills with the table in AGENTS.md, write them into every assignment and have the report say "
    "what they changed. Never start a system from nothing: before a new mechanic use the "
    "game-foundation skill and fill its row in docs/foundation.md. "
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
    + DIRECTOR_RULES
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


def questions(data):
    """Expose pending user questions only. Approval and secret prompts stay in T3."""
    cards = {
        i.get("requestId"): i
        for i in data.get("turnItems", [])
        if i.get("type") == "user_input_request"
    }
    result = []
    for r in data.get("runtimeRequests", []):
        if (
            r.get("status") != "pending"
            or r.get("kind") != "user_input"
            or r.get("responseCapability", {}).get("type") not in ("live", "message")
        ):
            continue
        fields = []
        for q in cards.get(r["id"], {}).get("questions", []):
            options = [
                {
                    "label": o["label"],
                    "value": o.get("value", o["label"]),
                    "description": o.get("description", ""),
                }
                for o in q.get("options", [])
            ]
            fields.append(
                {
                    "id": q["id"],
                    "header": q.get("header", ""),
                    "question": q["question"],
                    "options": options,
                    "multi": bool(q.get("multiSelect")),
                    "minimum": q.get("minSelections", 1),
                    "custom": not options or q.get("allowCustomAnswer", True),
                    "required": q.get("required", True),
                    "initial": q.get("initialAnswer", ""),
                }
            )
        if fields:
            result.append({"id": r["id"], "questions": fields})
    return result


def valid_answers(fields, answers):
    if not isinstance(answers, dict) or set(answers) - {q["id"] for q in fields}:
        return False
    for q in fields:
        value = answers.get(q["id"])
        if value is None and not q["required"]:
            continue
        values = value if q["multi"] else [value]
        if not isinstance(values, list) or len(values) < q["minimum"]:
            return False
        choices = {o["value"] for o in q["options"]}
        for v in values:
            if not isinstance(v, str) or not v.strip() or len(v) > 20000:
                return False
            if not q["custom"] and v not in choices:
                return False
        if len(set(values)) != len(values):
            return False
    return True


def default_model(_):
    """Set by studio.py: the model the director chose for planning."""
    return None


def attach(app, home, get, settings, reviewed, check, field, lock, save):
    images = {}
    answering = threading.Lock()

    def thread_rows(p):
        try:
            return desk.threads(p["path"])
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def chosen(p):
        link = p.get("coordinator", "")
        return link, desk.thread_id(link)

    def available_agents():
        if request.environ.get("desk.mobile"):
            return []
        try:
            return catalog()
        except NativeError:
            return []

    def selection(p, data):
        model = data.get("model")
        if model is not None:
            check(not request.environ.get("desk.mobile"), "Choose the model on your PC.")
            known = [[a["id"], m[0]] for a in available_agents() for m in a["models"]]
            check(
                model in (known or desk.models(thread_rows(p) or [])),
                "Choose a current agent for this project.",
            )
        return model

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
            return jsonify(
                link="",
                online=True,
                choices=choices[:12],
                models=desk.models(rows),
                agents=available_agents(),
            )
        try:
            data = desk.show(p["path"], tid, SHOWN)
        except (OSError, ValueError, subprocess.SubprocessError):
            return jsonify(
                link=link,
                online=False,
                problem="Couldn't read the coordinator’s conversation. Check that T3 is running.",
            )
        info = data["thread"]
        agents = available_agents()
        models = [] if agents or request.environ.get("desk.mobile") else desk.models(thread_rows(p) or [])
        current = desk.models([info])
        pending, available, other = [], False, False
        goal = None
        attachments = {}
        try:
            detail = projection(tid)
            pending = questions(detail)
            other = sum(
                r.get("status") == "pending" for r in detail.get("runtimeRequests", [])
            ) > len(pending)
            model = detail["thread"].get("modelSelection") or {}
            current = (
                desk.models(
                    [
                        {
                            "providerInstanceId": model.get("instanceId"),
                            "model": model.get("model"),
                        }
                    ]
                )
                or current
            )
            active = detail["thread"].get("activeProviderThreadId")
            for provider in detail.get("providerThreads", []):
                if provider["id"] == active and provider.get("goal"):
                    g = provider["goal"]
                    goal = {"status": g["status"], "objective": g["objective"][:20000]}
            for m in detail.get("messages", []):
                if m.get("role") == "user" and m.get("attachments"):
                    attachments[m["runId"], m.get("text", "")] = [
                        f["name"] for f in m["attachments"]
                    ]
            available = True
        except (NativeError, KeyError, TypeError, AttributeError):
            pass  # Older T3 versions still provide a text chat.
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
            elif m.get("role") == "user":
                names = attachments.get((m.get("runId"), m["text"]))
                if names:
                    text = "\n".join(filter(None, [text, *names]))
                if text.strip():
                    messages.append({"role": "user", "text": text})
        images[pid] = found
        return jsonify(
            link=link,
            online=True,
            found=p.get("coordinatorFound", ""),
            title=str(info.get("title") or "Coordinator")[:160],
            state="waiting" if pending or other else desk.state(info),
            questions=pending,
            needsT3=other,
            native=available,
            models=models,
            agents=agents,
            goal=goal,
            model=current[0] if current else None,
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

    @app.get("/api/<pid>/coordinator/pending")
    def coordinator_pending(pid):
        # Async questions can remain pending even when the thread list says finished.
        link, tid = chosen(get(pid))
        try:
            requests = projection(tid, cards=False)["runtimeRequests"] if tid else []
            return jsonify(
                link=link, pending=sum(r.get("status") == "pending" for r in requests)
            )
        except (NativeError, KeyError, TypeError, AttributeError):
            return jsonify(link=link, pending=None)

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
        files = []
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
            if "model" in data:
                try:
                    data["model"] = json.loads(data["model"])
                except ValueError:
                    abort(400, description="Choose an agent again.")
            size = 0
            for f in request.files.getlist("files"):
                name = (f.filename or "").strip()
                check(
                    name not in ("", ".", "..")
                    and len(name) <= 255
                    and not re.search(r"[/\\:\x00-\x1f]", name),
                    "Check the attachment name.",
                )
                body = f.read()
                size += len(body)
                check(
                    body and len(files) < 16 and size <= 50 << 20,
                    "Attach up to 16 non-empty files totalling 50 MB.",
                )
                check(
                    file_info(name, len(body))["type"] != "image"
                    or len(body) <= 10 << 20,
                    "Each image must be 10 MB or smaller.",
                )
                files.append((name, body))
        check(isinstance(data, dict), "Check your message.")
        message = field(data, "message", 20000)
        check(message or files, "Write a message or attach a file first.")
        check(
            not files or not re.match(r"^/(goal|compact)(\s|$)", message),
            "Send this command separately from your files.",
        )
        link, tid = chosen(p)
        check(tid, "Choose your coordinator first.")
        check(
            data.get("link", link) == link, "The coordinator changed. Reopen the chat."
        )
        model = selection(p, data)
        try:
            if files or model or message.startswith("/"):
                dispatch(tid, message, model, files)
            else:
                desk.send(p["path"], tid, message)
        except (subprocess.TimeoutExpired, NativeError):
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
        if message and not message.startswith("/"):
            # A receipt: Today shows it until the coordinator has put it on the list.
            with lock:
                kept = [*p.get("outbox", []), {"text": message[:300], "at": quality.now()}]
                p["outbox"] = kept[-12:]
                save()
        return jsonify(sent=True)

    @app.post("/api/<pid>/coordinator/answer")
    def coordinator_answer(pid):
        p = get(pid)
        data = request.get_json()
        check(isinstance(data, dict), "Check your answer.")
        with answering:
            link, tid = chosen(p)
            check(
                tid and data.get("link") == link,
                "The coordinator changed. Reopen the chat.",
            )
            rid = field(data, "requestId", 2000)
            try:
                pending = questions(projection(tid))
                item = next((r for r in pending if r["id"] == rid), None)
                check(
                    item and chosen(p)[0] == link,
                    "This question is no longer pending. Refresh the chat.",
                )
                check(
                    valid_answers(item["questions"], data.get("answers")),
                    "Check each required answer.",
                )
                respond(tid, rid, data["answers"])
            except NativeError:
                abort(
                    400,
                    description="Could not confirm your answer. Check T3 before retrying.",
                )
        return jsonify(sent=True)

    @app.post("/api/<pid>/coordinator/start")
    def coordinator_start(pid):
        p = get(pid)
        data = request.get_json()
        check(isinstance(data, dict), "Check the first message.")
        message = field(data, "message", 20000)
        check(message, "Write what the coordinator should do first.")
        check(
            not re.match(r"^/(goal|compact)(\s|$)", message),
            "Start with a short introduction, then send the command in the chat.",
        )
        model = selection(p, data) or default_model(p)
        label = "Desk-Coordinator-" + secrets.token_hex(6)
        try:
            # The coordinator works in the project folder, like before Studio Desk.
            link = desk.start(p["path"], BRIEF + message, model, "", label)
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
