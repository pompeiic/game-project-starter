"""Free disk space: remove agent workspaces whose work is in the game, and archive their chats.

A workspace (git worktree) is removed only when T3 made it (it lives under ~/.t3/worktrees), its
branch is fully merged into the project's main branch, it has no uncommitted or untracked files
and nothing in it changed for `cleanupDays` days (sources.json, default 3, 0 turns it off).
Linked folders inside it (for example Content/ThirdParty junctions to the real art packs) are
unhooked first, so removing the workspace never touches what they point to.

T3's command line can't archive conversations. Finished agent chats (whoever started them, on any
machine) are therefore listed for the project's coordinator, which archives them with its T3
tools; each chat is asked for once. The coordinator and the chats named in `keepChats`
(sources.json, titles or links) are never listed.
"""

import os
import subprocess
import threading
import time
from pathlib import Path

import board
import desk_tools as desk

T3_ROOT = Path.home() / ".t3" / "worktrees"
DAYS = 3
_running = threading.Lock()


def _git(cwd, *args):
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        timeout=60,
        creationflags=desk.FLAGS,
    )


def worktrees(p):
    """(path, branch) of every git worktree T3 made for this project."""
    r = _git(p["path"], "worktree", "list", "--porcelain")
    if r.returncode:
        return []
    out, path, branch = [], None, ""
    root, project = T3_ROOT.resolve(), Path(p["path"]).resolve()
    for line in r.stdout.decode("utf8", "replace").splitlines() + [""]:
        if line.startswith("worktree "):
            path, branch = Path(line[9:].strip()), ""
        elif line.startswith("branch refs/heads/"):
            branch = line[18:].strip()
        elif not line and path:
            tree = path.resolve()
            if tree != project and tree.is_relative_to(root) and tree.is_dir():
                out.append((tree, branch))
            path = None
    return out


def links_and_size(tree):
    """Linked folders inside a workspace (never followed) and the bytes of its own files."""
    links, size, stack = [], 0, [str(tree)]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for e in entries:
            try:
                if e.is_symlink() or os.path.isjunction(e.path):
                    links.append(e.path)
                elif e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                else:
                    size += e.stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return links, size


def check(p, tree, branch, base, days):
    """'' when the workspace may go, else the reason it stays."""
    if not base:
        return "the project folder isn't on a branch"
    if branch:
        if board.leftover(p, base, branch, "") != "":
            return "its branch isn't merged"
    else:
        head = _git(tree, "rev-parse", "HEAD").stdout.decode().strip()
        if not head or board.contains(p, head, base) is not True:
            return "its version isn't in " + base
    if _git(tree, "status", "--porcelain").stdout.strip():
        return "it has uncommitted files"
    git_dir = _git(tree, "rev-parse", "--absolute-git-dir").stdout.decode().strip()
    stamps = [Path(git_dir, n) for n in ("index", "HEAD")] if git_dir else []
    last = max([s.stat().st_mtime for s in stamps if s.exists()] or [0])
    when = _git(tree, "log", "-1", "--format=%ct").stdout.decode().strip()
    last = max(last, int(when) if when.isdigit() else 0)
    if time.time() - last < days * 86400:
        return "it was used in the last %d days" % days
    return ""


def remove(p, tree, branch):
    """Unhook linked folders, remove the workspace and its merged branch. (freed bytes, problem)."""
    links, size = links_and_size(tree)
    unhooked = []
    for link in links:
        try:
            target = os.readlink(link)
            # Removes only the link itself; the folder it points to stays.
            os.rmdir(link) if os.path.isjunction(link) or os.path.isdir(
                link
            ) else os.unlink(link)
            unhooked.append((link, target))
        except OSError as e:
            restore(unhooked)
            return 0, "couldn't unhook a linked folder (%s)" % e.strerror
    r = _git(p["path"], "worktree", "remove", str(tree))
    if r.returncode:
        # The workspace stays, so it gets its linked folders back.
        restore(unhooked)
        return 0, r.stderr.decode("utf8", "replace").strip()[:200] or "git refused"
    if branch:
        # -d deletes only a merged branch.
        _git(p["path"], "branch", "-d", branch)
    return size, ""


def restore(unhooked):
    for link, target in unhooked:
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", link, target],
            capture_output=True,
            creationflags=desk.FLAGS,
        )


def kept(row, keep):
    """A standing chat the director keeps, named by title or link in keepChats."""
    names = {str(k).strip().casefold() for k in keep or () if str(k).strip()}
    return (
        str(row.get("title", "")).strip().casefold() in names
        or str(row.get("link", "")).casefold() in names
    )


def finished_chats(p, rows, keep=()):
    """Agent chats of Done tasks whose work is in the game and that aren't archived yet.

    Any agent counts: one Studio Desk started, one the coordinator started on this PC, or a
    lead the coordinator reported from another machine. The coordinator and standing chats
    (keepChats) stay.
    """
    by_link = {r.get("link"): r for r in rows}
    # A chat that still serves another open task stays.
    open_links = {t.get("link") for t in p["tasks"] if t["lane"] != "Done"}
    out = []
    for t in p["tasks"]:
        row = by_link.get(t.get("link"))
        m = t.get("merge") or {}
        if (
            t["lane"] == "Done"
            and row
            and not row.get("settled")
            and not row.get("parentThreadId")
            and desk.state(row) in ("finished", "stopped")
            and m.get("state", "merged") in ("merged", "unknown")
            and t.get("link") != p.get("coordinator")
            and t.get("link") not in open_links
            and not kept(row, keep)
            and not t.get("archiveAsked")
        ):
            out.append((t, row))
    return out[:20]


def archive_message(chats):
    def line(t, row):
        where = row.get("remoteMachine")
        return (
            "- "
            + t["title"]
            + ": "
            + t["link"]
            + (" (on " + where + ")" if where else "")
        )

    return "\n".join(
        [
            "Studio Desk housekeeping: these agent conversations are finished and their work "
            "is in the game. Please archive them with your T3 tools (organize each with action "
            "archive; for another machine pass its environmentId) so they leave the list. "
            "Don't change anything else.",
            "",
            *(line(t, row) for t, row in chats),
        ]
    )


def run(p, days, rows=None, send=None, keep=()):
    """Clean one project. Returns a summary for the page. Never holds the board lock."""
    summary = {"removed": [], "kept": [], "freed": 0, "archive": 0, "problem": ""}
    if not _running.acquire(blocking=False):
        summary["problem"] = "A cleanup is already running."
        return summary
    try:
        base = board.main_branch(p)
        for tree, branch in worktrees(p):
            why = check(p, tree, branch, base, days)
            if why:
                summary["kept"].append({"name": tree.name, "why": why})
                continue
            freed, problem = remove(p, tree, branch)
            if problem:
                summary["kept"].append({"name": tree.name, "why": problem})
            else:
                summary["removed"].append(tree.name)
                summary["freed"] += freed
        coord = p.get("coordinator", "")
        chats = finished_chats(p, rows or [], keep) if send and coord else []
        if chats:
            try:
                send(coord, archive_message(chats))
                for t, row in chats:
                    # A reported lead leaves the Agents page once its chat is archived.
                    lead = (p.get("leads") or {}).get(t["link"])
                    if lead is not None and row.get("remoteMachine"):
                        lead["archived"] = board.quality.now()
                    t["archiveAsked"] = board.quality.now()
                summary["archive"] = len(chats)
            except Exception as e:  # noqa: BLE001 - housekeeping must never break the page
                summary["problem"] = (
                    "Couldn't ask the coordinator to archive chats: %s" % e
                )
    finally:
        _running.release()
    return summary
