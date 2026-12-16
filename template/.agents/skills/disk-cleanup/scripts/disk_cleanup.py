"""Free disk space in a game project: old agent workspaces, autosaves, staged and old builds.

Dry run by default; --apply deletes. Safe rules:
- A workspace (git worktree) under one of the worktree roots goes only when its work is in the
  main branch, it has no uncommitted or untracked files and nobody touched it for `worktreeDays`.
  Workspaces that are merged but still have files, unmerged ones idle for `staleDays` and
  folders in a worktree root that git no longer knows are only listed under "needs a look".
- Folder rules delete the entries directly inside a folder whose newest file is older than
  `days`; with "each": "file" they delete single old files anywhere below it instead.
- Build rules keep the newest `keep` entries and delete older ones (never one changed
  in the last day).
- Linked folders (junctions, symlinks, such as Content/ThirdParty pointing at the real art
  packs) are unhooked, never followed, so what they point to is never touched.

Settings: disk-cleanup.json in the project root (all keys optional, see DEFAULTS).
The report goes to %LOCALAPPDATA%/GameCleanup/<project>.json, where Studio Desk shows it.
"""

import argparse
import datetime
import hashlib
import json
import os
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

DEFAULTS = {
    "worktreeDays": 3,
    "staleDays": 14,
    "worktreeRoots": [".claude/worktrees", ".codex/worktrees", "~/.t3/worktrees"],
    "folders": [
        {"path": "Saved/Autosaves", "days": 1, "each": "file"},
        {"path": "Saved/StagedBuilds", "days": 1},
        {"path": "Saved/Screenshots", "days": 30, "each": "file"},
        {"path": "Saved/Crashes", "days": 14},
        {"path": "Saved/Logs", "days": 14, "each": "file"},
    ],
    "builds": [],
}
DAY = 86400
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def git(cwd, *args):
    r = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        timeout=120,
        creationflags=FLAGS,
        check=False,
    )
    return r.returncode, r.stdout.decode("utf8", "replace").strip()


def is_link(path):
    """Symlink or junction (any reparse point), on every Python version."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    reparse = getattr(info, "st_file_attributes", 0) & getattr(
        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400
    )
    return bool(reparse) or stat.S_ISLNK(info.st_mode)


def newest(path):
    """Newest modification time of a file or folder, without following links."""
    try:
        last = os.lstat(path).st_mtime
    except OSError:
        return 0
    if is_link(path) or not os.path.isdir(path):
        return last
    stack = [path]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for e in entries:
            try:
                last = max(last, e.stat(follow_symlinks=False).st_mtime)
                if e.is_dir(follow_symlinks=False) and not is_link(e.path):
                    stack.append(e.path)
            except OSError:
                continue
    return last


def size_of(path):
    if is_link(path):
        return 0
    if not os.path.isdir(path):
        try:
            return os.lstat(path).st_size
        except OSError:
            return 0
    total, stack = 0, [path]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for e in entries:
            try:
                if is_link(e.path):
                    continue
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                else:
                    total += e.stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return total


def delete(path):
    """Delete a file or folder; links inside are removed as links, never followed."""
    if is_link(path):
        os.rmdir(path) if os.path.isdir(path) else os.unlink(path)
        return
    if not os.path.isdir(path):
        os.chmod(path, stat.S_IWRITE)
        os.unlink(path)
        return
    for e in list(os.scandir(path)):
        delete(e.path)
    os.chmod(path, stat.S_IWRITE)
    os.rmdir(path)


def settings(root):
    config = dict(DEFAULTS)
    try:
        config.update(json.loads((root / "disk-cleanup.json").read_text("utf8")))
    except FileNotFoundError:
        pass
    return config


def resolve(root, text):
    path = Path(os.path.expandvars(os.path.expanduser(text)))
    return (path if path.is_absolute() else root / path).resolve()


def worktrees(root):
    code, out = git(root, "worktree", "list", "--porcelain")
    trees, path, branch = [], None, ""
    for line in (out.splitlines() if code == 0 else []) + [""]:
        if line.startswith("worktree "):
            path, branch = Path(line[9:]).resolve(), ""
        elif line.startswith("branch refs/heads/"):
            branch = line[18:]
        elif not line and path:
            trees.append((path, branch))
            path = None
    return trees


def main_refs(root, config):
    """The project's main branch, local and remote; never whatever branch is checked out."""
    names = [config["mainBranch"]] if config.get("mainBranch") else []
    code, head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if code == 0 and head.startswith("origin/"):
        names.append(head[7:])
    names += ["main", "master"]
    for name in names:
        refs = [
            r
            for r in (name, "origin/" + name)
            if git(root, "rev-parse", "--verify", "--quiet", r + "^{commit}")[0] == 0
        ]
        if refs:
            return refs
    return []


def merged(root, tree, branch, bases):
    ref = branch or git(tree, "rev-parse", "HEAD")[1]
    if not ref:
        return False
    for base in bases:
        code, _ = git(root, "merge-base", "--is-ancestor", ref, base)
        if code == 0:
            return True
        # Squash-merged branches: nothing left that main doesn't already have.
        code, out = git(root, "cherry", base, ref)
        if (
            code == 0
            and out != ""
            and all(line.startswith("-") for line in out.splitlines())
        ):
            return True
    return False


def clean_worktrees(root, config, apply, report):
    roots = [resolve(root, r) for r in config["worktreeRoots"]]
    base = main_refs(root, config)
    if not base:
        report["needsLook"].append(
            {"path": str(root), "why": "no main branch found; workspaces were left alone"}
        )
        return
    now = time.time()
    known = set()
    for tree, branch in worktrees(root):
        known.add(tree)
        if tree == root.resolve() or not any(tree.is_relative_to(r) for r in roots):
            continue
        if not tree.is_dir():
            continue
        idle = (now - newest_git(tree)) / DAY
        is_merged = merged(root, tree, branch, base)
        dirty = git(tree, "status", "--porcelain")[1] != ""
        name = str(tree)
        if is_merged and not dirty and idle >= config["worktreeDays"]:
            size = size_of(tree)
            if apply:
                problem = remove_worktree(root, tree, branch)
                if problem:
                    report["needsLook"].append({"path": name, "why": problem})
                    continue
            report["removed"].append({"path": name, "kind": "workspace", "bytes": size})
            report["freed"] += size
        elif is_merged and dirty and idle >= config["worktreeDays"]:
            report["needsLook"].append(
                {
                    "path": name,
                    "why": "work is merged, but it still has uncommitted files",
                    "bytes": size_of(tree),
                }
            )
        elif not is_merged and idle >= config["staleDays"]:
            report["needsLook"].append(
                {
                    "path": name,
                    "why": "not merged and untouched for %d days" % idle,
                    "bytes": size_of(tree),
                }
            )
    for r in roots:
        # A shared root (~/.t3/worktrees) keeps each project's workspaces in a folder of its name.
        own = r if r.is_relative_to(root.resolve()) else r / root.name
        if not own.is_dir():
            continue
        for child in own.iterdir():
            if (
                child.is_dir()
                and not child.name.startswith(("_", "."))
                and child.resolve() not in known
            ):
                report["needsLook"].append(
                    {
                        "path": str(child),
                        "why": "left behind: git no longer knows this workspace",
                        "bytes": size_of(child),
                    }
                )
    if apply:
        git(root, "worktree", "prune")


def newest_git(tree):
    code, gitdir = git(tree, "rev-parse", "--absolute-git-dir")
    stamps = [Path(gitdir, n) for n in ("index", "HEAD")] if code == 0 else []
    last = max([s.stat().st_mtime for s in stamps if s.exists()] or [0])
    when = git(tree, "log", "-1", "--format=%ct")[1]
    return max(last, int(when) if when.isdigit() else 0)


def remove_worktree(root, tree, branch):
    """Unhook links, remove the worktree, delete its merged branch. '' or the problem."""
    links, stack = [], [str(tree)]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for e in entries:
            if is_link(e.path):
                links.append((e.path, os.readlink(e.path)))
            elif e.is_dir(follow_symlinks=False) and e.name != ".git":
                stack.append(e.path)
    for link, _ in links:
        try:
            os.rmdir(link) if os.path.isdir(link) else os.unlink(link)
        except OSError as e:
            return "couldn't unhook %s (%s)" % (link, e.strerror)
    code, out = git(root, "worktree", "remove", "--force", str(tree))
    if code:
        for link, target in links:
            subprocess.run(
                ["cmd", "/c", "mklink", "/J", link, target],
                capture_output=True,
                creationflags=FLAGS,
                check=False,
            )
        return out[:200] or "git refused"
    if tree.exists():
        delete(str(tree))
    if branch:
        # Its work is in main (checked before), also when it was squash-merged.
        git(root, "branch", "-D", branch)
    return ""


def clean_folders(root, config, apply, report):
    now = time.time()
    for rule in config["folders"]:
        folder = resolve(root, rule["path"])
        if (
            not folder.is_dir()
            or is_link(folder)
            or not folder.is_relative_to(root.resolve())
        ):
            continue
        if rule.get("each") == "file":
            old = [p for p in old_files(folder, now - rule["days"] * DAY)]
            size = sum(s for _, s in old)
            if not old:
                continue
            for path, _ in old:
                if apply:
                    try:
                        delete(path)
                    except OSError:
                        size -= os.path.getsize(path) if os.path.exists(path) else 0
            report["removed"].append(
                {"path": str(folder), "kind": "%d old files" % len(old), "bytes": size}
            )
            report["freed"] += size
            continue
        count = total = 0
        for e in os.scandir(folder):
            if now - newest(e.path) < rule["days"] * DAY:
                continue
            size = size_of(e.path)
            if apply:
                try:
                    delete(e.path)
                except OSError as err:
                    report["needsLook"].append(
                        {"path": e.path, "why": "couldn't delete (%s)" % err.strerror}
                    )
                    continue
            count, total = count + 1, total + size
        if count:
            report["removed"].append(
                {"path": str(folder), "kind": "%d old entries" % count, "bytes": total}
            )
            report["freed"] += total


def old_files(folder, before):
    """(path, size) of files below folder last changed before `before`; links aren't followed."""
    out, stack = [], [str(folder)]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for e in entries:
            try:
                if is_link(e.path):
                    continue
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                    continue
                info = e.stat(follow_symlinks=False)
                if info.st_mtime < before:
                    out.append((e.path, info.st_size))
            except OSError:
                continue
    return out


def clean_builds(root, config, apply, report):
    now = time.time()
    for rule in config["builds"]:
        folder = resolve(root, rule["path"])
        if not folder.is_dir() or is_link(folder):
            continue
        entries = sorted(os.scandir(folder), key=lambda e: newest(e.path), reverse=True)
        for e in entries[max(1, int(rule.get("keep", 2))) :]:
            if now - newest(e.path) < DAY:
                continue
            size = size_of(e.path)
            if apply:
                try:
                    delete(e.path)
                except OSError as err:
                    report["needsLook"].append(
                        {"path": e.path, "why": "couldn't delete (%s)" % err.strerror}
                    )
                    continue
            report["removed"].append(
                {"path": e.path, "kind": "old build", "bytes": size}
            )
            report["freed"] += size


def report_path(root):
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "GameCleanup"
    key = hashlib.sha1(str(root.resolve()).lower().encode()).hexdigest()[:8]
    return base / ("%s-%s.json" % (root.name, key))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "project", nargs="?", default=".", help="project root (default: current folder)"
    )
    ap.add_argument(
        "--apply", action="store_true", help="delete; without it only report"
    )
    args = ap.parse_args(argv)
    root = Path(args.project).resolve()
    if not (root / ".git").exists():
        sys.exit("Not a project root with git: %s" % root)
    config = settings(root)
    report = {
        "project": str(root),
        "machine": socket.gethostname(),
        "date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "applied": args.apply,
        "removed": [],
        "needsLook": [],
        "freed": 0,
    }
    clean_worktrees(root, config, args.apply, report)
    clean_folders(root, config, args.apply, report)
    clean_builds(root, config, args.apply, report)
    out = report_path(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.apply:
        out.write_text(json.dumps(report, indent=1), "utf8")
    verb = "Freed" if args.apply else "Would free"
    print(
        "%s %.1f GB in %d items."
        % (verb, report["freed"] / 1e9, len(report["removed"]))
    )
    for item in report["removed"]:
        print("  - %s  %.2f GB" % (item["path"], item["bytes"] / 1e9))
    if report["needsLook"]:
        print("Needs a look (not deleted):")
        for item in report["needsLook"]:
            print("  - %s: %s" % (item["path"], item["why"]))


if __name__ == "__main__":
    main()
