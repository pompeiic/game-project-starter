"""Check one Unreal import against declared destinations. Write only to Saved."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import uuid


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def inventory(content):
    """Include sidecars and raw files. Never descend into junctions or symlinks."""
    if linked(content.lstat()):
        raise ValueError("Content is linked")
    files = {}
    pending = [(content, "")]
    while pending:
        folder, prefix = pending.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                name = prefix + entry.name
                info = entry.stat(follow_symlinks=False)
                if linked(info):
                    files[name] = ["link", info.st_mtime_ns]
                elif entry.is_dir(follow_symlinks=False):
                    files[name + "/"] = ["dir"]
                    pending.append((entry.path, name + "/"))
                else:
                    files[name] = [info.st_size, info.st_mtime_ns]
    return files


def destinations(vendor, project, feature):
    if vendor:
        if project or any(not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", p) for p in vendor):
            raise ValueError("Use --vendor with individual supplier folder names")
        return ["ThirdParty/" + p + "/" for p in vendor]
    if not project or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", project) or project.casefold() in {
            "thirdparty", "developers", "collections", "localization", "movies"}:
        raise ValueError("Supply the studio root with --project")
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", feature):
        raise ValueError("Choose a PascalCase feature")
    return [project + "/" + feature + "/"]


def violations(before, after, targets):
    parents = {target.split("/")[0] + "/" for target in targets}
    for path in sorted(before.keys() | after.keys()):
        if before.get(path) == after.get(path):
            continue
        if path not in after:
            yield f"Removed: {path}"
        elif after[path][0] == "link":
            yield f"Linked: {path}"
        elif path not in parents and not path.startswith(tuple(targets)):
            yield f"Outside destination: {path}"
        elif path.startswith("ThirdParty/"):
            if path in before:
                yield f"Vendor original changed: {path}"
        elif path not in before and path.lower().endswith((".uasset", ".umap")):
            name = Path(path).stem
            if not re.fullmatch(r"[A-Z][A-Z0-9]*_[A-Z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*", name):
                yield f"Expected Prefix_Name: {path}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--vendor", nargs="+", help="begin import of one or more supplier roots")
    mode.add_argument("--feature", help="begin studio import into this feature")
    mode.add_argument("--check", type=uuid.UUID, help="review changes since this import ID")
    parser.add_argument("--project", help="studio content root for --feature")
    args = parser.parse_args()
    root = Path.cwd()
    if not any(root.glob("*.uproject")):
        parser.error("Run from the Unreal project root")
    try:
        folder = root / "Saved" / "ContentImports"
        for parent in (folder.parent, folder):
            if os.path.lexists(parent) and linked(parent.lstat()):
                raise ValueError(f"Linked folder: {parent}")
        if args.check:
            snapshot = folder / (args.check.hex + ".json")
            if linked(snapshot.lstat()):
                raise ValueError("Linked snapshot")
            data = json.loads(snapshot.read_text(encoding="utf-8"))
            if data["root"] != str(root):
                raise ValueError("Snapshot belongs to another checkout")
            issues = list(violations(data["files"], inventory(root / "Content"), data["targets"]))
            for issue in issues:
                print(issue)
            print(f"{len(issues)} violations for {', '.join(data['targets'])}")
            return int(bool(issues))
        targets = destinations(args.vendor, args.project, args.feature)
        files = inventory(root / "Content")
        for path, state in files.items():
            if state[0] == "link" and any(t.startswith(path + "/") or path.startswith(t) for t in targets):
                raise ValueError(f"Linked destination: {path}")
        batch = uuid.uuid4().hex
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / (batch + ".json")).open("x", encoding="utf-8") as stream:
            json.dump(dict(root=str(root), targets=targets, files=files), stream)
        print(batch)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
