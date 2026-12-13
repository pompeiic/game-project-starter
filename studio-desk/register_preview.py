"""Pin a locally built Unreal review copy. Run intentionally from a trusted PC."""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
from pathlib import Path

from PIL import Image, ImageOps

import quality


def register(
    home,
    project,
    task,
    root,
    engine,
    revision,
    pr=None,
    shots=(),
    finding="",
):
    if not re.fullmatch("[a-f0-9]{40,64}", revision):
        raise ValueError("Provide the full source commit used to build the preview.")
    store = json.loads((home / "projects.json").read_text("utf-8-sig"))
    p = next(
        (x for x in store["projects"].values() if Path(x["path"]) == project), None
    )
    if not p or not any(task == (x.get("code") or x["id"]) for x in p["tasks"]):
        raise ValueError("Unknown project or review card.")
    card = next(x for x in p["tasks"] if task == (x.get("code") or x["id"]))
    path = home / "sources.json"
    config = json.loads(path.read_text("utf-8-sig")) if path.exists() else {}
    opts = config.setdefault("projects", {}).setdefault(p["path"], {})
    files = list(root.glob("*.uproject"))
    if len(files) != 1:
        raise ValueError("Expected one Unreal project")
    module = files[0].stem
    dll = root / ("Binaries/Win64/UnrealEditor-" + module + ".dll")
    if root == project or not all(f.is_file() for f in [engine, dll, files[0]]):
        raise ValueError(
            "Use a separate compiled preview folder and a trusted editor executable."
        )
    if engine.name.lower() != "unrealeditor.exe":
        raise ValueError("Expected UnrealEditor.exe")
    cfg = {
        "revision": revision,
        "startEvent": len(card.get("events", [])),
        "engine": str(engine),
        "root": str(root),
        "pr": pr,
        "module": module,
        "hash": hashlib.sha256(dll.read_bytes()).hexdigest(),
        "captures": [],
        "finding": finding,
    }
    report = root / "Saved/TestReport_Review/index.json"
    if report.is_file() and report.stat().st_mtime >= dll.stat().st_mtime:
        cfg["report"] = quality.summary(report)["hash"]
    for label, file in shots:
        with Image.open(file) as im:
            if im.width * im.height > 18_000_000:
                raise ValueError("Image too large")
            buffer = io.BytesIO()
            ImageOps.exif_transpose(im).convert("RGB").save(buffer, "JPEG", quality=94)
        key = quality.digest(buffer.getvalue())
        folder = home / "review-images" / p["id"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / (key + ".jpg")).write_bytes(buffer.getvalue())
        cfg["captures"].append({"label": label, "id": key})
    previews = opts.setdefault("previews", {})
    previous = previews.get(task, {})
    if previous.get("root") and Path(previous["root"]) != root:
        history = opts.setdefault("feedbackHistory", {})
        label = task + " · " + previous.get("revision", "")[:10]
        history[label] = {
            "root": previous["root"],
            "revision": previous.get("revision", ""),
        }
    for label, record in list(opts.get("feedbackHistory", {}).items()):
        if Path(record["root"]) == root:
            del opts["feedbackHistory"][label]
    previews[task] = cfg
    if path.exists():
        shutil.copyfile(path, home / "before-preview.json")
    tmp = home / "sources-preview.tmp"
    tmp.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return cfg


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("task", help="Card code or local task ID")
    parser.add_argument("preview", type=Path)
    parser.add_argument(
        "revision", help="Full commit used as the source for this local build"
    )
    parser.add_argument(
        "--engine",
        type=Path,
        default=Path(
            "C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe"
        ),
    )
    parser.add_argument("--pr", type=int)
    parser.add_argument("--finding", default="")
    parser.add_argument(
        "--shot", nargs=2, action="append", default=[], metavar=("CAPTION", "IMAGE")
    )
    args = parser.parse_args()
    base = Path(
        os.environ.get(
            "STUDIO_HOME", str(Path(os.environ["LOCALAPPDATA"]) / "StudioDesk")
        )
    )
    result = register(
        base,
        args.project.resolve(),
        args.task,
        args.preview.resolve(),
        args.engine.resolve(),
        args.revision,
        args.pr,
        args.shot,
        args.finding,
    )
    print(
        f"Registered {args.task} with {len(result['captures'])} screenshots. Test report attached: {'report' in result}. Restart Studio Desk."
    )
