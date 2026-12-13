"""Opt-in, one-way snapshots for a dedicated private GitHub repository."""

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

STATES = ("For review", "Changes requested", "Retest", "Accepted", "Deferred")
PRIVATE = re.compile(
    r"(?i)(?:[a-z]:[\\/]|\\\\|(?:^|\s)[~/][\w.-]+/|https?://|www\.|localhost|127\.0\.0\.1|"
    r"[\w.+-]+@[\w.-]+\.|github_pat_|gh[pousr]_|sk-[a-z0-9]|AKIA[A-Z0-9]{16}|eyJ[\w-]+\.|"
    r"bearer\s|private key|(?:password|token|secret|api[-_ ]?key)\s*[:=]|[\x00-\x08\x0b-\x1f])"
)


def validate_repo(repo):
    if not isinstance(repo, str) or not re.fullmatch(
        r"[a-zA-Z0-9][\w-]{0,38}/[a-zA-Z0-9][\w.-]{0,99}", repo, re.ASCII
    ):
        raise ValueError("Use a GitHub owner/repository name.")
    return repo


def api(endpoint, method="GET", body=None):
    gh = shutil.which("gh")
    if not gh:
        raise ValueError("Install GitHub CLI and sign in first.")
    cmd = [gh, "api", "--hostname", "github.com", "--method", method, endpoint]
    if body is not None:
        cmd.extend(["--input", "-"])
    try:
        result = subprocess.run(
            cmd,
            input=json.dumps(body).encode() if body is not None else b"",
            capture_output=True,
            timeout=45,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=True,
        )
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ValueError(
            "GitHub request failed. Check sign-in, permissions and repository history before retrying."
        ) from exc


def identify(repo, expected=None, write=False):
    data = api("repos/" + validate_repo(repo))
    if (
        data.get("visibility") != "private"
        or data.get("private") is not True
        or data.get("archived")
        or data.get("fork")
        or data.get("full_name", "").lower() != repo.lower()
        or not data.get("id")
        or (expected is not None and data["id"] != expected)
    ):
        raise ValueError("Expected the configured private, non-fork GitHub repository.")
    if write and not data.get("permissions", {}).get("push"):
        raise ValueError("Your GitHub account has no publishing access here.")
    if data.get("default_branch") != "main":
        raise ValueError("Use a dedicated review repository with a main branch.")
    return {"repo": data["full_name"], "id": data["id"]}


def location(project):
    project = Path(project).resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Choose a project folder.")
    key = hashlib.sha256(os.path.normcase(str(project)).encode()).hexdigest()
    return (
        Path(os.environ["LOCALAPPDATA"]) / "ProjectStarter" / "teams" / (key + ".json")
    )


def mapping(project):
    f = location(project)
    if not f.exists():
        return None
    data = json.loads(f.read_text("utf8"))
    validate_repo(data["repo"])
    if type(data["id"]) is not int:
        raise ValueError("Invalid repository identity.")
    return data


def connect(project, repo):
    data = identify(repo)
    existing = mapping(project)
    if existing and existing != data:
        raise ValueError(
            f"Already connected. Review and remove {location(project)} before changing destinations."
        )
    f = location(project)
    f.parent.mkdir(parents=True, exist_ok=True)
    if not existing:
        with f.open("x", encoding="utf8") as out:
            json.dump(data, out)
    return data


def clean(text, n):
    if (
        not isinstance(text, str)
        or not text.strip()
        or len(text) > n
        or PRIVATE.search(text)
    ):
        raise ValueError(
            "Check text length and remove links, credentials, email addresses and local paths."
        )
    return text.strip()


def photo(raw):
    from PIL import Image, ImageOps

    if len(raw) > 12_000_000:
        raise ValueError("Select an image smaller than 12 MB.")
    with Image.open(io.BytesIO(raw)) as im:
        if im.width * im.height > 18000000:
            raise ValueError("Image too large.")
        image = ImageOps.exif_transpose(im).convert("RGB")
        image.thumbnail((1600, 1200))
        out = io.BytesIO()
        image.save(out, "JPEG", quality=88)
        return out.getvalue()


def prepare(title, status, summary, images):
    if status not in STATES or len(images) > 4:
        raise ValueError("Choose a review state and up to four images.")
    title = clean(title, 120)
    if "\n" in title:
        raise ValueError("Use a single-line title.")
    summary = clean(summary, 3000)
    files = {f"capture-{i}.jpg": photo(data) for i, data in enumerate(images, 1)}
    # Literal blocks prevent Markdown links, mentions and embedded HTML.
    block = lambda text: "\n".join("    " + line for line in text.split("\n"))
    page = "# " + status + "\n\n" + block(title) + "\n\n" + block(summary) + "\n\n"
    page += "\n\n".join(f"![Capture {i}]({name})" for i, name in enumerate(files, 1))
    files["README.md"] = (page.rstrip() + "\n").encode()
    return files


def publish(dest, files):
    repo = dest["repo"]
    if not dest.get("id"):
        raise ValueError("Missing repository identity.")
    identify(repo, dest["id"], True)
    base = "repos/" + repo
    old = api(base + "/git/ref/heads/main")["object"]["sha"]
    tree = api(base + "/git/commits/" + old)["tree"]["sha"]
    digest = hashlib.sha256(
        b"".join(hashlib.sha256(x).digest() for x in files.values())
    ).hexdigest()[:16]
    title = files["README.md"].decode().splitlines()[2]
    slug = re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")[:54] or "review"
    folder = f"reviews/{slug}-{digest}"
    entries = []
    for name, content in files.items():
        if not re.fullmatch(r"README\.md|capture-[1-4]\.jpg", name):
            raise ValueError("Unexpected file.")
        blob = api(
            base + "/git/blobs",
            "POST",
            {"content": base64.b64encode(content).decode(), "encoding": "base64"},
        )
        entries.append(
            {
                "path": folder + "/" + name,
                "mode": "100644",
                "type": "blob",
                "sha": blob["sha"],
            }
        )
    new = api(base + "/git/trees", "POST", {"base_tree": tree, "tree": entries})["sha"]
    if new != tree:
        commit = api(
            base + "/git/commits",
            "POST",
            {"message": "Share review " + slug, "tree": new, "parents": [old]},
        )
        identify(repo, dest["id"], True)
        api(
            base + "/git/refs/heads/main",
            "PATCH",
            {"sha": commit["sha"], "force": False},
        )
    return f"https://github.com/{repo}/tree/main/{folder}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--connect")
    parser.add_argument(
        "--draft", type=Path, help="Local JSON containing title, status and summary"
    )
    parser.add_argument("--image", action="append", default=[], type=Path)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.connect:
        if args.draft or args.publish or args.image:
            parser.error("Connect separately before preparing a review.")
        data = connect(args.project, args.connect)
    else:
        data = mapping(args.project)
    if not data:
        parser.error("Connect a private review repository first.")
    print("Private team portal: https://github.com/" + data["repo"])
    if not args.draft:
        if args.publish or args.image:
            parser.error("Choose a local draft.")
        return
    draft = json.loads(args.draft.read_text("utf-8-sig"))
    if set(draft) != {"title", "summary", "status"}:
        parser.error("Draft must contain exactly title, status and summary.")
    files = prepare(**draft, images=[x.read_bytes() for x in args.image])
    print(files["README.md"].decode())
    for path in args.image:
        print("Check visible pixels:", path)
    if args.publish:
        print("All repository readers can see this snapshot. Git retains its history.")
        if (
            not sys.stdin.isatty()
            or input("Type the full destination owner/repository to publish: ")
            != data["repo"]
        ):
            parser.error("Cancelled.")
        print(publish(data, files))
    else:
        print("Preview only. No upload.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as e:
        raise SystemExit(str(e)) from e
