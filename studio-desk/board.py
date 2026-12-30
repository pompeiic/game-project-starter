"""Board status from live agents, agent reports and plain yes or no decisions."""

import base64
import io
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote

from flask import abort, jsonify, request, send_file
from markdown_it import MarkdownIt
from markupsafe import escape
from PIL import Image, ImageOps
from werkzeug.exceptions import HTTPException

import desk_tools as desk
import quality

IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
VIDEOS = (".mp4", ".webm")
EXT = r"\.(?:png|jpe?g|webp|gif|mp4|webm)"
# Screenshot paths an agent mentions: quoted (may contain spaces or be relative) or bare drive paths.
QUOTED = re.compile(r"[`<\"']([^`<>\"'\n]{1,400}?" + EXT + r")[`>\"']", re.IGNORECASE)
DRIVE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\n`'\"<>|*?]{0,400}?" + EXT, re.IGNORECASE
)
# ![label](path) or ![label](<path with spaces>)
MARKED = re.compile(r"!\[[^\]\n]*\]\(\s*(?:<([^>\n]{1,400})>|([^)\s]{1,400}))")
STARTS = ("implementation", "review", "testing", "changes", "integrate")
LAUNCHES = ("implementation", "review", "testing")
# Longest wait for a launch or a sent message to reach the agent before the board stops waiting.
START_GRACE = 600


def _age(date):
    try:
        return (datetime.now(UTC) - datetime.fromisoformat(date)).total_seconds()
    except (TypeError, ValueError):
        return START_GRACE


def starting(t, row):
    """True while the latest launch or message we sent has not reached the agent."""
    event = next(
        (
            e
            for e in reversed(t.get("events", []))
            if e.get("kind") in STARTS and e.get("link") == t.get("link") and "run" in e
        ),
        None,
    )
    return bool(
        event
        and (row.get("latestRunId") or None) == event["run"]
        and _age(event.get("date")) < START_GRACE
    )


def remote(t):
    """Name of the other computer when this task's agent was started there, else ''.

    Such a link points at a helper on this PC that only starts the remote agent, so its
    status says nothing about the real work.
    """
    event = next(
        (
            e
            for e in reversed(t.get("events", []))
            if e.get("kind") in LAUNCHES and e.get("link") == t.get("link")
        ),
        {},
    )
    machine = event.get("machine") or "PC"
    return "" if machine == "PC" else str(machine)


def agent_state(t, row):
    """Plain state for a linked task: working, waiting, starting, finished, stopped, remote,
    unknown or missing."""
    if not row:
        return "missing"
    now = desk.state(row)
    if now in ("finished", "stopped", "unknown") and starting(t, row):
        return "starting"
    # A laptop helper that started its agent can't tell us more. One that failed or reported a
    # problem goes to review so its message is seen.
    if (
        now in ("finished", "unknown")
        and remote(t)
        and row.get("remoteStarted") is not False
    ):
        return "remote"
    # An unknown T3 status never moves a card.
    return now


_details = {}
_recent = {}
# A busy agent is asked again at most this often, however many pages poll.
FRESH = 8
# Most thread lookups per poll; linked agents go first.
LOOKUPS = 8


def plain(text, n=300):
    """The first paragraph of an agent message as plain text, without markdown marks."""
    s = re.sub(r"```.*?(?:```|$)", " ", str(text or ""), flags=re.DOTALL)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]\n]+)\]\([^)\s]+\)", r"\1", s)
    s = re.sub(r"(?m)^\s{0,3}(?:#{1,6}|>|[-*+]|\d{1,3}[.)])\s+", "", s)
    s = re.sub(r"\*\*|__|`", "", s)
    s = re.sub(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])", r"\1", s)
    first = next((x for x in re.split(r"\n\s*\n", s) if x.strip()), "")
    s = re.sub(r"\s+", " ", first).strip()
    if len(s) <= n:
        return s
    return s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:-") + "…"


def mentioned(text):
    """Paths of pictures and videos an agent message names, the marked ones first."""
    return [
        *(a or b for a, b in MARKED.findall(text)),
        *(m.group(1) for m in QUOTED.finditer(text)),
        *(m.group(0) for m in DRIVE.finditer(text)),
    ]


def trusted(raw, roots, base=None, limit=300_000_000):
    """The picture or video behind a path an agent named, if it is inside a trusted folder."""
    # Network shares and device paths are never opened: touching them would contact
    # another computer before any folder check.
    raw = unquote(str(raw or "")).strip()
    if not raw or "\0" in raw or raw.replace("/", "\\").startswith("\\\\"):
        return None
    inside = lambda f: any(f.is_relative_to(r) for r in roots)  # noqa: E731
    try:
        # Check the folder on the text first, then on the real file (links can point away).
        f = Path(os.path.abspath(os.path.join(base or "", raw)))
        kind = f.suffix.lower()
        if f.drive.startswith("\\\\") or kind not in IMAGES + VIDEOS or not inside(f):
            return None
        f = f.resolve()
        if inside(f) and f.is_file() and f.stat().st_size <= (25_000_000 if kind in IMAGES else limit):
            return f
    except (OSError, ValueError):
        pass
    return None


def helpers(row):
    """Helper agents and awaited background work that keep this agent busy."""
    return sum(desk.holds(x) for x in (row or {}).get("pendingBackgroundTasks") or [])


def enrich(path, rows, tasks):
    """Add what the thread list can't tell: the latest message of each busy agent.

    Only thread show reports an open question, and its latest message says what the agent is
    doing right now. A finished laptop helper is checked once for the remote agent's link.
    Results are cached per update, and a busy agent is asked at most every FRESH seconds.
    """
    linked = {t.get("link"): t for t in tasks if t.get("link")}
    jobs = []
    clock = time.monotonic()
    for row in rows:
        t = linked.get(row.get("link"))
        tid = desk.thread_id(row.get("link"))
        # Leads on other machines can't be asked here; the coordinator reports them.
        if not tid or row.get("remoteMachine"):
            continue
        now = desk.state(row)
        if not (now == "working" or (t and now == "finished" and remote(t))):
            continue
        key = (tid, row.get("updatedAt"), row.get("latestRunId"))
        last = _recent.get(tid)
        if key in _details:
            row.update(_details[key])
        elif now == "working" and last and clock - last[0] < FRESH:
            row.update(last[1])
        else:
            jobs.append((not t, row, tid, key))
    # Linked agents first, then whoever waited longest, so every busy agent gets a turn.
    jobs.sort(key=lambda job: (job[0], _recent.get(job[2], (0,))[0]))

    def fetch(job):
        _, row, tid, key = job
        try:
            data = desk.show(path, tid, 8)
        except (OSError, ValueError, subprocess.SubprocessError):
            return row, tid, key, None
        said = [
            m.get("text", "")
            for m in data.get("messages") or []
            if isinstance(m, dict) and m.get("role") == "assistant" and m.get("text")
        ]
        return (
            row,
            tid,
            key,
            {
                "pendingRequestCount": int(
                    data["thread"].get("pendingRequestCount") or 0
                ),
                "remoteStarted": bool(
                    said
                    and re.search(r"app\.t3\.codes/threads/|t3-thread://", said[-1])
                ),
                "activity": plain(said[-1]) if said else "",
                # Newest message first: its pictures say best what the agent is on.
                "shots": [x for m in reversed(said) for x in mentioned(m)][:12],
                "tree": tree if isinstance(tree := data["thread"].get("worktreePath"), str) else "",
                "branch": branch
                if isinstance(branch := data["thread"].get("branch"), str)
                and BRANCH.fullmatch(branch)
                else "",
            },
        )

    if jobs:
        with ThreadPoolExecutor(max_workers=4) as pool:
            for row, tid, key, extra in pool.map(fetch, jobs[:LOOKUPS]):
                if extra is not None:
                    _details[key] = extra
                    _recent[tid] = (clock, extra)
                    row.update(extra)
    if len(_details) > 500:
        _details.clear()
    if len(_recent) > 200:
        _recent.clear()
    return rows


_checked = {}
# Seconds between git checks of one task, and between retries after T3 couldn't answer.
RECHECK = 60
# Approved work that waits to reach the game: missing, in a pull request, or with the coordinator.
PENDING = ("waiting", "pr", "coordinator")


def check_merges(p, tasks, rows=(), limit=3):
    """Find approved work that isn't in the game yet, and notice when it got there.

    Recently approved tasks without a record are checked once. Tasks waiting for their work or
    pull request are checked again every RECHECK seconds (git only). An integration run that
    just ended gets its final message, which may name a pull request. Only conclusive answers
    come back: {task id: info}. Runs outside the lock.
    """
    found, clock = {}, time.monotonic()
    finished = {r.get("link") for r in rows if desk.state(r) in ("finished", "stopped")}
    for t in tasks:
        m = t.get("merge") or {}
        tid = desk.thread_id(t.get("link"))
        if len(found) >= limit:
            break
        # Pending work is checked from its record: git only, even without a linked agent.
        if m.get("state") in PENDING and t.get("lane") == "Done":
            if clock - _checked.get(t["id"], -RECHECK) >= RECHECK:
                _checked[t["id"]] = clock
                if landed(p, m) == "":
                    found[t["id"]] = {"left": ""}
            continue
        if not tid:
            continue
        if m.get("state") == "integrating" and t["link"] in finished:
            try:
                said = desk.show(p["path"], tid, 2)["messages"]
                text = next(
                    x["text"]
                    for x in reversed(said)
                    if x.get("role") == "assistant" and isinstance(x.get("text"), str)
                )
                found[t["id"]] = {"said": PULL.findall(text)[:3]}
            except (
                OSError,
                ValueError,
                KeyError,
                TypeError,
                StopIteration,
                subprocess.SubprocessError,
            ):
                found[t["id"]] = {"said": []}
            continue
        if t.get("lane") != "Done" or clock - _checked.get(t["id"], -RECHECK) < RECHECK:
            continue
        yes = next(
            (e for e in reversed(t.get("events") or []) if e.get("kind") == "approved"),
            None,
        )
        if m or not yes or _age(yes.get("date")) > RECENT:
            continue
        _checked[t["id"]] = clock
        try:
            info = merge_info(p, desk.show(p["path"], tid, 1)["thread"])
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            continue
        if info["left"] is not None:
            found[t["id"]] = info
    return found


# A task code at the start of a title: "M5.2 Fluid action", "M3.1: Combat".
CODE = re.compile(r"\s*([A-Za-z]{1,4}\d+(?:\.\d+)+)(?=[\s:|\-]|$)")


def code(title):
    m = CODE.match(str(title or ""))
    return m.group(1).upper() if m else ""


def _name(title):
    return " ".join(str(title or "").split()).casefold()


def card_for(p, title):
    """The one open, unlinked card an agent is named after: the same code or the same title."""
    c, name = code(title), _name(title)
    if not name:
        return None
    found = [
        t
        for t in p["tasks"]
        if not t.get("link")
        and not t.get("launch")
        and not t.get("queued")
        and t["lane"] != "Done"
        and ((c and code(t["title"]) == c) or _name(t["title"]) == name)
    ]
    return found[0] if len(found) == 1 else None


def link_named(p, rows):
    """Link busy agents that someone else started, often the coordinator, to their cards.

    Only an agent that works or waits, isn't linked yet and names exactly one open card
    (M5.2 ...) is linked. Studio Desk's own starts (Desk-...) are linked when they start.
    Helper chats of a lead are skipped. An agent a card ever had, for example one you
    unlinked or one a newer agent replaced, is never linked again by name.
    """
    linked = {t.get("link") for t in p["tasks"] if t.get("link")}
    seen = {e.get("link") for t in p["tasks"] for e in t.get("events", [])}
    changed = False
    for r in rows:
        link = r.get("link")
        if (
            not isinstance(link, str)
            or not link.startswith(desk.LINK)
            or link in linked
            or link in seen
            or link == p.get("coordinator")
            or r.get("parentThreadId")
            or r.get("settled")
            or str(r.get("title", "")).startswith("Desk-")
            or desk.state(r) not in ("working", "waiting")
        ):
            continue
        t = card_for(p, r.get("title"))
        if not t:
            continue
        t["link"] = link
        # A new agent's work gets its own approval; an old merge result doesn't apply.
        t.pop("merge", None)
        event = {"kind": "linked", "date": quality.now(), "link": link}
        if r.get("remoteMachine"):
            event["machine"] = r["remoteMachine"]
        t.setdefault("events", []).append(event)
        linked.add(link)
        changed = True
    return changed


def reconcile(p, rows, checked=None):
    """Keep linked tasks in step with their agents and return a state per task.

    An agent that works or waits for an answer puts its task In progress. When it finishes or
    stops, the task moves to Review for a yes or no. After an approval the agent adds its work
    to the game; then the task goes to Done, or back to Review when that failed. Done tasks and
    pending launches never move.
    """
    links = {r.get("link"): r for r in rows if isinstance(r.get("link"), str)}
    states, changed = {}, False
    checked = checked or {}
    for tid, info in checked.items():
        t = next((x for x in p["tasks"] if x["id"] == tid), None)
        m = (t or {}).get("merge")
        if not t or t["lane"] != "Done" or "left" not in info:
            continue
        if not m:
            t["merge"] = {
                "state": "waiting" if info["left"] else "merged",
                **{k: info.get(k) for k in KEEP},
            }
            changed = True
        elif m.get("state") in PENDING and info["left"] == "":
            # The coordinator merged it, its pull request was merged, or it arrived another way.
            now = quality.now()
            m.update(state="merged", after=head(p, m.get("base")), date=now)
            t.setdefault("events", []).append(
                {"kind": "merged", "date": now, "link": t.get("link", "")}
            )
            changed = True
    for t in p["tasks"]:
        if not t.get("link"):
            continue
        row = links.get(t["link"])
        now = agent_state(t, row)
        states[t["id"]] = {
            "state": now,
            "status": (row or {}).get("status", ""),
            "updatedAt": (row or {}).get("updatedAt", ""),
            "title": (row or {}).get("title", ""),
            "machine": remote(t) or (row or {}).get("remoteMachine", ""),
            "activity": (row or {}).get("activity", ""),
            "helpers": helpers(row),
        }
        # A task the coordinator works on keeps its place: every coordinator turn would
        # otherwise move it, though most of them are about other work.
        if t["link"] == p.get("coordinator"):
            states[t["id"]]["coordinator"] = True
            continue
        if t.get("launch") or t["lane"] == "Done" or now == "missing":
            continue
        if now in ("working", "waiting", "starting") and t["lane"] != "In progress":
            t["lane"] = "In progress"
            changed = True
        elif (
            now in ("finished", "stopped")
            and t["lane"] == "In progress"
            and (t.get("merge") or {}).get("state") == "integrating"
        ):
            finish_merge(p, t, row, checked.get(t["id"], {}).get("said", ()))
            changed = True
        elif now in ("finished", "stopped") and t["lane"] == "In progress":
            # A step never asks the director: the coordinator checks it and the main card
            # goes to review. One that stopped early goes back to the coordinator's list.
            t["lane"] = (
                ("Done" if now == "finished" else "Backlog") if t.get("part") else "Review"
            )
            t["movedAt"] = quality.now()
            t.setdefault("events", []).append(
                {"kind": "agent " + now, "date": quality.now(), "link": t["link"]}
            )
            changed = True
    return states, changed


def _markdown():
    return MarkdownIt("commonmark", {"html": False}).enable("table")


def render(text, roots, base, image_url, labels=None):
    """Agent report as safe HTML. Only images inside trusted folders are shown."""
    md = _markdown()
    found, labels = [], {} if labels is None else labels

    def allowed(raw):
        return trusted(raw, roots, base)

    def shot(f, alt):
        if f not in found:
            found.append(f)
        src = str(escape(image_url(found.index(f))))
        labels.setdefault(f, alt)
        if f.suffix.lower() in VIDEOS:
            return (
                '<video class="reportVideo" controls muted loop playsinline preload="metadata" title="'
                + str(escape(alt))
                + '" src="'
                + src
                + '"></video>'
            )
        return (
            '<a class="reportShot" target="_blank" rel="noopener" href="'
            + src
            + '"><img loading="lazy" alt="'
            + str(escape(alt))
            + '" src="'
            + src
            + '"></a>'
        )

    def image(self, tokens, idx, options, env):
        token = tokens[idx]
        alt = token.content or "Screenshot"
        f = allowed(token.attrGet("src"))
        return (
            shot(f, alt) if f else '<span class="sub">' + str(escape(alt)) + "</span>"
        )

    md.add_render_rule("image", image)
    html = md.render(text)
    # Screenshots the agent only mentions as file paths still show as pictures.
    extra = [
        f
        for f in dict.fromkeys(allowed(raw) for raw in mentioned(text))
        if f and f not in found
    ]
    if extra:
        html += (
            '<div class="reportShots">'
            + "".join(shot(f, f.name) for f in extra)
            + "</div>"
        )
    return html, found


def stage_media(files, labels):
    """What a report shows, for the big view: type and label, in the order of the report."""
    return [
        {
            "type": "video" if f.suffix.lower() in VIDEOS else "image",
            "label": "" if labels.get(f) in (None, f.name, "Screenshot") else labels[f][:60],
        }
        for f in files
    ]


SUMMARY = (
    "Finish with a short summary for a non-programmer: what changed, how to try it, what you "
    "checked (with test counts), what you did not check, and the file paths of any screenshots."
)


def summary_message(note, checked, shots):
    lines = [
        "Review result: not approved yet. Please make these changes and check them.",
        "",
        "What should change:",
        note,
    ]
    done = [s for s, ok in checked if ok]
    if done:
        lines += [
            "",
            "Steps the reviewer ticked as working:",
            *("- " + s for s in done),
        ]
    if shots:
        lines += [
            "",
            "Reviewer screenshots (files on the PC):",
            *("- " + str(s) for s in shots),
        ]
    return "\n".join([*lines, "", SUMMARY])


# --- after a yes: the agent adds its work to the version the project folder runs --------------

BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,200}")
# Done tasks approved this recently are checked once for work that never reached the game.
RECENT = 7 * 86400


def main_branch(p):
    """The branch the project folder has checked out: what the normal launcher runs."""
    try:
        name = desk.git(Path(p["path"]), "symbolic-ref", "--short", "HEAD").strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return name if BRANCH.fullmatch(name) and ".." not in name else ""


def checkout(p, info):
    """The linked agent's branch and own checkout. The checkout counts only when T3 made it."""
    branch, tree = info.get("branch"), info.get("worktreePath")
    if not (
        isinstance(branch, str) and BRANCH.fullmatch(branch) and ".." not in branch
    ):
        branch = ""
    if not isinstance(tree, str) or not tree:
        return branch, ""
    t, project = Path(tree).resolve(), Path(p["path"]).resolve()
    trusted = t.is_relative_to((Path.home() / ".t3/worktrees").resolve()) or (
        t.is_relative_to(project) and t != project
    )
    return branch, str(t) if trusted and t.is_dir() else ""


def leftover(p, base, branch, tree):
    """What of an agent's work isn't in the main branch yet: 'commits', 'uncommitted' or ''.

    Work done straight in the project folder is already there. None when git can't tell, for
    example while the project folder has no branch checked out.
    """
    if not branch or branch == base:
        return ""
    if not base:
        return None
    try:
        ahead = desk.git(
            Path(p["path"]), "rev-list", "--count", base + ".." + branch, "--"
        ).strip()
        if ahead not in ("", "0"):
            return "commits"
        if tree and Path(tree).is_dir():
            if desk.git(Path(tree), "status", "--porcelain").strip():
                return "uncommitted"
    except (OSError, subprocess.SubprocessError):
        return None
    return ""


def dirty(tree, n=5):
    """Files the agent's copy has outside Git (the first n): to explain a failed merge."""
    try:
        lines = (
            desk.git(Path(tree), "status", "--porcelain").splitlines() if tree else []
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return [x[3:].strip()[:160] for x in lines[:n]]


def tip_of(p, branch):
    """The commit a branch points at, or ''."""
    try:
        sha = desk.git(
            Path(p["path"]), "rev-parse", "--verify", "refs/heads/" + branch
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return sha if re.fullmatch("[0-9a-f]{40,64}", sha) else ""


def contains(p, sha, base):
    """True when base already has commit sha, False when not, None when git can't tell."""
    try:
        r = subprocess.run(
            ["git", "-C", str(p["path"]), "merge-base", "--is-ancestor", sha, base],
            capture_output=True,
            timeout=10,
            creationflags=desk.FLAGS,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return {0: True, 1: False}.get(r.returncode)


def landed(p, m):
    """Did approved work reach the main branch? '' yes, 'commits' or 'uncommitted' no, None can't tell.

    The approved commit counts even after its branch was deleted. Files with uncommitted
    changes at approval must be committed or removed; scratch files made later don't count.
    """
    base, branch, tree, tip = (
        m.get("base"),
        m.get("branch"),
        m.get("worktree"),
        m.get("tip"),
    )
    if not tip:
        # Records from before Studio Desk kept the approved commit.
        return leftover(p, base, branch, tree)
    if not base:
        return None
    arrived = contains(p, tip, base)
    if not arrived:
        return None if arrived is None else "commits"
    if branch and tip_of(p, branch):
        later = leftover(p, base, branch, "")
        if later != "":
            return later
    if m.get("dirty") and tree and Path(tree).is_dir():
        if set(dirty(tree, 500)) & set(m["dirty"]):
            return "uncommitted"
    return ""


def head(p, base):
    try:
        sha = desk.git(
            Path(p["path"]), "rev-parse", "--verify", base + "^{commit}"
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return sha if re.fullmatch("[0-9a-f]{40,64}", sha) else ""


def merge_info(p, info):
    """Main branch, the agent's branch and checkout, and what is left to add, from thread show."""
    branch, tree = checkout(p, info)
    base = main_branch(p)
    left = leftover(p, base, branch, tree)
    return {
        "base": base,
        "branch": branch,
        "worktree": tree,
        "left": left,
        "before": head(p, base),
        # The approved version: its commit, and the files it still had uncommitted.
        "tip": tip_of(p, branch) if branch else "",
        "dirty": dirty(tree, 200) if left else [],
    }


KEEP = ("base", "branch", "worktree", "before", "tip", "dirty")


def integrate_message(p, base, publish):
    """What the agent does after a yes: put its work into the version the launcher runs."""
    steps = [
        (
            "Review result: approved. Now add your work to the game, so the normal launcher in "
            "the project folder runs it."
        ),
        "",
        "1. Commit all of your work on your branch with a clear message.",
        (
            f"2. Merge the latest {base} into your branch. Resolve every conflict so your work "
            "and the other changes both keep working. Never drop someone else's work."
        ),
        (
            "3. Build the game and run the checks that cover your change and the code you "
            "merged. Fix what breaks."
        ),
        (
            f"4. Merge your branch into {base} in the project folder {p['path']}, as a "
            "fast-forward or a merge commit, never a squash, so Studio Desk can see it arrived. "
            "If uncommitted changes there are in the way, or the "
            "project's rules (CLAUDE.md, AGENTS.md) say changes go through pull requests or only "
            "a coordinator merges, open a pull request instead and give its link."
        ),
        f"5. Push {base} to its remote." if publish else "5. Don't push anything.",
        (
            "6. Leave your own copy clean, so git status shows nothing: commit what belongs to "
            "the game and delete scratch files such as logs and screenshots. Studio Desk checks "
            "this to confirm your work arrived."
        ),
        "7. When your work is in the game, archive this T3 conversation with your T3 tools "
        "(organize it with action archive), so it leaves the list.",
        "If a step fails, stop and say in plain words what blocks it.",
        "",
        (
            "Finish with a short summary for a non-programmer: what is in the game now, what you "
            f"checked (with test counts), and the {base} commit from before your merge, so it "
            "can be undone."
        ),
    ]
    return "\n".join(steps)


PULL = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+")


def open_prs(row):
    """Open pull requests T3 lists for a thread, newest first."""
    return [
        x["url"]
        for x in (row or {}).get("pullRequests") or []
        if isinstance(x, dict)
        and isinstance(x.get("url"), str)
        and PULL.fullmatch(x["url"])
        and str(x.get("state", "open")).lower() in ("open", "")
    ]


def coordinator_message(p, t, merge, publish):
    """What the coordinator does after a yes: merge this task's approved work into the game."""
    agent = t.get("link", "")
    base, branch = merge["base"], merge["branch"]
    files = merge.get("dirty") or []
    lines = [
        "The creative director approved a task in Studio Desk. Please add it to the game, so "
        "the normal launcher in the project folder runs it.",
        "",
        "Task: " + t["title"] + (" (" + t["code"] + ")" if t.get("code") else ""),
        "Agent conversation: " + agent + " (thread " + desk.thread_id(agent) + ")",
        f"Branch {branch} in {merge['worktree']}, approved at commit {merge.get('tip') or 'unknown'}.",
        f"Project folder: {p['path']}, branch {base}.",
    ]
    if files:
        lines.append(
            "Not committed yet in the agent's copy: "
            + ", ".join(files[:12])
            + (f" and {len(files) - 12} more" if len(files) > 12 else "")
            + ". Commit what belongs to the game there (or ask the agent to), and delete "
            "scratch files such as logs."
        )
    lines += [
        "",
        (
            "Follow the project's rules for merging. Merge the branch itself into "
            f"{base} as a merge commit or fast-forward (no squash or rebase), resolve conflicts "
            "so other work keeps working, and run the checks that cover it."
        ),
        (
            f"Then push {base} to its remote."
            if publish
            else f"Don't push {base} yourself. If the project merges through pull requests, "
            f"use one, then update {base} in the project folder."
        ),
        (
            f"Studio Desk shows the task as in the game once Git finds the approved commit in "
            f"{base} and the listed files are committed. If you queue it behind other work, "
            "say so."
        ),
        "Tell the creative director in plain words when it's in the game and what you checked.",
        "Then archive the agent's T3 conversation with your T3 tools (action archive), so it "
        "leaves the list.",
    ]
    return "\n".join(lines)


def finish_merge(p, t, row, said=()):
    """After the agent's integration run: in the game, waiting for a pull request, or failed.

    A pull request only counts when this run produced it: it is new since the approval, or the
    agent's final message names it.
    """
    m = t["merge"]
    left = landed(p, m)
    now = quality.now()
    before = set(m.get("prs") or [])
    named = [x for x in said if PULL.fullmatch(x)]
    prs = named or [x for x in open_prs(row) if x not in before]
    if left == "":
        m.update(state="merged", after=head(p, m.get("base")), date=now)
        t["lane"] = "Done"
        event = {"kind": "merged", "before": m.get("before", ""), "after": m["after"]}
    elif prs:
        m.update(state="pr", pr=prs[0], date=now)
        t["lane"] = "Done"
        event = {"kind": "merge pr", "pr": prs[0]}
    else:
        m.update(
            state="failed",
            date=now,
            left=left or "unknown",
            files=dirty(m.get("worktree")),
        )
        t["lane"] = "Review"
        event = {"kind": "merge failed"}
    t.setdefault("events", []).append({**event, "date": now, "link": t.get("link", "")})


def report_roots(p, reviewed, home, worktree):
    """Folders whose images an agent report may show: this project only."""
    project = Path(p["path"]).resolve()
    roots = [
        project,
        Path(reviewed(p)).resolve(),
        (home / "review-images" / p["id"]).resolve(),
    ]
    if worktree:
        tree = Path(worktree).resolve()
        # The agent's own checkout counts when T3 made it, or when it is inside the project.
        if tree.is_relative_to(
            (Path.home() / ".t3/worktrees").resolve()
        ) or tree.is_relative_to(project):
            roots.append(tree)
    return roots


def attach(
    app, home, get, settings, reviewed, check, field, lock, save, guide, preview
):
    reports = {}
    sending = set()

    def lookup(p, tid):
        t = next((x for x in p["tasks"] if x["id"] == tid), None)
        check(t, "Unknown task.")
        return t

    def threads(p):
        try:
            return desk.threads(p["path"])
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def deliver(p, link, thread, message, what, busy_ok=False, coordinator=False):
        """Send to a conversation. Never call with the board lock held.

        A busy conversation gets the message as its next turn when busy_ok. Errors name the
        coordinator when it is the one addressed. Returns the run and the open pull requests
        from before the message.
        """
        who = "your coordinator" if coordinator else "the agent"
        try:
            rows = threads(p)
            row = next((r for r in rows or [] if r.get("link") == link), None)
            check(
                row is not None,
                "Your coordinator's conversation isn't in T3 anymore. Choose another one "
                "under Coordinator, then try again."
                if coordinator
                else "The agent conversation is no longer available in T3.",
            )
            check(
                busy_ok or desk.state(row) not in ("working", "waiting"),
                "The agent is still working. Wait until it finishes.",
            )
            run = row.get("latestRunId") or None
            desk.send(p["path"], thread, message)
            return run, open_prs(row)
        except subprocess.TimeoutExpired:
            abort(
                400,
                description=f"Couldn't confirm that {who} got {what}. Check "
                + ("the coordinator chat" if coordinator else "its conversation in T3")
                + " before sending again.",
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            abort(400, description=f"Couldn't reach {who}. Check that T3 is running.")

    def look(p, thread):
        """Where the agent works and what of its work isn't in the game yet."""
        try:
            return merge_info(p, desk.show(p["path"], thread, 1)["thread"])
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            abort(
                400, description="Couldn't reach the agent. Check that T3 is running."
            )

    def merger(p, t):
        """Who adds approved work to the game: the project's coordinator, else the task's agent."""
        coord = p.get("coordinator", "")
        return coord if desk.thread_id(coord) and coord != t.get("link") else ""

    def add_to_game(p, t, link, thread, merge, what):
        """Ask the coordinator, or else the agent itself, to merge. Outside the lock.

        Returns (coordinator link or '', run, open pull requests before).
        """
        check(
            merge["left"] is not None and merge["base"],
            "Studio Desk can't tell whether this work is in the game: the project folder "
            "isn't on a branch. Check out its main branch, then try again.",
        )
        publish = settings(p).get("publish") is True
        via = merger(p, t)
        if via:
            # The coordinator may be busy; the agent must have finished, so nothing changes
            # under the merge.
            rows = threads(p) or []
            agent = next((r for r in rows if r.get("link") == link), None)
            boss = next((r for r in rows if r.get("link") == via), None)
            check(
                boss is not None and not boss.get("settled"),
                "Your coordinator's conversation isn't in T3 anymore. Choose another one "
                "under Coordinator, then try again.",
            )
            check(
                desk.state(agent or {}) not in ("working", "waiting"),
                "The agent is still working. Wait until it finishes.",
            )
            run, prs = deliver(
                p,
                via,
                desk.thread_id(via),
                coordinator_message(p, t, merge, publish),
                what,
                busy_ok=True,
                coordinator=True,
            )
            return via, run, prs
        run, prs = deliver(
            p, link, thread, integrate_message(p, merge["base"], publish), what
        )
        return "", run, prs

    def hand_over(p, t, via, merge):
        """Record that the coordinator merges this task's work. Call with the lock held.

        The task is Done: you approved it. Git confirms when its work reaches the game.
        """
        now = quality.now()
        t["merge"] = {
            "state": "coordinator",
            **{k: merge.get(k) for k in KEEP},
            "by": via,
            "date": now,
        }
        t["lane"] = "Done"
        t.setdefault("events", []).append(
            {"kind": "integrate", "by": "coordinator", "date": now, "link": via}
        )

    def start_merge(p, t, link, merge, run, prs):
        """Record that the agent is adding its work to the game. Call with the lock held.

        Pull requests that already exist are kept, so only a new one counts as the result.
        """
        now = quality.now()
        t["merge"] = {
            "state": "integrating",
            **{k: merge.get(k) for k in KEEP},
            "prs": prs,
            "date": now,
        }
        t["lane"] = "In progress"
        t.setdefault("events", []).append(
            {"kind": "integrate", "date": now, "link": link, "run": run}
        )

    @app.get("/api/<pid>/report/<tid>")
    def agent_report(pid, tid):
        p = get(pid)
        with lock:
            t = lookup(p, tid)
            link = t.get("link", "")
        thread = desk.thread_id(link)
        if not thread:
            return jsonify(available=False, linked=False)
        lead = (p.get("leads") or {}).get(link)
        if lead:
            # A lead on another machine: its latest message as the coordinator reported it.
            labels = {}
            html, images = render(
                lead.get("message", "")[:60000],
                report_roots(p, reviewed, home, ""),
                p["path"],
                lambda n: "/api/" + pid + "/report/" + tid + "/image/" + str(n),
                labels,
            )
            reports[pid, tid] = images
            return jsonify(
                available=True,
                linked=True,
                link=link,
                machine=lead.get("machine", ""),
                state={
                    "working": "working",
                    "waiting": "waiting",
                    "finished": "finished",
                    "stopped": "stopped",
                }.get(lead.get("state"), "unknown"),
                updatedAt=lead.get("updatedAt", ""),
                html=html,
                media=stage_media(images, labels),
                empty=not lead.get("message"),
                changes=[],
            )
        try:
            data = desk.show(p["path"], thread, 6)
        except (OSError, ValueError, subprocess.SubprocessError):
            return jsonify(
                available=False,
                linked=True,
                link=link,
                error="Couldn't read the agent conversation. Check that T3 is running.",
            )
        info = data["thread"]
        said = [
            m["text"]
            for m in data.get("messages") or []
            if isinstance(m, dict)
            and m.get("role") == "assistant"
            and isinstance(m.get("text"), str)
            and m["text"].strip()
        ]
        worktree = (
            info.get("worktreePath")
            if isinstance(info.get("worktreePath"), str)
            else ""
        )
        roots = report_roots(p, reviewed, home, worktree)
        labels = {}
        html, images = render(
            said[-1][:60000] if said else "",
            roots,
            # Relative paths are read from the agent's checkout when it is trusted.
            roots[3] if len(roots) > 3 else p["path"],
            lambda n: "/api/" + pid + "/report/" + tid + "/image/" + str(n),
            labels,
        )
        reports[pid, tid] = images
        changes = [
            {"url": x["url"], "number": x.get("number"), "state": x.get("state", "")}
            for x in info.get("pullRequests") or []
            if isinstance(x, dict)
            and isinstance(x.get("url"), str)
            and x["url"].startswith("https://github.com/")
        ]
        merge = merge_info(p, info)
        extra = {}
        with lock:
            t = lookup(p, tid)
            m = t.get("merge") or {}
            # Work that reached the game, through the coordinator or another way, stops showing
            # as missing.
            if m.get("state") in PENDING and t["lane"] == "Done" and landed(p, m) == "":
                m.update(
                    state="merged", after=head(p, merge["base"]), date=quality.now()
                )
                p["rev"] += 1
                save()
                extra = {"tasks": p["tasks"], "rev": p["rev"]}
        return jsonify(
            merge={k: merge[k] for k in ("base", "branch", "left")},
            **extra,
            available=True,
            linked=True,
            link=link,
            state=agent_state(t, info),
            status=info.get("status", ""),
            updatedAt=info.get("updatedAt", ""),
            html=html,
            media=stage_media(images, labels),
            empty=not said,
            changes=changes[:6],
        )

    @app.get("/api/<pid>/report/<tid>/image/<int:n>")
    def report_image(pid, tid, n):
        get(pid)
        files = reports.get((pid, tid), [])
        if n >= len(files) or not files[n].is_file():
            abort(404)
        return send_file(files[n], conditional=True)

    @app.post("/api/<pid>/link/<tid>")
    def link_agent(pid, tid):
        p = get(pid)
        link = field(request.get_json(), "link", 1500)
        rows = threads(p) if link else []
        check(rows is not None, "Open this project in T3 first.")
        with lock:
            t = lookup(p, tid)
            check(not t.get("launch"), "Wait for the current agent start.")
            if link:
                check(
                    any(r.get("link") == link for r in rows),
                    "Choose an agent conversation from this project.",
                )
                check(
                    not any(x.get("link") == link and x is not t for x in p["tasks"]),
                    "That conversation already belongs to another task.",
                )
                if t.get("link") != link:
                    t.pop("merge", None)
                t["link"] = link
                t.setdefault("events", []).append(
                    {"kind": "linked", "date": quality.now(), "link": link}
                )
                reconcile(p, rows)
            else:
                check(t.get("link"), "No agent linked.")
                t.setdefault("events", []).append(
                    {"kind": "unlinked", "date": quality.now(), "link": t.pop("link")}
                )
            p["rev"] += 1
            save()
            return jsonify(tasks=p["tasks"], rev=p["rev"])

    @app.post("/api/<pid>/decide/<tid>")
    def decide(pid, tid):
        d = request.get_json()
        p = get(pid)
        answer = field(d, "answer")
        note = field(d, "note", 4000)
        send_it = d.get("send") is True
        # A yes can also ask the agent to add its work to the game.
        integrate = answer == "yes" and d.get("integrate") is True
        if answer == "undo":
            # Undo a yes from the last few minutes.
            with lock:
                t = lookup(p, tid)
                last = (t.get("events") or [{}])[-1]
                check(
                    last.get("kind") == "approved"
                    and last.get("from")
                    and _age(last.get("date")) < 900,
                    "Nothing to undo.",
                )
                t["events"].pop()
                t["lane"] = last["from"]
                p["rev"] += 1
                save()
                return jsonify(tasks=p["tasks"], rev=p["rev"])
        check(answer in ("yes", "no"), "Choose yes or no.")
        check(answer == "yes" or note, "Say what should change.")
        check(
            not (send_it or integrate) or not request.environ.get("desk.mobile"),
            "Send it from your PC.",
        )
        checked = d.get("checked", [])
        check(
            isinstance(checked, list) and all(isinstance(x, bool) for x in checked),
            "Invalid checklist.",
        )
        with lock:
            t = lookup(p, tid)
            check(not t.get("launch"), "Wait for the current agent start.")
            check(t["lane"] != "Done" or answer == "no", "This task is already done.")
            check(tid not in sending, "Already sending this review.")
            steps = guide(t, settings(p))[2]
            link = t.get("link", "")
            thread = desk.thread_id(link)
            check(
                not (send_it or integrate) or thread,
                "No agent conversation is linked to this task.",
            )
            # A laptop task links a helper on this PC; notes for the real agent can't go through it.
            check(
                not (send_it or integrate) or not remote(t),
                "This agent runs on another computer. Answer it there, or start a new agent.",
            )
            shot = None
            if d.get("photo") and answer == "no":
                try:
                    blob = base64.b64decode(field(d, "photo", 245000), validate=True)
                    with Image.open(io.BytesIO(blob)) as img:
                        check(
                            img.width * img.height <= 4_000_000, "Use a smaller image."
                        )
                        out = io.BytesIO()
                        ImageOps.exif_transpose(img).convert("RGB").save(
                            out, "JPEG", quality=90
                        )
                except (ValueError, OSError, Image.DecompressionBombError):
                    abort(400, description="Invalid screenshot.")
                name = quality.digest(out.getvalue())
                folder = home / "review-images" / pid
                folder.mkdir(parents=True, exist_ok=True)
                shot = folder / (name + ".jpg")
                shot.write_bytes(out.getvalue())
            if send_it or integrate:
                sending.add(tid)
            # Saying no to work the coordinator was asked to merge: it must hold off.
            hold = (t.get("merge") or {}).get("by", "") if answer == "no" else ""
            if (t.get("merge") or {}).get("state") != "coordinator":
                hold = ""
        run = merge = None
        prs, via, warning = [], "", ""
        # Never hold the board lock while T3 is busy.
        try:
            if hold:
                try:
                    deliver(
                        p,
                        hold,
                        desk.thread_id(hold),
                        "Don't merge the task \""
                        + t["title"]
                        + '" yet: the creative director '
                        "asked for changes. Studio Desk sends a new request once it is approved "
                        "again.",
                        "the change of plan",
                        busy_ok=True,
                        coordinator=True,
                    )
                except HTTPException as e:
                    warning = "Tell your coordinator not to merge it: " + str(
                        e.description
                    )
            if send_it:
                pairs = list(zip(steps, checked + [False] * len(steps)))
                run, _ = deliver(
                    p,
                    link,
                    thread,
                    summary_message(note, pairs, [shot] if shot else []),
                    "your notes",
                )
            elif integrate:
                merge = look(p, thread)
                # Nothing to add when the work is already in the game.
                if merge["left"] == "":
                    merge = None
                else:
                    via, run, prs = add_to_game(
                        p, t, link, thread, merge, "the approval"
                    )
        finally:
            with lock:
                sending.discard(tid)
        with lock:
            t = lookup(p, tid)
            event = {
                "kind": "approved" if answer == "yes" else "changes",
                "date": quality.now(),
            }
            if note:
                event["note"] = note
            if shot:
                event["shots"] = [{"id": shot.stem, "label": "Reviewer screenshot"}]
            if answer == "yes":
                event["from"] = t["lane"]
                t["lane"] = "Done"
                if merge:
                    event["integrate"] = True
            elif send_it:
                event.update(sent=True, link=link, run=run)
                t["lane"] = "In progress"
            else:
                event["sent"] = False
                t["lane"] = "Backlog"
            if checked:
                event["checked"] = checked[: len(steps)]
            t.setdefault("events", []).append(event)
            if merge and via:
                hand_over(p, t, via, merge)
            elif merge:
                start_merge(p, t, link, merge, run, prs)
            else:
                if hold:
                    t["events"].append(
                        {"kind": "merge held", "date": quality.now(), "link": hold}
                    )
                # A new round: an old merge result says nothing about the next approval.
                t.pop("merge", None)
            p["rev"] += 1
            save()
            # A sent "No" retires the registered build, so the page learns what is playable now.
            return jsonify(
                tasks=p["tasks"], rev=p["rev"], preview=preview(p, t), notice=warning
            )

    @app.post("/api/<pid>/integrate/<tid>")
    def integrate(pid, tid):
        """Add an approved task's work to the game, or try again after a failed attempt."""
        p = get(pid)
        check(not request.environ.get("desk.mobile"), "Do this on your PC.")
        with lock:
            t = lookup(p, tid)
            check(not t.get("launch"), "Wait for the current agent start.")
            state = (t.get("merge") or {}).get("state")
            failed = state == "failed"
            check(t["lane"] == "Done" or failed, "Approve the task first.")
            check(state != "integrating", "The agent is already adding it to the game.")
            # A second request to the coordinator only when you ask for it again.
            check(
                state != "coordinator" or request.get_json().get("again") is True,
                "Your coordinator already has it.",
            )
            link = t.get("link", "")
            thread = desk.thread_id(link)
            check(thread, "No agent conversation is linked to this task.")
            check(
                not remote(t),
                "This agent runs on another computer. Add its work to the game there.",
            )
            check(tid not in sending, "Already sending to this agent.")
            sending.add(tid)
        run, prs, via = None, [], ""
        try:
            merge = look(p, thread)
            if merge["left"] != "":
                via, run, prs = add_to_game(p, t, link, thread, merge, "the request")
        finally:
            with lock:
                sending.discard(tid)
        with lock:
            t = lookup(p, tid)
            if merge["left"] == "":
                now = quality.now()
                t["merge"] = {
                    **(t.get("merge") or {}),
                    "state": "merged",
                    "after": head(p, merge["base"]),
                    "date": now,
                }
                t["lane"] = "Done"
                t.setdefault("events", []).append(
                    {"kind": "merged", "date": now, "link": link}
                )
            elif via:
                hand_over(p, t, via, merge)
            else:
                start_merge(p, t, link, merge, run, prs)
            p["rev"] += 1
            save()
            return jsonify(tasks=p["tasks"], rev=p["rev"])
