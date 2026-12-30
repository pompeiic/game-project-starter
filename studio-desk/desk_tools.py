"""Local T3 adapter and repository file discovery. Never put task text on a shell command line."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import unquote

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LINK = "https://app.t3.codes/threads/"
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
# Thread ids reach the t3.cmd command line, so only plain characters are allowed.
THREAD = re.compile(r"[A-Za-z0-9][A-Za-z0-9:._-]{0,160}")
ACTIVE = {"preparing", "queued", "starting", "running"}
STOPPED = {"interrupted", "failed", "cancelled", "rolled_back"}


def thread_id(link):
    """Thread id from a T3 link, or an empty string."""
    if not isinstance(link, str) or not link.startswith(LINK):
        return ""
    tid = unquote(link[len(LINK) :].rstrip("/").rsplit("/", 1)[-1])
    return tid if THREAD.fullmatch(tid) else ""


def holds(task):
    """Background work that keeps an agent busy after its turn, as T3 counts it.

    Awaited work, helper threads and background agents count. Leftover shells, monitors and
    pull request watches don't: the agent is finished while they run.
    """
    if not isinstance(task, dict) or watch(task):
        return False
    return task.get("awaited") is True or task.get("kind") in (
        "subagent",
        "background_task",
    )


def watch(task):
    return isinstance(task, dict) and str(task.get("taskId", "")).startswith(
        "pull-request-watch:"
    )


def state(row):
    """What the agent is doing: working, waiting (asks you something), finished, stopped or unknown.

    Only an open request (pendingRequestCount, from thread show) means the agent waits for you.
    T3's own "waiting" status means background work still holds the run, so the agent is busy,
    unless that work is only watching its pull request.
    """
    status = row.get("status")
    pending = row.get("pendingBackgroundTasks") or []
    if row.get("pendingRequestCount"):
        return "waiting"
    if status == "waiting":
        return "finished" if pending and all(watch(x) for x in pending) else "working"
    if status in ACTIVE or row.get("activeRunId"):
        return "working"
    if status in STOPPED:
        return "stopped"
    if row.get("blockedOnThreadWait") or any(holds(x) for x in pending):
        return "working"
    if status in ("completed", "idle") or row.get("settled"):
        return "finished"
    return "unknown"


def git(root, *args):
    return subprocess.check_output(
        ["git", "-C", str(root), *args],
        stderr=subprocess.DEVNULL,
        timeout=10,
        creationflags=FLAGS,
    ).decode("utf8", "replace")


def tracked(root):
    try:
        if Path(git(root, "rev-parse", "--show-toplevel").strip()).resolve() != root:
            return set()
        names = git(
            root, "ls-files", "-z", "--", "*.md", "*.png", "*.jpeg", "*.jpg", "*.webp"
        )
        return {
            x
            for x in names.split("\0")
            if x
            and all(
                part
                not in (".git", "node_modules", ".venv", "Intermediate", "Binaries")
                for part in Path(x).parts
            )
        }
    except (OSError, subprocess.SubprocessError):
        return set()


def safe(root, name):
    f = root / name
    return f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root)


def extras(root, draft, docs, images):
    """Include tracked guides, content references, and unmerged additions with explicit provenance."""
    main = tracked(root)
    existing = set(docs) | set(images)
    review = set()
    for source, names in [
        (root, main - existing),
        (draft, tracked(draft) - main - existing if root != draft else set()),
    ]:
        for name in sorted(names):
            try:
                if not safe(source, name):
                    continue
                f = source / name
                if f.suffix.lower() == ".md":
                    if f.stat().st_size > 5_000_000:
                        continue
                    docs[name] = f.read_text("utf-8-sig", errors="replace")
                else:
                    images.append(name)
                if source != root:
                    review.add(name)
            except OSError:
                continue
    return review


def cli():
    return shutil.which("t3.cmd") or shutil.which("t3")


def threads(path):
    command = cli()
    if not command:
        raise ValueError("T3 CLI unavailable")
    result = subprocess.run(
        [command, "thread", "list", "--json"],
        cwd=path,
        capture_output=True,
        timeout=12,
        creationflags=FLAGS,
        check=True,
    )
    rows = json.loads(result.stdout)
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("No T3 project")
    return rows


def show(path, tid, count=4):
    """A thread's state and latest messages. Read-only."""
    command = cli()
    if not command or not THREAD.fullmatch(tid or ""):
        raise ValueError("T3 thread unavailable")
    result = subprocess.run(
        [command, "thread", "show", "--json", "--messages", str(int(count)), tid],
        cwd=path,
        capture_output=True,
        timeout=15,
        creationflags=FLAGS,
        check=True,
    )
    data = json.loads(result.stdout)
    if not isinstance(data, dict) or not isinstance(data.get("thread"), dict):
        raise ValueError("No T3 thread")
    return data


# Set by studio.py: speaks to a working agent right away. Returns False when nothing was sent.
speak = None


def send(path, tid, message):
    """Send to an existing thread: right away if possible, else queued. The text travels on stdin."""
    if speak and THREAD.fullmatch(tid or ""):
        try:
            if speak(tid, message):
                return
        except Exception:
            # It may have arrived. The callers treat this like a lost answer of the CLI.
            raise subprocess.TimeoutExpired("T3", 20) from None
    command = cli()
    if not command or not THREAD.fullmatch(tid or ""):
        raise ValueError("T3 thread unavailable")
    subprocess.run(
        [command, "thread", "send", "--json", tid, "-"],
        cwd=path,
        input=message.encode("utf8"),
        capture_output=True,
        timeout=60,
        creationflags=FLAGS,
        check=True,
    )


def models(rows):
    pairs = []
    for row in rows:
        pair = [row.get("providerInstanceId"), row.get("model")]
        if (
            all(isinstance(v, str) and TOKEN.fullmatch(v) for v in pair)
            and pair not in pairs
        ):
            pairs.append(pair)
    return pairs


def base(path):
    try:
        default = git(
            path, "symbolic-ref", "--short", "refs/remotes/origin/HEAD"
        ).strip()
    except (OSError, subprocess.SubprocessError):
        default = ""
    for ref in dict.fromkeys([default, "origin/main", "HEAD"]):
        if not ref or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", ref):
            continue
        try:
            sha = git(path, "rev-parse", "--verify", ref + "^{commit}").strip()
            if re.fullmatch("[a-f0-9]{40,64}", sha):
                return {"ref": ref, "sha": sha}
        except (OSError, subprocess.SubprocessError):
            pass
    return None


def advice(model):
    """Set by studio.py: lines for the habits of the chosen model."""
    return ""


def start(path, brief, model, sha, label):
    command = cli()
    if not command or not re.fullmatch("Desk-[A-Za-z0-9-]{1,48}-[a-f0-9]{12}", label):
        raise ValueError("Invalid launch configuration")
    args = [command, "thread", "start", "--json", "--title", label]
    if model:
        if len(model) != 2 or not all(
            isinstance(v, str) and TOKEN.fullmatch(v) for v in model
        ):
            raise ValueError("Invalid model")
        args.extend(["--provider", model[0], "--model", model[1]])
    if sha:
        if not re.fullmatch("[a-f0-9]{40,64}", sha):
            raise ValueError("Invalid revision")
        args.extend(["--worktree", sha, "--branch", "desk/" + label.lower()])
    # The Windows t3.cmd launcher expands its arguments. Only fixed flags and strict tokens are allowed.
    result = subprocess.run(
        [*args, ".", "-"],
        cwd=path,
        input=(brief + advice(model)).encode("utf8"),
        timeout=75,
        capture_output=True,
        creationflags=FLAGS,
        check=False,
    )
    try:
        data = json.loads(result.stdout)
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    link = data.get("link")
    if isinstance(link, str) and link.startswith(LINK):
        return link
    for row in threads(path):
        if (
            row.get("title") == label
            or (data.get("threadId") and row.get("threadId") == data["threadId"])
        ) and str(row.get("link")).startswith(LINK):
            return row["link"]
    raise ValueError("Unconfirmed launch")
