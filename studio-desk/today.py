"""The Today page: play the newest version, see what is new, keep the project healthy.

Most work happens in the coordinator's chat. This page answers the questions that come up
between messages: can I play it, what is new in it, does anything need me?
"""

import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from flask import abort, jsonify, request

import coord_t3
import desk_tools as desk
import quality

# Codex reads this much of a project's AGENTS.md by default and drops the rest.
RULES_LIMIT = 32 * 1024
# Unreal needs room for builds and shaders. Below this, builds and saves start to fail.
LOW_DISK = 25
SHOWN = 12
# Changed files nobody saved in Git. A day of normal work is fine, more is a risk.
UNSAVED_FILES, UNSAVED_DAYS = 15, 1


def label(name):
    """A readable name for a launcher: PlayEastMarket.cmd -> East Market, Play.cmd -> The game."""
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", Path(name).stem)
    words = re.sub(r"^play\b[\s_-]*", "", words, flags=re.IGNORECASE)
    return re.sub(r"[_-]+", " ", words).strip() or "The game"


def launchers(root):
    """Play*.cmd files in the project's top folder: Play.cmd first, then the newest."""
    try:
        files = [
            f
            for f in Path(root).iterdir()
            if f.suffix.lower() in (".cmd", ".bat")
            and re.match(r"play(?![a-z])", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", f.stem), re.I)
            and f.is_file()
            and not f.is_symlink()
        ]
        return sorted(
            files, key=lambda f: (f.stem.lower() != "play", -f.stat().st_mtime)
        )
    except OSError:
        return []


def _git(root, *args):
    try:
        return desk.git(Path(root), *args).strip()
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""


def version(root, since=""):
    """What the launchers run now, and the changes in it since the commit you last played."""
    sha = _git(root, "rev-parse", "HEAD")
    if not re.fullmatch("[0-9a-f]{40,64}", sha):
        return {}
    known = bool(since) and _git(root, "cat-file", "-t", since) == "commit"
    span = [since + "..HEAD"] if known else ["HEAD"]
    log = _git(
        root, "log", "--no-merges", "-n", str(SHOWN), "--format=%s%x1f%cI", *span, "--"
    )
    rows = [line.split("\x1f") for line in log.splitlines() if "\x1f" in line]
    count = _git(root, "rev-list", "--count", "--no-merges", *span, "--") if known else ""
    return {
        "sha": sha,
        "branch": _git(root, "symbolic-ref", "--short", "HEAD"),
        "date": _git(root, "log", "-1", "--format=%cI"),
        "changes": [{"title": t, "date": d} for t, d in rows],
        # None: never played from here, so "new" has no starting point.
        "new": int(count) if count.isdigit() else None,
    }


WISHES = "docs/requests.md"


def wishes(root):
    """The director's open wishes from docs/requests.md, oldest first. None without a list."""
    try:
        text = (Path(root) / WISHES).read_text("utf-8-sig", errors="replace")
    except OSError:
        return None
    rows = []
    for line in text.splitlines():
        if not re.match(r"\|\s*\d+\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[3].lower() in ("done", "dropped"):
            continue
        try:
            days = max(0, (date.today() - date.fromisoformat(cells[1])).days)
        except ValueError:
            days = 0
        rows.append(
            {
                "wish": cells[2][:200],
                "state": cells[3][:20],
                "note": cells[4][:200],
                "days": days,
                "again": "asked again" in line.lower(),
            }
        )
    # Ready to try first, then what you asked twice, then the longest wait.
    rows.sort(key=lambda r: (r["state"].lower() != "try it", not r["again"], -r["days"]))
    return {"open": len(rows), "rows": rows[:8], "file": WISHES}


# Agents get this long to write a new message into the list before it counts as missed.
GRACE = 3600
CHATS = 8
_unread = {}
_unread_lock = threading.Lock()


def read_up_to(root):
    """The moment up to which the chats are in the list, in this PC's local time. None if not given."""
    try:
        text = (Path(root) / WISHES).read_text("utf-8-sig", errors="replace")
        found = re.search(r"^Chats read up to: (\d{4}-\d\d-\d\d)(?:[ T](\d\d:\d\d))?", text, re.M)
        return datetime.fromisoformat(found[1] + " " + (found[2] or "00:00")).timestamp()
    except (OSError, TypeError, ValueError):
        return None


def outbox(p):
    """Messages sent from here that the coordinator hasn't put on the list yet, newest first."""
    since = read_up_to(p["path"]) or 0
    rows = [
        x
        for x in p.get("outbox", [])
        # The list keeps minutes, so a message from the same minute is in it.
        if _when(x["at"]) >= since + 60 and time.time() - _when(x["at"]) < 7 * 86400
    ]
    return rows[::-1]


def note_key(root):
    """The key that writes a note in the game, as the project set it. Empty without the feedback plugin."""
    root = Path(root)
    try:
        text = (root / "Config/DefaultGame.ini").read_text("utf-8-sig", errors="replace")
    except OSError:
        text = ""
    for name in ("BookmarkChord", "OpenChord"):
        found = re.search(rf"^{name}=\(Key=(\w+)([^)]*)\)", text, re.M)
        if found and found[1] != "None":
            held = [k for k, flag in (("Ctrl", "bCtrl"), ("Shift", "bShift"), ("Alt", "bAlt")) if re.search(flag + "=True", found[2], re.I)]
            return "+".join([*held, found[1]])
    return "F6" if (root / "Plugins/PlaytestFeedback").is_dir() else ""


def _when(iso):
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def missed(root, now=None):
    """The director's own messages that are newer than the list, oldest first.

    T3 marks who wrote a message. Agents' messages and answers to an agent's question don't
    count. Only chats on this PC can be read, and T3 returns the latest part of each.
    """
    since, now = read_up_to(root), now or time.time()
    if since is None:
        return []
    found = []
    chats = [
        r
        for r in desk.threads(root)
        if r.get("createdBy") != "agent"
        and not r.get("parentThreadId")
        and _when(r.get("updatedAt")) > since
    ]
    for r in chats[:CHATS]:
        tid = desk.thread_id(r.get("link"))
        if not tid:
            continue
        for m in coord_t3.projection(tid)["messages"]:
            at = _when(m.get("createdAt"))
            if (
                m.get("role") == "user"
                and m.get("createdBy") == "user"
                and m.get("creationSource") in ("web", "mobile")
                # The list only keeps minutes, so a message from the same minute is in it.
                and since + 60 <= at <= now - GRACE
                and not re.match(r"\s*/\w+", m.get("text") or "")
            ):
                text = " ".join((m.get("text") or "").split())
                found.append({"at": m["createdAt"], "chat": r.get("title", ""), "text": text[:140] or "Files without text"})
    return sorted(found, key=lambda x: x["at"])


def health(root):
    """Problems a director should hear about before they cost work, in plain words."""
    root, found = Path(root), []
    if _git(root, "remote"):
        n = _git(root, "rev-list", "--count", "HEAD", "--not", "--remotes")
        if n.isdigit() and int(n) >= 10:
            found.append(
                {
                    "kind": "backup",
                    "text": f"{int(n)} changes exist only on this PC. If the drive fails, they are gone.",
                    "ask": "The current branch has changes that were never pushed. Push it to our "
                    "private GitHub repository as a backup, without merging it into main, and "
                    "tell me when it's safe.",
                }
            )
    last = _when(_git(root, "log", "-1", "--format=%cI"))
    days = int((time.time() - last) // 86400) if last else 0
    if days >= UNSAVED_DAYS:
        n = len(_git(root, "status", "--porcelain", "--untracked-files=all").splitlines())
        if n >= UNSAVED_FILES:
            found.append(
                {
                    "kind": "unsaved",
                    "text": f"{n} changed files were never saved in Git. The last save was "
                    f"{days} {'day' if days == 1 else 'days'} ago. If the drive fails or an agent makes a mistake, they are gone.",
                    "ask": "Our current work isn't saved in Git. When no helper is writing, commit it on the "
                    "working branch without changing any content, leave out secrets, logs and licensed packs, "
                    "push the branch to our private repository without merging it, and tell me when it's safe. "
                    "From now on commit after every finished piece of work.",
                }
            )
    try:
        size = (root / "AGENTS.md").stat().st_size
    except OSError:
        size = 0
    if size > RULES_LIMIT:
        found.append(
            {
                "kind": "rules",
                "text": f"The project rules are too long ({size // 1024} KB). Codex agents only "
                f"read the first {RULES_LIMIT // 1024} KB, so they miss the rest.",
                "ask": "AGENTS.md is longer than Codex reads (32 KB), so agents miss rules. Use the "
                "project-rules skill if we have it: keep the lasting rules in AGENTS.md, move "
                "feature notes into docs and link them. Don't lose any rule, and show me the "
                "before and after size.",
            }
        )
    try:
        free = shutil.disk_usage(root).free / 1e9
    except OSError:
        free = LOW_DISK
    if free < LOW_DISK:
        found.append(
            {
                "kind": "disk",
                "text": f"Only {free:.0f} GB free on this drive. Builds may fail.",
                "ask": "The project drive is nearly full. Do a dry run of the disk-cleanup skill, "
                "tell me in a short list what would go and how much space it frees, and wait "
                "for my yes.",
            }
        )
    return found


_away = {"at": 0.0, "rows": []}


def away(p, now=None):
    """Computers this project's agents used in the last week that can't be reached now.

    Work and files there wait silently, and nobody else would tell the director.
    """
    since = (now or datetime.now(UTC)) - timedelta(days=7)
    used = {
        str(x.get("machine", "")).casefold()
        for x in (p.get("leads") or {}).values()
        if x.get("updatedAt") and datetime.fromisoformat(x["updatedAt"]) > since
    }
    if not used:
        return []
    with _unread_lock:
        if time.monotonic() - _away["at"] > 120 or not _away["at"]:
            try:
                raw = subprocess.run(
                    [desk.cli(), "environment", "list", "--json"], capture_output=True, timeout=45, creationflags=desk.FLAGS, check=True
                ).stdout
                rows = [x["label"] for x in json.loads(raw) if x["status"] == "unreachable"]
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                # Not an answer, so it isn't kept. The page asks again.
                return None
            _away.update(at=time.monotonic(), rows=rows)
        return [x for x in _away["rows"] if x.casefold() in used]


def missing_list(p):
    """A project with a coordinator needs a list of wishes, or they stay buried in chats."""
    if not p.get("coordinator") or (Path(p["path"]) / WISHES).is_file():
        return []
    return [
        {
            "kind": "wishes",
            "text": "There is no list of your wishes. What you ask for only lives in the chats and can get lost.",
            "ask": "Start docs/requests.md with the director-requests skill. Read my own messages from "
            "the last two weeks in all chats of this project, collect every wish, check each one "
            "in the game and show me the ones that were never finished.",
        }
    ]


def attach(app, get, check, field, lock, save):
    @app.get("/api/<pid>/today")
    def today(pid):
        p = get(pid)
        played = p.get("played") or {}
        files = launchers(p["path"])
        return jsonify(
            launchers=[{"id": f.name, "label": label(f.name)} for f in files],
            last=played.get("file", ""),
            played=played.get("date", ""),
            version=version(p["path"], played.get("sha", "")),
            health=health(p["path"]) + missing_list(p),
            wishes=wishes(p["path"]),
            outbox=outbox(p),
            noteKey=note_key(p["path"]),
        )

    @app.get("/api/<pid>/away")
    def away_now(pid):
        return jsonify(rows=away(get(pid)))

    @app.get("/api/<pid>/unread")
    def unread(pid):
        """Separate from Today, because reading the chats takes a moment."""
        p = get(pid)
        # Without a coordinator nobody keeps a list. The same answer serves every open page.
        if not p.get("coordinator"):
            return jsonify(count=0, rows=[])
        key = (pid, read_up_to(p["path"]))
        with _unread_lock:
            old = _unread.get(pid)
            if not old or old[0] != key or time.monotonic() - old[1] > 120:
                try:
                    rows = missed(p["path"])
                except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, coord_t3.NativeError):
                    return jsonify(count=0, rows=[], offline=True)
                old = _unread[pid] = (key, time.monotonic(), rows)
        return jsonify(count=len(old[2]), rows=old[2][:3])

    @app.post("/api/<pid>/play")
    def play(pid):
        """Open one of the project's own launchers, like a double click in Explorer."""
        p = get(pid)
        check(not request.environ.get("desk.mobile"), "Play it on your PC.")
        name = field(request.get_json(), "file")
        f = next((x for x in launchers(p["path"]) if x.name == name), None)
        check(f, "That launcher isn't in the project folder anymore.")
        try:
            os.startfile(str(f), cwd=str(f.parent))
        except OSError:
            abort(400, description="Windows couldn't start " + f.name + ".")
        with lock:
            # A setting, not a board change: the board version stays.
            p["played"] = {
                "file": f.name,
                "sha": _git(p["path"], "rev-parse", "HEAD"),
                "date": quality.now(),
            }
            save()
        return jsonify(ok=True)

    @app.post("/api/<pid>/tidy")
    def tidy(pid):
        """Close results nobody will judge anymore, or bring them back. Nothing is sent or merged."""
        d = request.get_json()
        p = get(pid)
        ids, action = d.get("ids"), field(d, "action")
        check(
            isinstance(ids, list)
            and 0 < len(ids) <= 500
            and all(isinstance(x, str) for x in ids)
            and action in ("close", "restore"),
            "Choose what to close.",
        )
        done = []
        with lock:
            for t in p["tasks"]:
                if t["id"] not in ids:
                    continue
                events = t.setdefault("events", [])
                if action == "close":
                    if t["lane"] == "Done" or t.get("launch") or t.get("queued"):
                        continue
                    events.append(
                        {"kind": "closed", "date": quality.now(), "from": t["lane"]}
                    )
                    t["lane"] = "Done"
                elif (
                    t["lane"] == "Done" and events and events[-1].get("kind") == "closed"
                ):
                    t["lane"] = events.pop()["from"]
                else:
                    continue
                done.append(t["id"])
            check(done, "Nothing to change. Refresh the page.")
            p["rev"] += 1
            save()
            return jsonify(tasks=p["tasks"], rev=p["rev"], changed=done)
