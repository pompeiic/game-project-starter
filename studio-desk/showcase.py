"""What agents show the director: a question with choices, a result to judge, or work in progress.

An agent on this PC sends one JSON request (the director-review skill has a script for it):

POST /api/agents/show   header Origin: http://127.0.0.1:<port>
  project   the project folder, as on the board
  kind      question, result or progress
  title     what this is about, in the director's words
  question  question: the one thing to decide. result: what to judge (optional)
  say       one or two sentences: what is different, what to look at
  weak      the weakest spot the agent knows about
  options   question only, 2 to 6: [{"name", "text", "pick": true for the recommendation, "media": [...]}]
  media     [{"path": absolute path of a picture or video on this PC, "label": "Front"}]
  link      the asking agent's T3 link. The answer goes there, or to the coordinator
  task      optional: id or code of the card this belongs to
  blocking  true when work can't go on without the answer. Automatic mode waits for it
  replaces  optional: the id of an older submission this one replaces

GET /api/agents/show/<id> tells whether it was answered and how.
Files are copied, so an agent may clean up its folder. Nothing leaves this PC.
"""

import re
import base64
import io
import json
import os
import secrets
import shutil
import subprocess
import threading
from pathlib import Path
from urllib.parse import quote, unquote

from flask import abort, jsonify, request, send_file
from PIL import Image, ImageOps

import board
import desk_tools as desk
import notify
import quality

KINDS = ("question", "result", "progress")
# More than this and the director stops looking. Questions are never held back.
RESULTS_MAX = 5
IMAGE_MAX = 25_000_000
VIDEO_MAX = 300_000_000
# Newest pictures of running work, per agent, and how long answered ones keep their files.
PROGRESS_KEEP = 6
ANSWERED_DAYS = 14
STORE_MAX = 1_000_000_000
# A picture older than this says nothing about what the agent does now.
LIVE_SECONDS = 3 * 3600
MARKS = 4
# What only agents understand: commit ids, paths and file names.
INSIDE = re.compile(
    r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b|\w\\\w|\.(?:md|py|cpp|h|json|cmd|uasset|umap)\b"
)

_lock = threading.RLock()
_live = {}


def _age(iso):
    return board._age(iso)


def web_link(link):
    """Agents know their thread as t3-thread://v2/<environment>/<id>. The board uses the web address."""
    head, own = "t3-thread://v2/", link.startswith("t3-thread://v2/")
    rest = link[len(head) :] if own else link[len(desk.LINK) :] if link.startswith(desk.LINK) else ""
    env, _, tid = rest.partition("/")
    return desk.LINK + env + "/" + quote(unquote(tid), safe="") if env and tid else link


def media_type(f):
    """image or video by content, or an empty string. The name alone proves nothing."""
    try:
        with open(f, "rb") as h:
            head = h.read(16)
        if f.suffix.lower() in board.VIDEOS:
            return "video" if head[4:8] == b"ftyp" or head[:4] == b"\x1a\x45\xdf\xa3" else ""
        with Image.open(f) as img:
            img.verify()
        return "image"
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return ""


class Store:
    """One folder per project: index.json and a folder of copied files per submission."""

    def __init__(self, home, pid):
        self.root = Path(home) / "shows" / pid
        self.index = self.root / "index.json"

    def read(self):
        try:
            rows = json.loads(self.index.read_text("utf8"))
            return rows if isinstance(rows, list) else []
        except (OSError, ValueError):
            return []

    def write(self, rows):
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.index.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf8")
        tmp.replace(self.index)

    def drop(self, row):
        shutil.rmtree(self.root / row["id"], ignore_errors=True)

    def size(self, row):
        try:
            return sum(f.stat().st_size for f in (self.root / row["id"]).iterdir())
        except OSError:
            return 0

    def tidy(self, rows):
        """Keep open ones, the newest progress per agent and recent answers."""
        kept, seen = [], {}
        for row in reversed(rows):  # stored in the order they came in
            if row["kind"] == "progress":
                n = seen[row["link"]] = seen.get(row["link"], 0) + 1
                gone = n > PROGRESS_KEEP or _age(row["at"]) > 3 * 86400
            else:
                gone = row["state"] != "open" and _age(row.get("closed") or row["at"]) > ANSWERED_DAYS * 86400
            if gone:
                self.drop(row)
            else:
                kept.append(row)
        # Over the limit, the oldest finished ones go first. Open questions always stay.
        total = sum(map(self.size, kept))
        for row in reversed(list(kept)):
            if total <= STORE_MAX:
                break
            if row["state"] != "open" or row["kind"] == "progress":
                total -= self.size(row)
                self.drop(row)
                kept.remove(row)
        return kept[::-1]


def elsewhere(pid):
    """Set by studio.py: the address of this project on the director's other devices, or nothing."""
    return ""


def waiting(home, pid, blocking=None):
    """Open questions and results, the ones that hold up work first."""
    with _lock:
        rows = [
            r
            for r in Store(home, pid).read()
            if r["state"] == "open"
            and r["kind"] != "progress"
            and (blocking is None or r["blocking"] is blocking)
        ]
    return sorted(rows, key=lambda r: (not r["blocking"], r["kind"] != "question", r["at"]))


def waiting_ids(home, pid):
    """Enough for a page to notice that something new came in or was settled."""
    return [r["id"] for r in waiting(home, pid)]


def answer_message(row, answer, folder):
    """The director's answer as the agent gets it. Plain facts, no interpretation."""
    lines = ["The creative director answered in Studio Desk.", "", "About: " + row["title"]]
    if row["question"]:
        lines.append("Question: " + row["question"])
    names = [o["name"] for o in row["options"]]
    if answer["say"] == "pick":
        n = answer["pick"]
        lines.append(f"Answer: {chr(65 + n)} · {names[n]}")
        if row["options"][n]["text"]:
            lines.append("What that choice said: " + row["options"][n]["text"])
        best = next((i for i, o in enumerate(row["options"]) if o["pick"]), None)
        if best is not None and best != n:
            lines.append(f"Your recommendation was {chr(65 + best)} · {names[best]}. The director's choice counts.")
    elif answer["say"] == "yes":
        lines.append("Answer: yes, approved. This covers what was shown here and nothing else.")
    elif answer["say"] == "no":
        lines.append("Answer: " + ("none of the choices fits." if names else "no, not approved yet."))
    if answer["note"]:
        lines += ["", "In the director's words:", answer["note"]]
    marks = answer.get("marks") or []
    if marks:
        lines += ["", "The director marked these pictures. Open them: the drawing shows the spot."]
        lines += [f"- {m['text'] or 'Picture'}: {folder / m['file']}" for m in marks]
    lines += [
        "",
        f"Studio Desk id: {row['id']}. Record the answer where the project keeps decisions and requests, "
        "turn criticism into a rule with the feedback-to-rules skill if the project has it, then continue "
        "with the work this answer unblocks. Show the next result in Studio Desk again.",
    ]
    return "\n".join(lines)


def public(row):
    """What a page gets. File names stay on the server; the page asks by number."""
    keys = ("id", "kind", "title", "question", "say", "weak", "blocking", "options", "at", "state",
            "answer", "closed", "who", "task", "link", "sent")
    return {
        **{k: row.get(k) for k in keys},
        "media": [{"type": m["type"], "label": m["label"]} for m in row["media"]],
    }


def marked(check, field, m):
    """One picture the director drew on, as a clean JPEG."""
    check(isinstance(m, dict), "Invalid picture.")
    text = field(m, "text", 120)
    try:
        blob = base64.b64decode(field(m, "photo", 540_000), validate=True)
        with Image.open(io.BytesIO(blob)) as img:
            check(img.width * img.height <= 4_000_000, "Use a smaller image.")
            out = io.BytesIO()
            ImageOps.exif_transpose(img).convert("RGB").save(out, "JPEG", quality=90)
    except (ValueError, OSError, Image.DecompressionBombError):
        abort(400, description="Invalid picture.")
    return text, out.getvalue()


def live_picture(p, home, reviewed, row):
    """The newest thing a busy agent showed: sent as progress, or named in its latest messages."""
    link = row.get("link")
    with _lock:
        mine = [
            r
            for r in Store(home, p["id"]).read()
            if r["link"] == link and r["media"] and r["state"] == "open" and _age(r["at"]) < LIVE_SECONDS
        ]
    if mine:
        last = mine[-1]
        return {
            "src": f"/api/{p['id']}/show/{last['id']}/0",
            "type": last["media"][0]["type"],
            "say": last["say"] or last["title"],
        }
    tid = desk.thread_id(link)
    roots = board.report_roots(p, reviewed, home, row.get("tree") or "")
    for raw in row.get("shots") or []:
        f = board.trusted(raw, roots, row.get("tree") or p["path"])
        if f:
            _live[p["id"], tid] = f
            return {
                "src": f"/api/{p['id']}/live/{tid}?v={int(f.stat().st_mtime)}",
                "type": "video" if f.suffix.lower() in board.VIDEOS else "image",
                "say": "",
            }
    return None


def attach(app, home, projects, task, get, reviewed, check, field, lock, save, origin):
    def roots(p):
        t3 = Path.home() / ".t3"
        return [
            *board.report_roots(p, reviewed, home, ""),
            (t3 / "worktrees").resolve(),
            (t3 / "scratch").resolve(),
        ]

    def gather(p, items, folder, media):
        """Check and copy files. Returns their numbers in the flat media list."""
        check(isinstance(items, list) and len(items) <= 8, "Send at most 8 pictures or videos each.")
        numbers = []
        for item in items:
            check(isinstance(item, dict), "Each file needs a path.")
            raw = field(item, "path", 600)
            f = board.trusted(raw, roots(p), None, VIDEO_MAX)
            check(
                f and os.path.isabs(raw),
                f"Can't use {raw!r}. Send the absolute path of a png, jpg, webp, gif, mp4 or webm "
                "inside the project or its T3 worktree on this PC.",
            )
            kind = media_type(f)
            check(kind, f"{f.name} isn't a readable picture or video.")
            check(kind == "video" or f.stat().st_size <= IMAGE_MAX, f"{f.name} is larger than 25 MB.")
            folder.mkdir(parents=True, exist_ok=True)
            name = f"{len(media)}{f.suffix.lower()}"
            shutil.copyfile(f, folder / name)
            numbers.append(len(media))
            media.append({"file": name, "type": kind, "label": field(item, "label", 60)})
        return numbers

    def find(sid):
        for pid in list(projects()):
            row = next((r for r in Store(home, pid).read() if r["id"] == sid), None)
            if row:
                return pid, row
        abort(404)

    @app.post("/api/agents/show")
    def submit_show():
        d = request.get_json()
        check(isinstance(d, dict), "Send JSON.")
        folder = field(d, "project", 1000)
        p = next(
            (x for x in projects().values() if folder and Path(x["path"]).resolve() == Path(folder).resolve()),
            None,
        )
        check(p, "No Studio Desk project for that folder.")
        store = Store(home, p["id"])
        if d.get("withdraw"):
            with _lock:
                rows = store.read()
                row = next((r for r in rows if r["id"] == d["withdraw"] and r["state"] == "open"), None)
                check(row, "Nothing open with that id.")
                row.update(state="withdrawn", closed=quality.now())
                store.write(store.tidy(rows))
            return jsonify(ok=True)
        kind = field(d, "kind", 20)
        check(kind in KINDS, "Kind must be question, result or progress.")
        title = field(d, "title", 140)
        question = field(d, "question", 400)
        check(title, "Give it a title the director understands.")
        check(kind != "question" or question, "Ask one question.")
        options = d.get("options") or []
        check(
            isinstance(options, list) and (not options or (kind == "question" and 2 <= len(options) <= 6)),
            "Only a question has choices, 2 to 6 of them.",
        )
        if kind == "result":
            old = field(d, "replaces", 40)
            full = [r for r in waiting(home, p["id"]) if r["kind"] == "result" and r["id"] != old]
            check(
                len(full) < RESULTS_MAX,
                f"{len(full)} results already wait for the director. Close what they settled in the chat or a newer "
                "version replaced (withdraw), replace an older one (replaces), put small changes together into one "
                "result, or send this as progress. Open: " + "; ".join(r["id"] + " " + r["title"] for r in full[:12]),
            )
        link = web_link(field(d, "link", 1500))
        check(not link or desk.thread_id(link), "Send the agent's T3 link, starting with " + desk.LINK)
        check(isinstance(d.get("blocking", False), bool), "Blocking is true or false.")
        sid = secrets.token_hex(6)
        media, chosen = [], []
        target = store.root / sid
        try:
            own = gather(p, d.get("media") or [], target, media)
            for o in options:
                check(isinstance(o, dict) and field(o, "name", 80), "Each choice needs a name.")
                chosen.append(
                    {
                        "name": field(o, "name", 80),
                        "text": field(o, "text", 400),
                        "pick": o.get("pick") is True,
                        "media": gather(p, o.get("media") or [], target, media),
                    }
                )
            check(sum(o["pick"] for o in chosen) <= 1, "Recommend one choice, not several.")
            say = field(d, "say", 700)
            check(kind != "progress" or own or say, "Progress needs a picture, a video or a sentence.")
            check(kind != "result" or own, "A result needs a picture or a video the director can judge.")
        except Exception:
            shutil.rmtree(target, ignore_errors=True)
            raise
        want = field(d, "task", 100)
        with lock:
            found = [
                t
                for t in p["tasks"]
                if want and (want in (t["id"], t.get("code")) or want.upper() == board.code(t["title"]))
            ]
            card = found[0] if len(found) == 1 else next((t for t in p["tasks"] if link and t.get("link") == link), None)
            who = field(d, "who", 100) or (
                "Your coordinator" if link and link == p.get("coordinator") else (p.get("leads") or {}).get(link, {}).get("title", "")
            )
        row = {
            "id": sid,
            "kind": kind,
            "title": title,
            "question": question,
            "say": say,
            "weak": field(d, "weak", 400),
            "options": chosen,
            "own": own,
            "media": media,
            "link": link,
            "who": who,
            "task": card["id"] if card else "",
            "blocking": kind == "question" and d.get("blocking") is True,
            "at": quality.now(),
            "state": "open",
        }
        with _lock:
            rows = store.read()
            old = field(d, "replaces", 40)
            for r in rows:
                if old and r["id"] == old and r["state"] == "open":
                    r.update(state="replaced", closed=quality.now())
            rows.append(row)
            store.write(store.tidy(rows))
        if kind != "progress":
            notify.send(
                p["name"] + (" waits for your answer" if row["blocking"] else ": something to look at"),
                question or title,
                f"{origin}/?project={p['id']}&show={sid}",
            )
        path = f"/?project={p['id']}&show={sid}"
        other = elsewhere(p["id"])
        return jsonify(ok=True, id=sid, url=origin + path, anywhere=other + path if other else "")

    @app.post("/api/agents/plan")
    def submit_plan():
        """Divide a milestone into stages: cards in order, each with something the director can see."""
        d = request.get_json()
        check(isinstance(d, dict), "Send JSON.")
        folder = field(d, "project", 1000)
        p = next(
            (x for x in projects().values() if folder and Path(x["path"]).resolve() == Path(folder).resolve()),
            None,
        )
        check(p, "No Studio Desk project for that folder.")
        ms, stages = field(d, "milestone", 200), d.get("stages")
        check(isinstance(stages, list) and 2 <= len(stages) <= 6, "Use 2 to 6 stages. Put smaller steps inside them.")
        rows = []
        for n, x in enumerate(stages, 1):
            check(isinstance(x, dict), "Each stage needs a title and a result.")
            title, result = field(x, "title", 100), field(x, "result", 400)
            done = x.get("done") or []
            check(title and result, "Each stage needs a title and what the director can see or play then.")
            check(isinstance(done, list) and done and all(isinstance(y, str) and y.strip() for y in done), "Each stage needs Done when lines.")
            rows.append((n, title, result, done[:6]))
        with lock:
            check(ms in p["milestones"], "Unknown milestone.")
            old = [t for t in p["tasks"] if t.get("ms") == ms and t.get("stage")]
            started = [t for t in old if t["lane"] != "Backlog" or t.get("link") or t.get("events")]
            check(not old or d.get("replace") is True, "This milestone already has stages. Send replace: true to plan the open ones again.")
            check(not started or len(started) == len([t for t in started if t["lane"] == "Done"]), "A stage is being worked on. Finish or close it first.")
            p["tasks"] = [t for t in p["tasks"] if t not in old or t in started]
            # Before the other cards of the milestone: its own card is the final decision.
            at = next((i for i, t in enumerate(p["tasks"]) if t.get("ms") == ms and t not in started), len(p["tasks"]))
            new = []
            for n, title, result, done in rows:
                t = task(title, "Backlog", ms, "You can then: " + result)
                t.update(stage=len(started) + n, done="\n".join(y.strip()[:300] for y in done))
                new.append(t)
            p["tasks"][at:at] = new
            p["rev"] += 1
            save()
        return jsonify(ok=True, stages=[{"id": t["id"], "title": t["title"]} for t in new])

    @app.post("/api/agents/card")
    def explain_card():
        """Explain one card to the director: what is new, how to get there, what to look for."""
        d = request.get_json()
        check(isinstance(d, dict), "Send JSON.")
        folder, want = field(d, "project", 1000), field(d, "task", 200)
        p = next(
            (x for x in projects().values() if folder and Path(x["path"]).resolve() == Path(folder).resolve()),
            None,
        )
        check(p, "No Studio Desk project for that folder.")
        say, play, look = field(d, "say", 300), field(d, "play", 400), d.get("look") or []
        check(say, "Say in one or two sentences what is new for the player.")
        check(
            isinstance(look, list) and len(look) <= 5 and all(isinstance(x, str) and 0 < len(x.strip()) <= 200 for x in look),
            "Use up to five short points to look for.",
        )
        check(
            not INSIDE.search(" ".join([say, play, *look])),
            "Leave out commit ids, file names and paths. They belong in the card's notes.",
        )
        with lock:
            found = [
                t
                for t in p["tasks"]
                if want and (want in (t["id"], t.get("code"), t["title"]) or t["title"].split(" ")[0].rstrip(":.") == want)
            ]
            check(len(found) == 1, "No single card with that id, code or title.")
            found[0]["brief"] = {"say": say, "play": play, "look": [x.strip() for x in look]}
            p["rev"] += 1
            save()
        return jsonify(ok=True, id=found[0]["id"])

    @app.get("/api/agents/show/<sid>")
    def show_state(sid):
        _, row = find(sid)
        return jsonify(id=sid, state=row["state"], answer=row.get("answer"), options=[o["name"] for o in row["options"]])

    @app.get("/api/<pid>/shows")
    def shows(pid):
        get(pid)
        with _lock:
            rows = Store(home, pid).read()
        done = [r for r in rows if r["state"] == "answered"]
        return jsonify(
            open=[public(r) for r in waiting(home, pid)],
            answered=[public(r) for r in sorted(done, key=lambda r: r["closed"], reverse=True)[:12]],
            progress=[public(r) for r in reversed(rows) if r["kind"] == "progress" and r["state"] == "open"][:24],
        )

    @app.get("/api/<pid>/show/<sid>/<int:n>")
    def show_file(pid, sid, n):
        get(pid)
        store = Store(home, pid)
        row = next((r for r in store.read() if r["id"] == sid), None)
        if not row or n >= len(row["media"]):
            abort(404)
        f = store.root / sid / row["media"][n]["file"]
        if not f.is_file():
            abort(404)
        # Ranges let the browser jump inside a video.
        return send_file(f, conditional=True)

    @app.get("/api/<pid>/live/<tid>")
    def live_file(pid, tid):
        get(pid)
        f = _live.get((pid, tid))
        if not f or not f.is_file():
            abort(404)
        return send_file(f, conditional=True)

    def deliver(p, row, message):
        """Send to the asking agent on this PC, else to the coordinator. Returns who got it, or ''."""
        try:
            have = {r.get("link"): r for r in desk.threads(p["path"])}
        except (OSError, ValueError, subprocess.SubprocessError):
            return ""
        for link in dict.fromkeys([row["link"], p.get("coordinator", "")]):
            tid = desk.thread_id(link)
            if not tid or link not in have or have[link].get("settled"):
                continue
            try:
                desk.send(p["path"], tid, message)
                return "coordinator" if link == p.get("coordinator") else "agent"
            except (OSError, ValueError, subprocess.SubprocessError):
                # A timeout may still have arrived. Never send the same answer to someone else.
                return ""
        return ""

    @app.post("/api/<pid>/show/<sid>/answer")
    def answer_show(pid, sid):
        d = request.get_json()
        p = get(pid)
        say = field(d, "say", 10)
        note = field(d, "note", 4000)
        again = d.get("again") is True
        store = Store(home, pid)
        with _lock:
            rows = store.read()
            row = next((r for r in rows if r["id"] == sid), None)
            check(row and row["kind"] != "progress", "This isn't here anymore.")
            if again:
                check(row["state"] == "answered" and not row.get("sent"), "This answer was already sent.")
                answer = row["answer"]
            else:
                check(row["state"] == "open", "You already answered this, or a newer version replaced it.")
                pick = d.get("pick")
                if row["options"]:
                    check(say in ("pick", "no"), "Choose one, or say that none fits.")
                    check(
                        say == "no" or (isinstance(pick, int) and not isinstance(pick, bool) and 0 <= pick < len(row["options"])),
                        "Choose one of the options.",
                    )
                elif row["kind"] == "question":
                    check(say == "answer" and note, "Write your answer.")
                else:
                    check(say in ("yes", "no"), "Say yes or no.")
                check(say != "no" or note, "Say what should be different.")
                marks = d.get("marks") or []
                check(isinstance(marks, list) and len(marks) <= MARKS, f"At most {MARKS} marked pictures.")
                pictures = [marked(check, field, m) for m in marks]
                answer = {"say": say, "note": note, "date": quality.now(), "marks": []}
                if say == "pick":
                    answer["pick"] = pick
                (store.root / sid).mkdir(parents=True, exist_ok=True)
                for n, (text, blob) in enumerate(pictures, 1):
                    (store.root / sid / f"mark-{n}.jpg").write_bytes(blob)
                    answer["marks"].append({"text": text, "file": f"mark-{n}.jpg"})
                row.update(state="answered", answer=answer, closed=quality.now(), sent="")
                store.write(rows)
        # The card this belongs to follows a plain yes or no.
        extra = {}
        if not again and row["kind"] == "result" and row["task"]:
            with lock:
                t = next((x for x in p["tasks"] if x["id"] == row["task"]), None)
                if t and t["lane"] == "Review":
                    event = {"kind": "approved" if say == "yes" else "changes", "date": quality.now()}
                    if note:
                        event["note"] = note
                    if say == "no":
                        event["sent"] = True
                    t.setdefault("events", []).append(event)
                    t["lane"] = "Done" if say == "yes" else "Backlog"
                    p["rev"] += 1
                    save()
                    extra = {"tasks": p["tasks"], "rev": p["rev"]}
        sent = deliver(p, row, answer_message(row, answer, store.root / sid))
        with _lock:
            rows = store.read()
            for r in rows:
                if r["id"] == sid:
                    r["sent"] = sent
            store.write(store.tidy(rows))
        return jsonify(ok=True, sent=sent, **extra)
