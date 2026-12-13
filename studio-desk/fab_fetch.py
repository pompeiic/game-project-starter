"""Optional, isolated Fab Downloader adapter. No browser, prompts or credential handling."""

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path


def has_content(out):
    return (out / "Content").is_dir() or any(out.glob("*/Content"))


def fetch(root, engine, titles, report, client=None, versions=None):
    # Deep vendor paths can exceed MAX_PATH during assembly, before the final rename.
    if os.name == "nt" and root.drive.endswith(":"):
        root = Path("\\\\?\\" + str(root.resolve()))
    if client is None:
        from fabdl import auth, workflow
        from fabdl.net import HttpClient

        http = HttpClient()
        session = auth.load_session(http, auth.SessionStore.default())
        if not session:
            raise ValueError("Sign in to Fab Downloader first, then retry.")
        items = workflow.unreal_library(http, session)

        def download(item, version, out):
            def check_size(manifest):
                total = sum(entry.size for entry in manifest.files)
                if shutil.disk_usage(root).free < 2 * total + 5 * 1024**3:
                    raise ValueError("Not enough free space for staging and import.")

            previous = -1

            def progress(done, total):
                nonlocal previous
                percent = 100 * done // max(1, total)
                if percent != previous:
                    previous = percent
                    report(f"Downloading {item.title} · {percent}%")

            workflow.download_item(
                http,
                session,
                item,
                version,
                out,
                on_manifest=check_size,
                report=progress,
            )
    else:
        items, download = client
    problems = []
    for title in titles:
        matches = [it for it in items if it.title.casefold() == title.casefold()]
        if len(matches) != 1:
            problems.append(title + " (no unique library match)")
            continue
        item = matches[0]
        selected = (versions or {}).get(title, engine)
        if selected != engine and (
            item.distribution_method != "ASSET_PACK"
            or selected not in [f"5.{i}" for i in range(int(engine.split(".")[1]))]
        ):
            problems.append(title + " (invalid content-only version override)")
            continue
        version = item.version_for("UE_" + selected)
        if not version:
            problems.append(title + " (no declared UE " + engine + " build)")
            continue

        token = hashlib.sha256((selected + ":" + item.asset_id).encode()).hexdigest()[
            :20
        ]
        out = root / token
        receipt = root / (token + ".json")
        if out.is_symlink() or out.is_junction() or receipt.is_symlink():
            raise ValueError("Linked staging path")
        if out.is_dir() and receipt.is_file() and has_content(out):
            report("Already staged " + title)
            continue
        if out.exists() or receipt.exists():
            problems.append(title + " (review incomplete staging folder " + token + ")")
            continue
        report("Downloading " + title)
        try:
            download(item, version, out)
            if not has_content(out):
                problems.append(title + " (review source layout " + token + ")")
                continue
            with receipt.open("x", encoding="utf8") as f:
                json.dump(
                    {
                        "version": 1,
                        "title": title,
                        "engine": selected,
                        "id": item.asset_id,
                    },
                    f,
                )
        except Exception as exc:  # noqa: BLE001 - never echo third-party secrets
            problems.append(title + " (" + type(exc).__name__ + ")")
    return problems


if __name__ == "__main__":
    try:
        job = json.loads(sys.stdin.buffer.read())
        errors = fetch(
            Path(job["root"]),
            job["engine"],
            job["titles"],
            lambda msg: print(msg, flush=True),
            versions=job.get("versions", {}),
        )
        if errors:
            print("Pending: " + ", ".join(errors), flush=True)
            sys.exit(2)
    except ValueError as exc:
        print(
            str(exc)
            if str(exc).startswith("Sign in")
            else "Check library access or staging folder."
        )
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001 - never echo third-party secrets
        print(
            "Fab download unavailable ("
            + type(exc).__name__
            + "). Check sign-in and network."
        )
        sys.exit(1)
