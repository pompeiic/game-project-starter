"""Local Unreal starter and pack transport. No T3, Epic credentials or project code execution."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local(root, rel):
    path = root / rel
    require(
        path.resolve().is_relative_to(root.resolve()),
        "Path leaves the selected folder.",
    )
    for part in [path, *path.parents]:
        if part == root:
            break
        require(
            not part.is_symlink() and not part.is_junction(), f"Linked path: {part}"
        )
    return path


def put(root, rel, text):
    path = local(root, rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("x", encoding="utf8") as f:
            f.write(text)


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout.strip()


def setup(root, name, engine="5.8"):
    require(
        re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,39}", name)
        and not Path(name).is_reserved(),
        "Use a short Unreal module name starting with a letter.",
    )
    require(re.fullmatch(r"5\.[0-9]{1,2}", engine), "Use a UE5 version such as 5.8.")
    root = root.resolve(strict=True)
    marker = local(root, "Data/StudioSetup.json")
    config = {"version": 1, "module": name, "engine": engine}
    fresh = not marker.is_file()
    if marker.is_file():
        require(
            json.loads(marker.read_text("utf-8-sig")) == config,
            "Project setup differs. Check the saved module and engine.",
        )
    else:
        require(
            not list(root.glob("*.uproject"))
            and not (root / "Source").exists()
            and not (root / "Content").exists(),
            "Existing Unreal project. Only new games can be scaffolded.",
        )
    if not (root / ".git").exists():
        git(root, "init", "-b", "main")
    require(
        Path(git(root, "rev-parse", "--show-toplevel")).resolve() == root,
        "Check Git root.",
    )
    if not (root / ".git/hooks/pre-push").exists():
        git(root, "lfs", "install", "--local")
    git(root, "lfs", "version")
    put(root, "Data/StudioSetup.json", json.dumps(config, indent=2) + "\n")
    for folder in (
        "ArtSource",
        "Config",
        "Data",
        "Scripts/editor",
        "Tools",
        "Mods",
        "Content/" + name,
        "Content/ThirdParty",
        "Plugins",
    ):
        local(root, folder).mkdir(parents=True, exist_ok=True)
    for folder in ("ArtSource", "Scripts/editor", "Tools", "Mods", "Content/" + name):
        put(root, folder + "/.gitkeep", "")
    for rel, rules in [
        (
            ".gitignore",
            [
                "Binaries/",
                "Intermediate/",
                "Saved/",
                "DerivedDataCache/",
                "Build/",
                "Plugins/Marketplace/",
                ".vs/",
                ".idea/",
                ".vscode/",
                "*.sln",
                "*.slnx",
                "*.user",
                ".vsconfig",
                "Content/*",
                "!Content/" + name + "/",
                "Content/" + name + "/Generated/",
                "ArtSource/Generated/",
                "private/",
                "__pycache__/",
                "*.log",
            ],
        ),
        (
            ".gitattributes",
            ["* text=auto"]
            + [
                "*."
                + ext
                + " filter=lfs diff=lfs merge=lfs -text"
                + (" lockable" if ext in ("uasset", "umap") else "")
                for ext in [
                    "uasset",
                    "umap",
                    "fbx",
                    "obj",
                    "glb",
                    "blend",
                    "png",
                    "jpg",
                    "tga",
                    "exr",
                    "psd",
                    "wav",
                    "mp3",
                    "ogg",
                    "mp4",
                ]
            ],
        ),
    ]:
        path = local(root, rel)
        before = path.read_text("utf-8-sig") if path.exists() else ""
        missing = [rule for rule in rules if rule not in before.splitlines()]
        if missing:
            with path.open("a", encoding="utf8") as f:
                f.write("\n# Unreal project\n" + "\n".join(missing) + "\n")
    plugins = [
        "GameplayAbilities",
        "EnhancedInput",
        "PoseSearch",
        "MotionWarping",
        "AnimationWarping",
        "Chooser",
    ]
    descriptor = {
        "FileVersion": 3,
        "EngineAssociation": engine,
        "Modules": [{"Name": name, "Type": "Runtime", "LoadingPhase": "Default"}],
        "Plugins": [{"Name": p, "Enabled": True} for p in plugins],
    }
    put(root, f"{name}.uproject", json.dumps(descriptor, indent=4) + "\n")
    for suffix, kind in [("", "Game"), ("Editor", "Editor")]:
        put(
            root,
            f"Source/{name}{suffix}.Target.cs",
            f'''using UnrealBuildTool;

public class {name}{suffix}Target : TargetRules
{{
    public {name}{suffix}Target(TargetInfo Target) : base(Target)
    {{
        Type = TargetType.{kind};
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("{name}");
    }}
}}
''',
        )
    put(
        root,
        f"Source/{name}/{name}.Build.cs",
        f"""using UnrealBuildTool;

public class {name} : ModuleRules
{{
    public {name}(ReadOnlyTargetRules Target) : base(Target)
    {{
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {{
            "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
            "GameplayAbilities", "GameplayTags", "GameplayTasks", "SlateCore"
        }});
    }}
}}
""",
    )
    put(
        root,
        f"Source/{name}/{name}.cpp",
        f'''#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, {name}, "{name}");
''',
    )
    if fresh:
        for ext in ("h", "cpp"):
            template = Path(__file__).with_name(f"StarterMenu.{ext}.in")
            put(root, f"Source/{name}/{name}Menu.{ext}", template.read_text("utf8").replace("@GAME@", name))
    put(
        root,
        "Config/DefaultEngine.ini",
        f"[/Script/EngineSettings.GameMapsSettings]\nEditorStartupMap=/Engine/Maps/Entry\nGameDefaultMap=/Engine/Maps/Entry\nGlobalDefaultGameMode=/Script/{name}.{name}MenuMode\n\n[CoreRedirects]\n",
    )
    put(
        root,
        "Config/DefaultGame.ini",
        f"[/Script/EngineSettings.GeneralProjectSettings]\nProjectName={name}\n",
    )
    put(
        root,
        "Config/DefaultInput.ini",
        "[/Script/Engine.InputSettings]\nDefaultPlayerInputClass=/Script/EnhancedInput.EnhancedPlayerInput\nDefaultInputComponentClass=/Script/EnhancedInput.EnhancedInputComponent\n",
    )
    local(root, "private/Fab").mkdir(parents=True, exist_ok=True)
    put(root, "Data/FabAssets.json", '{"version":1,"titles":[]}\n')
    return f"{name}.uproject ready with local Git and LFS."


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pack_name(name, module):
    require(
        re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", name)
        and not Path(name).is_reserved()
        and name.lower()
        not in {module.lower(), "thirdparty", "developers", "collections"},
        f"Review pack folder {name!r} before importing.",
    )
    return name


def packages(folder):
    files = {}
    for path in folder.rglob("*"):
        require(
            not path.is_symlink() and not path.is_junction(),
            f"Linked file in {folder.name}",
        )
        if path.is_file() and path.suffix.lower() in {
            ".uasset",
            ".umap",
            ".ubulk",
            ".uexp",
            ".uptnl",
            ".mp4",
            ".bk2",
            ".webm",
        }:
            files[path.relative_to(folder)] = path
    require(
        bool(files),
        f"No Unreal assets in {folder.name}",
    )
    return files


def redirect(root, pack):
    ini = local(root, "Config/DefaultEngine.ini")
    body = ini.read_text("utf-8-sig")
    rule = f'+PackageRedirects=(OldName="/Game/{pack}/...",NewName="/Game/ThirdParty/{pack}/",MatchWildcard=true)'
    if rule in body:
        return
    require("[CoreRedirects]" in body, "Missing CoreRedirects section")
    tmp = local(root, "Config/.StudioEngine.tmp")
    with tmp.open("x", encoding="utf8") as f:
        f.write(body.replace("[CoreRedirects]", "[CoreRedirects]\n" + rule, 1))
    tmp.replace(ini)


def install(root, src):
    dest = local(root, "Content/ThirdParty/" + src.name)
    files = packages(src)
    missing = {}
    for rel, source in files.items():
        target = local(root, dest / rel)
        if target.exists():
            require(
                target.is_file() and digest(source) == digest(target),
                f"Conflict in {src.name}/{rel}. Existing assets preserved.",
            )
        else:
            missing[rel] = source
    state = "Unchanged"
    if missing:
        with tempfile.TemporaryDirectory(dir=local(root, "private")) as temp:
            stage = Path(temp) / src.name
            for rel, source in missing.items():
                target = stage / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                require(digest(source) == digest(target), f"Copy failed for {rel}")
            if not dest.exists():
                stage.rename(dest)
            else:
                for rel in missing:
                    target = local(root, dest / rel)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    require(not target.exists(), f"Concurrent change at {rel}")
                    (stage / rel).rename(target)
        state = "Imported"
    redirect(root, src.name)
    return f"{state} {src.name} ({len(files)} files)"


def catalog(drive, module):
    manifest = local(drive, "MANIFEST.txt")
    entries = {}
    if manifest.exists():
        for row in manifest.read_text("utf-8-sig").splitlines():
            if not row.strip():
                continue
            match = re.fullmatch(r"([0-9a-f]{64})\s+([\w-]+)\.tar\s+([0-9]+)", row)
            require(match, "Invalid MANIFEST.txt entry.")
            sha, name, size = match.groups()
            require(name not in entries, "Duplicate archive entry")
            entries[pack_name(name, module)] = (sha, int(size))
    return entries


def archive(root, drive, module, report):
    drive.mkdir(exist_ok=True)
    entries = catalog(drive, module)
    manifest = local(drive, "MANIFEST.txt")
    for folder in sorted(local(root, "Content/ThirdParty").iterdir()):
        if not folder.is_dir():
            continue
        name = pack_name(folder.name, module)
        local(root, folder)
        report("Archiving " + name)
        with tempfile.TemporaryDirectory(dir=local(root, "private")) as temp:
            tar = Path(temp) / (name + ".tar")
            with tarfile.open(tar, "w") as out:
                for rel, src in sorted(packages(folder).items()):
                    info = out.gettarinfo(str(src), arcname=name + "/" + rel.as_posix())
                    info.uid = info.gid = info.mtime = 0
                    info.uname = info.gname = ""
                    info.mode = 0o644
                    with src.open("rb") as f:
                        out.addfile(info, f)
            entry = (digest(tar), tar.stat().st_size)
            dest = local(drive, tar.name)
            require(
                name not in entries or entries[name] == entry,
                f"Archive changed for {name}. Original preserved.",
            )
            if not dest.exists():
                with tempfile.TemporaryDirectory(dir=drive) as upload:
                    part = Path(upload) / tar.name
                    shutil.copyfile(tar, part)
                    require(digest(part) == entry[0], "Drive copy failed")
                    part.rename(dest)
            require(digest(dest) == entry[0], f"Archive conflict for {name}")
            entries[name] = entry
            with tempfile.NamedTemporaryFile(
                mode="w", dir=drive, delete=False, encoding="utf8"
            ) as f:
                for pack, (sha, size) in sorted(entries.items()):
                    f.write(f"{sha}  {pack}.tar  {size}\n")
            Path(f.name).replace(manifest)
    return f"{len(entries)} archives in {drive}"


def restore(root, drive, module, report):
    entries = catalog(drive, module)
    require(entries, "No archives listed in MANIFEST.txt.")
    results = []
    for name, (sha, size) in entries.items():
        report("Verifying " + name)
        src = local(drive, name + ".tar")
        require(
            src.stat().st_size == size and digest(src) == sha,
            f"Checksum mismatch for {name}",
        )
        with tempfile.TemporaryDirectory(dir=local(root, "private")) as temp:
            with tarfile.open(src, "r:") as tar:
                for member in tar:
                    parts = member.name.split("/")
                    require(
                        parts[0] == name
                        and all(
                            p not in ("", ".", "..")
                            and not Path(p).is_reserved()
                            and not re.search(r"[\\:]", p)
                            for p in parts
                        )
                        and (member.isfile() or member.isdir()),
                        "Unsafe archive member",
                    )
                    tar.extract(member, temp, filter="data")
            results.append(install(root, Path(temp) / name))
    return "\n".join(results)


def manage(root, action, drive="", report=print):
    root = root.resolve(strict=True)
    physical_root = root
    if os.name == "nt" and root.drive.endswith(":"):
        root = Path("\\\\?\\" + str(root))
    cfg = json.loads(local(root, "Data/StudioSetup.json").read_text("utf-8-sig"))
    module = cfg["module"]
    require(
        cfg["version"] == 1 and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,39}", module),
        "Unsupported project setup",
    )
    require(local(root, module + ".uproject").is_file(), "Project file missing")
    local(root, "private").mkdir(exist_ok=True)
    local(root, "Content/ThirdParty").mkdir(parents=True, exist_ok=True)
    if action in ("archive", "restore", "prepare"):
        parent = Path(drive)
        require(
            parent.is_absolute()
            and parent.is_dir()
            and not str(parent).startswith("\\\\"),
            "Choose an existing local or mounted Drive parent folder.",
        )
        target = local(parent.resolve(), module + "-ThirdParty")
        require(
            not target.is_relative_to(physical_root)
            and not physical_root.is_relative_to(target),
            "Select a separate archive location.",
        )
        if action == "prepare":
            target.mkdir(exist_ok=True)
            put(target, "MANIFEST.txt", "")
            return str(target)
        return (archive if action == "archive" else restore)(
            root, target, module, report
        )
    require(action == "import", "Unknown operation")
    inbox = local(root, "private/Fab")
    inbox.mkdir(exist_ok=True)
    results = []
    sources = [inbox / "Content"]
    for folder in sorted(inbox.iterdir()):
        if (
            not folder.is_dir()
            or folder.name in ("Content",)
            or folder.name.startswith(".")
            or folder.name.endswith(".fabdl-partial")
        ):
            continue
        local(root, folder)
        if (
            re.fullmatch(r"[a-f0-9]{20}", folder.name)
            and not folder.with_suffix(".json").is_file()
        ):
            continue
        if (folder / "Content").is_dir():
            sources.append(folder / "Content")
        else:
            sources.extend(sorted(folder.glob("*/Content")))
    for content in sources:
        if not content.is_dir():
            continue
        local(root, content)
        for folder in sorted(content.iterdir()):
            if folder.is_dir() and folder.name not in ("Developers", "Collections"):
                if folder.name.startswith("__") and not any(folder.rglob("*.uasset")):
                    continue
                local(root, folder)
                report("Checking " + pack_name(folder.name, module))
                require(
                    not (root / "Content" / folder.name).exists(),
                    f"Original mount already exists for {folder.name}.",
                )
                results.append(install(root, folder))
    require(
        results,
        f"No staged packs. Put each downloaded pack under {inbox}/<pack>/Content.",
    )
    return "\n".join(results)


def download(root, titles, report):
    require(
        titles
        and len(titles) <= 80
        and all(isinstance(t, str) and 0 < len(t) <= 180 for t in titles),
        "Select 1–80 exact Fab titles.",
    )
    cfg = json.loads(local(root, "Data/StudioSetup.json").read_text("utf-8-sig"))
    inbox = local(root, "private/Fab")
    inbox.mkdir(parents=True, exist_ok=True)
    require(
        (Path(os.getenv("APPDATA", ".")) / "fab-downloader/session.bin").is_file(),
        "Sign in with Fab Downloader first. No login window was opened.",
    )
    worker = Path(__file__).with_name("fab_fetch.py").resolve()
    asset_list = local(root, "Data/FabAssets.json")
    versions = (
        json.loads(asset_list.read_text("utf-8-sig")).get("contentVersions", {})
        if asset_list.exists()
        else {}
    )
    require(
        isinstance(versions, dict)
        and all(isinstance(v, str) for v in versions.values()),
        "Invalid version overrides",
    )
    job = json.dumps(
        {
            "root": str(inbox),
            "engine": cfg["engine"],
            "titles": titles,
            "versions": versions,
        }
    )
    cmd = [
        "uv",
        "run",
        "--no-project",
        "--isolated",
        "--with",
        "fab-downloader==1.3.2",
        "python",
        "-I",
        "-X",
        "utf8",
        str(worker),
    ]
    with subprocess.Popen(
        cmd,
        cwd=worker.parent,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf8",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:
        proc.stdin.write(job)
        proc.stdin.close()
        last = "Check uv and the optional Fab Downloader installation."
        for line in proc.stdout:
            last = line.strip()
            report(last)
        code = proc.wait()
    require(code in (0, 2), last)
    if code and not (any(inbox.glob("*/Content")) or any(inbox.glob("*/*/Content"))):
        raise ValueError(last)
    result = manage(root, "import", report=report)
    if code:
        raise ValueError(result + "\n" + last)
    return result


def archive_parent(root):
    path = local(root, "private/StudioDrive.txt")
    if path.is_file() and path.stat().st_size < 4096:
        return path.read_text("utf-8-sig").strip()
    return ""


def selection(root):
    path = local(root, "Data/FabAssets.json")
    if not path.exists():
        return []
    require(path.stat().st_size < 65536, "Asset list too large")
    doc = json.loads(path.read_text("utf-8-sig"))
    require(
        doc.get("version") == 1
        and isinstance(doc.get("titles"), list)
        and all(isinstance(t, str) for t in doc["titles"]),
        "Invalid Fab asset list",
    )
    return doc["titles"]


def build_editor(root):
    cfg = json.loads(local(root, "Data/StudioSetup.json").read_text("utf-8-sig"))
    name = cfg["module"]
    require(
        cfg["version"] == 1
        and cfg["engine"] == "5.8"
        and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,39}", name),
        "Invalid UE 5.8 configuration.",
    )
    project = local(root, name + ".uproject")
    require(project.is_file(), "Missing project descriptor.")
    ubt = (
        Path(os.environ["ProgramFiles"])
        / "Epic Games/UE_5.8/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe"
    )
    require(ubt.is_file(), "Install Unreal Engine 5.8 in the default Epic location.")
    log = local(root, "Saved/Logs/StudioBuild.log")
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf8") as stream:
        result = subprocess.run(
            [
                str(ubt),
                name + "Editor",
                "Win64",
                "Development",
                "-Project=" + str(project),
                "-WaitMutex",
                "-NoHotReloadFromIDE",
                "-MaxParallelActions=3",
            ],
            cwd=ubt.parent,
            stdout=stream,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    require(result.returncode == 0, f"Build failed. See {log}")
    return f"Editor target built. Log at {log}"


def attach(app, get, check, field):
    import threading

    from flask import jsonify, request

    jobs = {}
    mutex = threading.Lock()

    @app.route("/api/<pid>/unreal", methods=["GET", "POST"])
    def unreal_job(pid):
        check(not request.environ.get("desk.mobile"), "Desktop only.")
        project = get(pid)
        root = Path(project["path"]).resolve()
        key = str(root)
        with mutex:
            if request.method == "GET":
                try:
                    path = local(root, "Data/StudioSetup.json")
                    cfg = (
                        json.loads(path.read_text("utf-8-sig"))
                        if path.is_file()
                        else {}
                    )
                    return jsonify(
                        config=cfg,
                        titles=selection(root),
                        job=jobs.get(key, {}),
                        drive=archive_parent(root),
                    )
                except (ValueError, OSError) as exc:
                    return jsonify(error=str(exc)), 400
            data = request.get_json()
            action = field(data, "action")
            check(
                action
                in (
                    "setup",
                    "prepare",
                    "import",
                    "archive",
                    "restore",
                    "download",
                    "signin",
                    "build",
                    "sync",
                    "queue",
                    "cancel",
                ),
                "Unknown setup action.",
            )
            if action == "signin":
                try:
                    subprocess.Popen(
                        ["uvx", "--from", "fab-downloader==1.3.2", "fab-downloader"],
                        cwd=Path(__file__).parent.resolve(),
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                except OSError as exc:
                    return jsonify(error=str(exc)), 400
                return jsonify(started=True)
            if action == "cancel":
                check(jobs.get(key, {}).get("waiting"), "No sign-in wait to cancel.")
                jobs[key].update(
                    waiting=False,
                    running=False,
                    ok=False,
                    message="Sign-in wait cancelled.",
                )
                return jsonify(started=False)
            check(not jobs.get(key, {}).get("running"), "Setup already running.")
            module = field(data, "module", 40)
            drive = field(data, "drive", 500)
            titles = [
                s.strip()
                for s in field(data, "titles", 16000).splitlines()
                if s.strip()
            ]
            job = jobs[key] = {
                "running": True,
                "waiting": action == "queue",
                "message": "Starting " + action,
            }

        def report(message):
            with mutex:
                job["message"] = message

        def run():
            try:
                if action == "setup":
                    result = setup(root, module)
                elif action == "build":
                    result = build_editor(root)
                elif action in ("download", "sync", "queue"):
                    if action == "queue":
                        import time

                        session = (
                            Path(os.environ["APPDATA"]) / "fab-downloader/session.bin"
                        )
                        report(
                            "Waiting for your Fab Downloader sign-in (up to one hour)."
                        )
                        for _ in range(1200):
                            with mutex:
                                if not job["waiting"]:
                                    return
                                if session.is_file() and session.stat().st_size:
                                    job["waiting"] = False
                                    break
                            time.sleep(3)
                        else:
                            raise ValueError(
                                "Sign in, then choose Download, import and archive."
                            )
                    if action in ("sync", "queue"):
                        manage(root, "prepare", drive, report)
                    result = download(root, titles, report)
                    if action in ("sync", "queue"):
                        result += "\n" + manage(root, "archive", drive, report)
                else:
                    result = manage(root, action, drive, report)
                ok = True
            except Exception as exc:  # noqa: BLE001 - report background job failures to the desktop
                result = str(exc)
                ok = False
            with mutex:
                job.update(message=result, ok=ok, running=False, waiting=False)

        threading.Thread(target=run, daemon=True).start()
        return jsonify(started=True), 202


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=["setup", "import", "archive", "restore", "prepare", "download"],
    )
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--module")
    parser.add_argument("--drive", default="")
    args = parser.parse_args()
    base = args.root.resolve(strict=True)
    if args.action == "setup":
        print(setup(base, args.module or re.sub("[^A-Za-z0-9_]", "", base.name)))
    elif args.action == "download":
        print(download(base, selection(base), print))
    else:
        print(manage(base, args.action, args.drive))
