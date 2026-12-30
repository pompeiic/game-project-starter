"""Automatic mode: the coordinator keeps working through a milestone until it needs the director.

Studio Desk looks every half minute. When the coordinator has finished its turn, nobody else is
working and nothing waits for an answer, it sends the next instruction. It stops by itself when

- the milestone is done: starting the next one is the director's decision
- the coordinator stopped with an error or was interrupted, for example at a usage limit
- two rounds in a row changed nothing
- the chosen time is over or the round limit is reached

An open question pauses it. It goes on after the answer. Every stop and pause sends a notification.
It gives no new rights: buying, publishing, releases and design approvals still need the director.
"""

import subprocess
import threading
import time
from datetime import UTC, datetime, timedelta

from flask import jsonify, request

import board
import desk_tools as desk
import leads
import load
import notify
import quality
import showcase

EVERY = 30
HOURS = (1, 2, 4, 8, 12)
ROUNDS = 30
# Rounds without any visible change before it stops.
STILL = 2
# T3 needs a moment between a sent message and the run it starts.
SETTLE = 90
START = 900
# A lead that reports nothing for this long doesn't hold the next round up.
LEAD_WAIT = 3 * 3600


def cards(p, ms):
    return [t for t in p["tasks"] if t.get("ms") == ms and not t.get("part")]


def next_milestone(p):
    """The first milestone with open cards, or an empty string."""
    return next((m for m in p["milestones"] if any(t["lane"] != "Done" for t in cards(p, m))), "")


def mark(p):
    """Changes whenever something the director could notice happened: code, cards or a new question."""
    try:
        sha = desk.git(p["path"], "rev-parse", "HEAD").strip()
        dirty = desk.git(p["path"], "status", "--porcelain", "--untracked-files=no")
    except (OSError, subprocess.SubprocessError):
        sha = dirty = ""
    lanes = [(t["id"], t["lane"], len(t.get("events") or [])) for t in p["tasks"]]
    return quality.digest(repr((sha, dirty, lanes)).encode())


def instruction(p, a):
    left = [t for t in cards(p, a["milestone"]) if t["lane"] != "Done"]
    lines = [
        f"Automatic mode, round {a['rounds'] + 1}. The creative director switched it on in Studio Desk and is away.",
        "",
        f"Keep working on the milestone \"{a['milestone']}\" until it is done or you need the director.",
        "",
        *(
            []
            if any(t.get("stage") for t in cards(p, a["milestone"])) or len(left) > 3
            else [
                "This milestone isn't divided yet. Do that first and nothing else in this round: 3 to 6 stages, the biggest "
                "risk first, each ending with something the director can see or play. Send them with the plan command of the "
                "director-review skill, then ask once with a blocking question whether that is the right way, and end your turn.",
                "",
            ]
        ),
        "Open cards, in order:",
        *(f"- {t['title']} ({'waits for the director' if t['lane'] == 'Review' else t['lane'].lower()}) [{t['id']}]" for t in left[:15]),
        *([f"- and {len(left) - 15} more on the board"] if len(left) > 15 else []),
        "",
        "How to work:",
        "1. Bring the board up to date first. Close cards the director settled in a chat and steps that are finished.",
        "2. Take the first card that doesn't wait for anything, stage by stage. Finish it: built, checked in the running game, pushed.",
        "3. Show pictures or a short video of running work in Studio Desk while you go (director-review skill, kind progress).",
        "4. A finished stage isn't a question. Check it yourself, close its card, show it as progress and go on with the next one. "
        "Send a result for the director's yes only when the milestone can be played or when a taste decision would change what follows.",
        "5. When you need a decision, send it as kind question with choices, pictures and your recommendation. Set blocking "
        "to true only when nothing else in this milestone can go on without it.",
        "6. When every card is done, send the evidence for the milestone's gate as a blocking question: continue, change or stop. "
        "Don't start the next milestone.",
        "",
        "This gives you no new rights. Spending money, publishing, releases, deleting work and changing approved designs still "
        "need a yes, unless docs/decisions.md has a standing approval. If nothing sensible is left to do, say so in one sentence and end your turn.",
    ]
    return "\n".join(lines)


def view(p):
    a = p.get("auto") or {}
    return {
        "on": bool(a.get("on")),
        "milestone": a.get("milestone", ""),
        "until": a.get("until", ""),
        "rounds": a.get("rounds", 0),
        "state": a.get("state", ""),
        "why": a.get("why", ""),
        "next": next_milestone(p),
    }


def look(p, a, rows, blocking, busy, now=None):
    """What to do now: (action, reason). Action is send, wait, pause or stop. No side effects."""
    now = now or datetime.now(UTC)
    if now >= datetime.fromisoformat(a["until"]):
        return "stop", "The time you gave it is over."
    todo = cards(p, a["milestone"])
    if not todo or all(t["lane"] == "Done" for t in todo):
        return "stop", f"{a['milestone']} is done. You decide what comes next."
    boss = next((r for r in rows if r.get("link") == p.get("coordinator")), None)
    if not boss or boss.get("settled"):
        return "stop", "Your coordinator's conversation isn't in T3 anymore."
    state = desk.state(boss)
    if state == "waiting":
        return "pause", "Your coordinator asked you something in its chat."
    if state in ("working", "unknown"):
        return "wait", "Your coordinator is working."
    sent = a.get("sent") or {}
    since = board._age(sent["date"]) if sent.get("date") else START + 1
    if sent and (boss.get("latestRunId") or None) == sent.get("run"):
        # The message hasn't become a run yet.
        if since < START:
            return "wait", "Your coordinator is about to start."
        return "stop", "Your coordinator didn't start on the last message. Check its chat in T3."
    if state == "stopped":
        return "stop", "Your coordinator stopped early. That can be a usage limit, an error or your own stop."
    if blocking:
        return "pause", blocking[0]["question"] or blocking[0]["title"]
    others = [
        r
        for r in rows
        if r is not boss
        and not r.get("settled")
        and desk.state(r) == "working"
        and board._age(r.get("updatedAt")) < LEAD_WAIT
    ]
    if others:
        return "wait", f"{len(others)} agent{'s are' if len(others) > 1 else ' is'} still working."
    if board._age(boss.get("updatedAt")) < SETTLE:
        return "wait", "Your coordinator just finished a round."
    if a["rounds"] >= ROUNDS:
        return "stop", f"It reached the limit of {ROUNDS} rounds."
    if a.get("still", 0) >= STILL:
        return "stop", "Two rounds in a row changed nothing. It may be stuck, so have a look."
    if busy:
        return "wait", "This PC is busy. It goes on when it calms down."
    return "send", ""


def attach(app, home, projects, get, check, field, lock, save, config, origin):
    def tell(p, title, why):
        notify.send(p["name"] + ": " + title, why, f"{origin}/?project={p['id']}")

    def finish(p, why):
        """Call with the lock held."""
        p["auto"].update(on=False, state="stopped", why=why)
        save()

    def tick(p):
        """One look at one project. T3 is asked outside the lock."""
        with lock:
            a = dict(p.get("auto") or {})
        if not a.get("on"):
            return ""
        try:
            local = desk.threads(p["path"])
        except (OSError, ValueError, subprocess.SubprocessError):
            action, why = "wait", "T3 can't be reached right now."
            rows = []
            if datetime.now(UTC) >= datetime.fromisoformat(a["until"]):
                action, why = "stop", "The time you gave it is over."
        else:
            rows = local + leads.rows(p, local)
            board.enrich(p["path"], rows, list(p["tasks"]))
            # Only what holds up the work stops it. Other results wait in the queue meanwhile.
            blocking = showcase.waiting(home, p["id"], True)
            action, why = look(p, a, rows, blocking, load.busy(config()))
            if action == "send":
                fresh = mark(p)
                still = a.get("still", 0) + 1 if a.get("mark") == fresh else 0
                a.update(mark=fresh, still=still)
                action, why = look(p, a, rows, blocking, False)
        with lock:
            now = p.get("auto") or {}
            # Switched off or restarted while T3 was asked.
            if not now.get("on") or now.get("started") != a["started"]:
                return ""
            shown = "paused" if action == "pause" else "running"
            changed = (now.get("state"), now.get("why")) != (shown, why)
            if action == "stop":
                finish(p, why)
            elif action != "send":
                now.update(state=shown, why=why)
                if changed:
                    save()
            else:
                boss = next(r for r in rows if r.get("link") == p["coordinator"])
                now.update(
                    a,
                    state="running",
                    why="Round " + str(a["rounds"] + 1) + " started.",
                    rounds=a["rounds"] + 1,
                    sent={"run": boss.get("latestRunId") or None, "date": quality.now()},
                )
                save()
        if action == "stop":
            tell(p, "automatic mode stopped", why)
        elif action == "pause" and changed:
            tell(p, "automatic mode waits for you", why)
        elif action == "send":
            try:
                desk.send(p["path"], desk.thread_id(p["coordinator"]), instruction(p, a))
            except subprocess.TimeoutExpired:
                # It may have arrived. The next looks notice whether a run started.
                pass
            except (OSError, ValueError, subprocess.SubprocessError):
                why = "The message didn't reach your coordinator. Check that T3 is running."
                with lock:
                    finish(p, why)
                tell(p, "automatic mode stopped", why)
                return "stop"
        return action

    def loop():
        while True:
            time.sleep(EVERY)
            for p in list(projects().values()):
                try:
                    tick(p)
                except Exception as e:  # noqa: BLE001 - one bad project must not end the loop
                    print("Automatic mode:", type(e).__name__, e, flush=True)

    @app.post("/api/<pid>/auto")
    def auto(pid):
        d = request.get_json()
        p = get(pid)
        check(isinstance(d.get("on"), bool), "Switch it on or off.")
        if not d["on"]:
            # Stopping works from the phone too. The coordinator finishes the turn it is in.
            with lock:
                if (p.get("auto") or {}).get("on"):
                    finish(p, "You switched it off.")
                return jsonify(auto=view(p))
        check(not request.environ.get("desk.mobile"), "Start it on your PC.")
        ms, hours = field(d, "milestone", 200), d.get("hours")
        check(hours in HOURS and not isinstance(hours, bool), "Choose how long it may run.")
        with lock:
            check(desk.thread_id(p.get("coordinator", "")), "Start your coordinator first.")
            check(ms in p["milestones"], "Choose a milestone.")
            check(any(t["lane"] != "Done" for t in cards(p, ms)), "That milestone has no open cards.")
            now = datetime.now(UTC)
            p["auto"] = {
                "on": True,
                "milestone": ms,
                "started": now.isoformat(timespec="microseconds"),
                "until": (now + timedelta(hours=hours)).isoformat(timespec="seconds"),
                "rounds": 0,
                "still": 0,
                "state": "running",
                "why": "Starts with the next look, within a minute.",
            }
            save()
            return jsonify(auto=view(p))

    return tick, lambda: threading.Thread(target=loop, daemon=True).start()
