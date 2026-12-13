"""Local T3 adapter and repository file discovery. Never put task text on a shell command line."""

import json
import re
import shutil
import subprocess
from pathlib import Path

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LINK = "https://app.t3.codes/threads/"
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")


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
        input=brief.encode("utf8"),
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
