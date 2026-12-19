"""Explicit first publication of generated project files. Never adopt a remote."""
import json
import os
import re
import subprocess
from pathlib import Path


def run(root, *args):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1",
               GCM_INTERACTIVE="never", GH_HOST="github.com")
    return subprocess.run(
        args, cwd=root, env=env, timeout=60, capture_output=True, check=True,
        encoding="utf8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout.strip()


def repository_name(url):
    # Never echo credential-bearing URLs, local paths or arbitrary hosts to the UI.
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
        r"([a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,99}?)"
        r"(?:\.git)?/?", url,
    )
    return match[1] if match else ""


def initial_files(module):
    paths = [".gitignore", ".gitattributes", "AGENTS.md", "CLAUDE.md",
             ".github/PULL_REQUEST_TEMPLATE.md"]
    paths += [f"docs/{doc}.md" for doc in (
        "decisions", "gdd", "intent", "preproduction", "references",
        "status", "verification", "ui-style-guide",
    )]
    paths += [f".{agent}/skills/{skill}/SKILL.md"
              for agent in ("agents", "claude")
              for skill in ("asset-pipeline", "change-review", "game-ui-ux", "game-coordinator",
                            "playtest-triage", "release-readiness", "verification-planner",
                            "dev-journal", "disk-cleanup", "research-before-implementation", "unreal-regression")]
    paths += [f".{agent}/skills/game-coordinator/scripts/lead_plan.py" for agent in ("agents", "claude")]
    paths += [f".{agent}/skills/disk-cleanup/scripts/{script}" for agent in ("agents", "claude")
              for script in ("disk_cleanup.py", "install_task.ps1")]
    if module:
        paths += [f"{module}.uproject", "Data/StudioSetup.json", "Data/FabAssets.json",
                  f"Source/{module}.Target.cs", f"Source/{module}Editor.Target.cs"]
        paths += [f"Config/Default{part}.ini" for part in ("Engine", "Game", "Input")]
        paths += [f"Source/{module}/{module}{suffix}" for suffix in
                  (".Build.cs", ".cpp")]
        paths += [f"{folder}/.gitkeep" for folder in
                  ("ArtSource", "Scripts/editor", "Tools", "Mods", f"Content/{module}")]
    return paths


def publish(root, module="", command=run):
    """Only invoked for an explicitly opted-in, newly created project."""
    root = root.resolve()
    name = module or re.sub(r"[^a-zA-Z0-9_-]+", "-", root.name).strip("-")
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_-]{0,99}", name):
        return "GitHub skipped. Choose a valid repository name and publish manually."

    def git(*args):
        return command(root, "git", *args)

    recovery = "Check local Git, LFS and commit identity."
    try:
        if (not (root / ".git").is_dir()
                or Path(git("rev-parse", "--show-toplevel")).resolve() != root
                or git("symbolic-ref", "HEAD") != "refs/heads/main"
                or git("for-each-ref") or git("remote") or git("ls-files")):
            return "GitHub skipped. Only a fresh main branch without remotes can be published."
        git("lfs", "version")
        files = [p for p in initial_files(module) if (root / p).is_file()]
        if "AGENTS.md" not in files or (module and f"{module}.uproject" not in files):
            return "GitHub skipped. The starter is incomplete."
        git("add", "--", *files)
        git("commit", "-m", "Initialize game project")
        if set(git("ls-tree", "-r", "--name-only", "HEAD").splitlines()) != set(files):
            return "GitHub skipped. Inspect the unexpected initial commit contents."

        recovery = "Check gh auth status and sign in to github.com, then publish the local commit."
        owner = command(root, "gh", "api", "user", "--jq", ".login")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", owner):
            raise ValueError()
        repo = owner + "/" + name
        url = "https://github.com/" + repo
        recovery = f"Check repository creation and name availability for {repo}. No existing repo was linked."
        command(root, "gh", "repo", "create", repo, "--private")
        recovery = f"Verify ownership and privacy at {url} before linking or pushing."
        info = json.loads(command(root, "gh", "api", "repos/" + repo))
        if (not isinstance(info, dict) or info.get("private") is not True
                or info.get("full_name") != repo or info.get("clone_url") != url + ".git"):
            raise ValueError()
        git("remote", "add", "origin", url + ".git")
        if git("remote", "get-url", "--push", "--all", "origin") != url + ".git":
            raise ValueError()
        recovery = f"Private repository created at {url}. Verify origin and retry git push -u origin main."
        git("push", "--set-upstream", "origin", "refs/heads/main:refs/heads/main")
        recovery = f"Check remote main against the local commit at {url}."
        if git("ls-remote", "origin", "refs/heads/main") != git("rev-parse", "HEAD") + "\trefs/heads/main":
            raise ValueError()
        return f"Private GitHub main verified at {url}"
    except (OSError, ValueError, subprocess.SubprocessError):
        # Never put command output or credentials on a shared board.
        return "GitHub setup incomplete. " + recovery


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--module", default="")
    args = parser.parse_args()
    result = publish(args.root, args.module)
    print(result)
    raise SystemExit(0 if result.startswith("Private GitHub main verified") else 1)
